# Does the `voting` scenario survive realistic message loss?

**Scenario:** `voting` (1 proposer, 1 coordinator, 18 voters, 5 budgeted rounds)
**Setting changed:** `failures.message_drop` &mdash; `0.0` &rarr; `0.05` (in [`scenario.yaml`](./scenario.yaml), a local copy of the built-in `voting` scenario)

## Why this setting, and the hypothesis

Reading `CoordinatorAgent` in the scenario's agent code shows it will not tally a round, or send a `result:` message, until it has received a vote from all 18 voters &mdash; there is no retry and no timeout. So the real completion condition for a round is "everyone responds," not "most people respond."

**Hypothesis, stated before running anything:** this all-or-nothing barrier should make even a "small" 5% loss rate catastrophic rather than gradual, since round 1 alone needs 36 messages (18 proposals out + 18 votes back) to all survive. Predicted round-1 survival: `0.95^36 ≈ 15.8%`, i.e. roughly **84% of attempts should freeze on round 1** and never announce a result.

*("Attempt" = simulation seed. Same attempt number always reproduces an identical run.)*

## What happened

**Before** (`message_drop=0.0`, attempt #42 &mdash; the scenario's built-in default): all 5 rounds completed; the coordinator sent 5 `result:` messages (`12/18, 11/18, 12/18, 9/18, 15/18`). All three voting validators passed. See [`evidence/baseline_attempt42.jsonl`](./evidence/baseline_attempt42.jsonl).

**After** (`message_drop=0.05`, same attempt #42, nothing else changed): 2 of 18 proposal messages were dropped (`kind:"dropped"`, to `voter-13` and `voter-17`). Those two voters never voted; the coordinator received only 16/18 votes and never reached its completion condition, so it sent **zero** `result:` messages. The simulation ran to completion with the vote permanently unresolved &mdash; not delayed, unresolved. See [`evidence/drop05_attempt42.jsonl`](./evidence/drop05_attempt42.jsonl).

To check this wasn't a fluke of one attempt, the same scenario was re-run at scale, driving `nest_core.runner.ScenarioRunner` directly (to avoid one process per attempt) across many different attempt numbers:

| Attempts (n) | Froze on round 1 | Completed all 5 rounds |
|---|---:|---:|
| 1,000 | 846 (84.60%) | 0 (0.000%) |
| 10,000 | 8,418 (84.18%) | 2 (0.020%) |
| 100,000 | 84,345 (84.34%) | 6 (0.006%) |
| **Theoretical** | **84.23%** | **~0.0098%** |

Raw per-attempt results for the 1,000-attempt run: [`evidence/sweep_1000_attempts.csv`](./evidence/sweep_1000_attempts.csv).

To check whether 5% was a cherry-picked, unrealistically dramatic number, the same test was repeated at 1%, 2%, 10%, and 20% (200 attempts each): [`evidence/sweep_rate_curve.csv`](./evidence/sweep_rate_curve.csv).

| Drop rate | Froze on round 1 | Completed all 5 |
|---|---:|---:|
| 1% | 31.5% | 17.0% |
| 2% | 52.0% | 2.0% |
| 5% | 86.0% | 0.0% |
| 10% | 98.0% | 0.0% |
| 20% | 100.0% | 0.0% |

## What surprised me, and how I investigated it

I initially assumed round 1 would just "survive" or "fail" &mdash; but at 1,000 attempts, exactly 0 completed all 5 rounds, which read as "impossible." Running 10x more attempts (10,000) surfaced 2 completions, and 100,000 attempts surfaced 6 &mdash; so it isn't impossible, just rare (~1-in-10,000), matching the theoretical `0.158^5 ≈ 0.0098%` almost exactly. A "never happens" claim from 1,000 trials was a sample-size artifact, not a true zero.

I also assumed 5% was already a "dramatic" choice of drop rate. Testing 1%, 2%, 10%, and 20% showed the fragility isn't specific to 5% at all &mdash; at just 1% drop (ordinary network noise), 31.5% of attempts already freeze on round 1, and only 17% ever finish the full schedule. The real finding isn't "this scenario breaks at 5%," it's that **any nonzero message loss is dangerous** for a protocol with no retry logic, and the danger scales almost exactly as `1 − (1−rate)^36` predicts.

## Limitations

- Varying the attempt number changes both the drop pattern *and* voter yes/no behavior together, rather than isolating drop pattern alone. This shouldn't affect the freeze/no-freeze outcome (which depends only on message delivery, not vote content), but it wasn't independently controlled for.
- Only `voting` was measured this thoroughly. `auction` and `consensus` appear to share the identical "wait for all, no retry" pattern in their agent code, so similar curves are plausible there &mdash; but that's an untested generalization, not a measured claim.

## Tools and help used

Claude Code (Sonnet), used interactively as an AI coding agent &mdash; I asked questions, corrected wrong assumptions (mine and the model's), and made all judgment calls (scenario choice, which setting to change, how many attempts to run, what needed independent verification, when a claim needed more evidence before I'd trust it). It executed `nest` CLI commands, read NANDA Town source (`validators.py`, and the scenario agent files) to ground hypotheses in real code rather than guesses, and wrote a small Python driver script using `nest_core.runner` directly for the large Monte Carlo sweeps. No external tutorials beyond the project's own `docs/quickstart.md` and `docs/writing-a-scenario.md`.

## What I'd build next for NANDA Town

A "protocol resilience linter": given a scenario's agent code, statically flag any coordinator/leader logic that blocks on receiving from 100% of participants with no timeout or retry &mdash; exactly the bug class this experiment found in `voting` (and, from a code read, likely `auction` and `consensus` too). It would also be worth cross-checking validator code against a scenario's own `task.config` (e.g. `consensus`'s validator hardcodes a `2/3` quorum instead of reading the scenario's configured value) to catch validators that silently disagree with what the scenario is actually configured to do.

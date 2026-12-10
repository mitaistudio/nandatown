# Experiment: `network_partition` isolating one voter in the `voting` scenario

## Part A — Explore

Ran the built-in scenario as-is: `nest run voting` (1 proposer, 1
coordinator, 18 voters, seed 42, 5 rounds, `threshold: 0.5`, no failures).

Baseline results:

| metric | value |
|---|---|
| message_count | 370 |
| correlation IDs (send attempts) | 185 |
| delivery_rate | 1.000 |
| success_rate | 1.000 |
| validators | 3/3 PASS — `voting_tally_correct` (checked 5 rounds), `voting_all_counted`, `voting_no_double_vote` (checked 90 votes) |

## Part B — Experiment

**Setting changed:** added `failures.network_partition.groups`, splitting
the 20 agents into two groups — `["voter-0"]` alone, and everyone else
(`proposer-0`, `coordinator-0`, `voter-1`...`voter-17`) in the other. Only
change from the built-in scenario (see `voting.yaml` in this folder).

**Why this setting:** `task.config.threshold: 0.5` implies this protocol
only needs a simple majority to decide anything, which suggested it should
tolerate losing a small minority of voters without issue. Reading
`CoordinatorAgent` in `voting.py` says otherwise:

```python
all_voted = len(self._votes[round_num]) >= self._num_voters
```

The coordinator only tallies a round once it has heard from **all 18**
voters — no timeout, no partial quorum. And `ProposerAgent` only starts
round *N+1* after receiving round *N*'s result from the coordinator. So on
paper, this scenario needs unanimous delivery just to make a single
decision, regardless of the 50% threshold. `network_partition` is the
cleanest way to test that directly: unlike `message_drop`, it deterministically
and permanently removes one agent from the conversation instead of
probabilistically dropping some messages, so the effect (if any) is
unambiguous and 100% reproducible.

**Hypothesis (written before running):** isolating a single voter —
5.6% of the 18 — will not just lower the tally, it will permanently stall
the coordinator at 17/18 votes for round 1. Since the proposer never
receives a result, none of the remaining 4 rounds will run either. The
whole 5-round election fails on the loss of one agent, not from any
malicious behavior, just absence.

**Result:**

| metric | baseline | voter-0 partitioned | Δ |
|---|---|---|---|
| rounds completed | 5 | **0** | total stall |
| message_count | 370 | 69 | −81% |
| correlation IDs | 185 | 35 | −81% |
| votes counted | 90 | 17 | (only round 1 ever ran) |
| dropped events | 0 | 1 | — |
| delivery_rate | 1.000 | 0.971 | small drop |
| success_rate | 1.000 | 0.971 | small drop |
| validators | 3/3 PASS (real checks) | 3/3 PASS (**vacuous**) | `voting_tally_correct` checked **0 rounds** |

The hypothesis held, and the size of the effect matches it closely:
`nest inspect` shows the proposer sends its 18 initial `propose:` messages
in round 1 (one of them, to `voter-0`, is the scenario's single `dropped`
event) and then never sends anything again — `sent=18 recv=0`. Round 2
never starts because round 1 never resolves. Only 17 of the 18 voters ever
cast a vote; the 18th (`voter-0`) never even receives the proposal.

**Investigation — the validators hide the failure instead of catching
it:** all three validators still report PASS after the partition, which
looks reassuring until you read *why*. `voting_all_counted` and
`voting_no_double_vote` are checking the 17 votes that did arrive, and
those 17 are internally consistent — so PASS is correct but uninformative.
`voting_tally_correct` is the interesting one: its detail literally says
"checked 0 rounds." It never saw a completed round to check, so it can't
fail — an empty check reports success by default, on a scenario in which
the election never actually decided anything. A human skimming three green
checkmarks would have no signal that the vote was frozen forever after
round 1.

**Takeaway:** the `threshold: 0.5` in `task.config` describes what counts
as a *majority* once votes are in — it says nothing about how many votes
have to arrive before the coordinator will even look. Liveness here
requires 100% message delivery among 18 agents, so the practical fault
tolerance of this "majority vote" protocol is zero: one absent or
unreachable voter, out of any number of voters, is enough to permanently
halt every future round. The 50% number in the config never even comes
into play unless all 18 votes are already in hand.

## How to reproduce

```bash
pip install "nest-core[plugins]"   # or: git clone + uv sync, from this repo

# Baseline
nest run voting -o ./traces/voting.jsonl
nest report ./traces/voting.jsonl -o voting-report-baseline.html

# Partitioned (voter-0 isolated) — from this folder
nest run voting.yaml
nest report ./traces/voting-partition.jsonl -o voting-report-partition.html

# Validators for both
python -c "
from pathlib import Path
from nest_core.validators import validate_trace
for r in validate_trace(Path('traces/voting.jsonl'), 'voting'):
    print(('PASS' if r.passed else 'FAIL'), r.name, r.detail)
"
python -c "
from pathlib import Path
from nest_core.validators import validate_trace
for r in validate_trace(Path('traces/voting-partition.jsonl'), 'voting'):
    print(('PASS' if r.passed else 'FAIL'), r.name, r.detail)
"
```

Same seed (42) produces byte-identical traces, so these commands should
reproduce every number in this README exactly.

## AI and other tools used

Claude Code (Anthropic) was used throughout: to set up the local
environment (`uv`, Python 3.12, `uv sync`), read `CoordinatorAgent`'s
source in `voting.py` to ground the hypothesis in the actual tally logic
before running anything, run `nest run` / `nest report` / `nest inspect`
for both configurations, verify the dropped-message claim directly against
the raw trace, and help connect the vacuous `voting_tally_correct` PASS to
the missing timeout logic.

## Files in this folder

- `voting.yaml` — scenario config, `failures.network_partition.groups`
  isolating `voter-0` is the only change from the built-in `voting` scenario
- `voting-report-baseline.html` — `nest report` output for the unmodified scenario
- `voting-report-partition.html` — `nest report` output with `voter-0` partitioned

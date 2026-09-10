# Raising the consensus quorum: where safety validators go quiet

**Scenario:** [`scenarios/consensus_quorum_cliff.yaml`](../../../../scenarios/consensus_quorum_cliff.yaml)
**One setting changed:** `task.config.quorum`, `0.667` → `0.9`

## Part A — the baseline

I ran the built-in `consensus` scenario: 1 leader, 19 followers, 5 rounds,
seed 42.

```
$ nest run consensus
$ nest inspect ./traces/consensus.jsonl
  Total events: 382   Agents: 20   Messages: 342
```

Validators reported `checked 1 committed rounds`, which surprised me — the
config says `rounds: 5`. Reading
`nest_core/scenarios_builtin/consensus.py` explained it. The leader only
re-proposes while it has *not* yet succeeded:

```python
self._round += 1
if self._round <= self._rounds and not reached:
```

So `rounds: 5` is a retry budget, not a workload. Followers vote accept with
p = 0.7 (`ctx.rng.random() > 0.3`), and the leader commits when
`accepts / total >= quorum`. Seed 42 aborted at 12/19 and 11/19, then
committed at 13/19 in round 3 and stopped.

## Part B — the experiment

### Why I chose `quorum`

`failures.message_drop` is the knob the quickstart already suggests, and its
effect is monotone and unsurprising. `quorum` interested me more because it
is the one setting that trades the two properties consensus protocols are
actually judged on *against each other*: raising it makes agreement harder to
corrupt (safety) and harder to reach (liveness). I wanted to see whether the
test rig would show me both sides of that trade or only one.

### Hypothesis

With 19 followers at p = 0.7, the expected tally is 13.3 accepts. A 0.9
quorum needs `ceil(0.9 × 19) = 18`. Binomial P(X ≥ 18) ≈ 0.010 per round, so
over a 5-round budget I predicted **≈ 5 % chance of ever committing — i.e.
almost certainly zero commits**, and, because the leader now never stops
early, **the full 5 rounds of traffic**: 5 × 57 = 285 messages versus the
baseline's 171. More talking, no decision.

### Result

| | baseline `quorum: 0.667` | experiment `quorum: 0.9` |
|---|---|---|
| rounds run | 3 | 5 |
| messages sent | 171 | 285 (+67 %) |
| committed rounds | 1 (round 3) | **0** |
| per-round tallies | 12/19, 11/19, **13/19** | 12/19, 11/19, 13/19, 10/19, 15/19 |
| `consensus_agreement` | PASS | **PASS** |
| `consensus_validity` | PASS | **PASS** |
| `consensus_no_conflict` | PASS | **PASS** |

Both predictions held: zero commits, 285 messages.

Two things are worth pausing on.

**The first three tallies are identical (12, 11, 13) in both runs.** That is a
useful determinism check: `quorum` changes only the leader's decision rule,
not the followers' random draws, so the two runs are genuinely comparable
rather than two different random worlds.

**All three validators still PASS with zero committed rounds.** Their own
detail strings say so: `checked 0 committed rounds`. They are safety
properties quantified over committed rounds, so an empty set satisfies them
vacuously. A protocol that has completely stopped deciding scores *identically*
to one that decides correctly — in fact it passes more comfortably, because
there is nothing left to contradict. That is the finding I did not expect
going in, and it is a property of the test rig rather than of the protocol:
Nanda Town's `consensus` validators check that agreement is never *wrong*, and
nothing checks that agreement is ever *reached*. The README's own caution that
validators are "regression signals, not formal proofs" is doing real work here.

## Investigation — where is the actual cliff?

If liveness dies somewhere, I wanted the location, so I swept the same single
setting (seed 42, everything else fixed):

| quorum | 0.5 | 0.6 | 0.667 | 0.7 | 0.75 | 0.8 | 0.85 | 0.9 | 1.0 |
|---|---|---|---|---|---|---|---|---|---|
| commit round | 1 | 1 | 3 | 5 | 5 | never | never | never | never |
| messages | 57 | 57 | 171 | 285 | 285 | 285 | 285 | 285 | 285 |

The cliff is **not** near 0.9. It sits between 0.75 and 0.8, and it is not a
round number: the best tally the run ever achieves is 15/19, so the protocol
commits for any quorum ≤ 15/19 = 0.789473… and never above it. Bisecting
confirms it exactly:

```
quorum=0.7894 -> commit at round 5
quorum=0.7895 -> NEVER
```

Two consequences. First, the effective knob is a step function with only 20
reachable values (k/19); anything between 0.667 and 0.684 is the same protocol.
Second, `quorum: 0.7` and `0.75` "work" only in the sense that they scrape a
commit on the *last* round of the retry budget, at 5× the message cost of
`0.6`. They are one unlucky draw from behaving like 0.9. A single pass/fail run
would have called them healthy.

Finally, to check that "0 commits" was systematic and not seed-42 bad luck, I
ran quorum 0.9 across 20 seeds: **1 of 20 reached consensus** (seed 13, peaking
at 18/19). That matches the ≈5 % predicted analytically, which is a reassuring
sign that the simulator's randomness is behaving as the binomial model says it
should.

## Reproducing

```bash
pip install "nest-core[plugins]"          # needs Python 3.12+
nest run consensus                        # baseline
nest run scenarios/consensus_quorum_cliff.yaml
nest inspect ./traces/consensus_quorum_cliff.jsonl

python -c "
from pathlib import Path
from nest_core.validators import validate_trace
for r in validate_trace(Path('traces/consensus_quorum_cliff.jsonl'), 'consensus'):
    print(('PASS' if r.passed else 'FAIL'), r.name, '-', r.detail)
"
```

Per-round outcomes are recoverable straight from the trace: the leader's
`result:<round>:<outcome>:<accepts>/<total>` messages carry the whole story.

## Limits

- One scenario, one protocol, mostly one seed. The 20-seed check covers only
  quorum 0.9; I did not sweep seeds across the whole quorum range.
- p = 0.7 is hardcoded in the follower, so "how strict a quorum is too strict"
  is entirely relative to that acceptance rate. The cliff location is a fact
  about this scenario, not about quorum systems generally.
- `consensus.py` is explicitly "a simplified voting protocol, not a full BFT
  implementation" — it has no leader failover, so I am measuring the retry
  budget of a single fixed leader, not real consensus liveness.
- I did not modify the validators. Adding a liveness validator would be the
  obvious follow-up, but the task asked for one setting and an explanation,
  not new code.

## Use of AI and other help

Written with Claude (Claude Code). I chose the scenario and the setting and
framed the hypothesis; Claude ran the sweeps, wrote the small trace-parsing
scripts under `traces/`, read `consensus.py` to explain the `rounds` behaviour,
and drafted this README. I checked every number in the tables above against
the actual command output, and the binomial estimate (P(X ≥ 18) ≈ 0.010,
≈5 % over five rounds) was computed independently of the simulation and then
compared with the 1-in-20-seeds result. No other external sources were used
beyond the repository's own `README.md`, `docs/quickstart.md`, and source.

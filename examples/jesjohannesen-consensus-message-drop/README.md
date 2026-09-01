# Experiment: 5% message drop kills the consensus scenario, and every validator passes

**Changed `failures.message_drop: 0.0 -> 0.05` in the `consensus` scenario. See `scenario.yaml`.**

## Why this setting

I started by reading how the scenario works (`nest_core/scenarios_builtin/consensus.py`):
a leader proposes a value to 19 followers, each follower accepts with probability 0.7,
and the leader waits until it holds **exactly 19 votes** before announcing a result.
There is no timeout and no retry. So a single lost propose or lost vote should freeze
the round forever, with no error and no next round.

I also read the three consensus validators (`nest_core/validators.py`). All of them
iterate over *committed* rounds. A run that commits nothing has nothing to check.

The question: **what does a small, realistic loss rate do to a protocol that assumes a
perfect network, and does the tool notice?**

## Baseline (message_drop 0.0)

Three rounds, committed on the third:

```
result:1:aborted:12/19
result:2:aborted:11/19
result:3:committed:13/19
```

Round 1 missed quorum by a single vote (12/19 = 63%, quorum 66.7% needs 13).
message_count 342, delivery_rate 1.0, all three validators PASS.

## Hypothesis (written before running, see `HYPOTHESIS.md`)

Each round needs 38 protocol-critical deliveries (19 proposes + 19 votes).

| # | Prediction | Result |
|---|---|---|
| 1 | Silent stall in round 1 with probability 0.95^38 ≈ 86%; no commit at all with ≈ 99.7% | **Correct.** Stalled in round 1 |
| 2 | Zero `result:` messages in the trace | **Correct.** None |
| 3 | About 2 drops, delivery_rate ≈ 0.95, message_count ≈ 70 | **Roughly right.** 3 drops, 0.917, 69 |
| 4 | All three validators PASS with "checked 0 committed rounds" | **Correct.** Verbatim |
| 5 | Leader receives fewer than 19 round-1 votes and the trace simply ends | **Correct.** 16 votes |

Prediction 3 was optimistic. On only 36 deliveries, 3 drops (8.3%) is ordinary noise
around a 5% rate, not evidence of anything.

## Evidence

| | Baseline | message_drop 0.05 |
|---|---|---|
| rounds run | 3 | 1 (never finished) |
| result messages | 3 | **0** |
| sends / receives | 171 / 171 | 36 / 33 |
| message_count | 342 | 69 |
| dropped_count | 0 | 3 |
| delivery_rate | 1.000 | 0.917 |
| votes held by leader, round 1 | 19 | **16** |
| consensus_agreement | PASS (1 committed round) | PASS (0 committed rounds) |
| consensus_validity | PASS | PASS |
| consensus_no_conflict | PASS | PASS |

The three dropped messages, straight from the trace:

```
dropped  leader-0    -> follower-13   propose:1:55
dropped  leader-0    -> follower-17   propose:1:55
dropped  follower-16 -> leader-0      vote:1:reject
```

Both failure paths happened in the same round: two followers never saw the proposal, and
one follower's vote never arrived. The leader holds 16 of the 19 votes it insists on and
waits forever. No error is raised anywhere. The run "completes".

## Investigation

**1. Every instrument says the run is fine.** delivery_rate of 0.917 reads as "mild
degradation". dropped_count of 3 reads as "a few packets". The validators print the same
three PASS lines as the healthy baseline; the only tell is the phrase "checked 0 committed
rounds", which is easy to read as a clean bill of health. Nothing measures liveness. The
marketplace scenario has an `all_responded` validator that would have caught this; the
consensus scenario has no equivalent.

**2. The obvious fix is a timeout. It is not obviously safe.** I checked what the leader
would have decided if it had timed out and used the 16 votes it held. Because follower
RNGs are per-agent and independent of the failure RNG, the 17 followers that did vote cast
exactly the same votes as in baseline (verified: zero differences). All three affected
followers, 13, 16 and 17, voted **reject** in baseline. So the leader was holding
12 accepts and 4 rejects:

- Decide on received votes: 12/16 = 75% ≥ 66.7% → **commit in round 1**
- Baseline, full electorate: 12/19 = 63% → **abort**

The lost messages happened to be exactly the dissenting ones. A timeout-based leader would
have committed a value the full electorate rejected. Worse, `consensus_agreement` would
have blessed it, because it tallies votes that were *sent* (12/17 = 70.6%) rather than
votes over the electorate. The scenario's rigid "wait for all 19" rule is the only thing
standing between this run and a quorum violation. Message loss did not just cost liveness
here; it created a safety trap for the naive fix.

**3. What a correct fix looks like.** Quorum must be a fraction of the *electorate*, not of
the votes received: commit only when accepts ≥ ceil(0.667 × 19) = 13, abort when rejects
exceed 19 − 13 = 6, and time out into a retry otherwise. On this run that gives 12 accepts,
4 rejects, 3 unknown: undecided, so the leader should re-solicit the three missing votes.
That is the difference between "consensus" and "counting whoever showed up".

## What I take away

1. A 5% loss rate produced a 100% protocol failure, silently. The design assumption
   ("every message arrives") is invisible in the YAML and only visible in the code.
2. The tool's validators check safety properties on committed rounds. They cannot see a
   run that never commits. Passing validators on a failed run is a worse signal than a
   failing validator, because it looks like success.
3. The tempting fix, deciding on partial votes, would have flipped this exact run from
   abort to commit against the electorate's actual majority. Reading the dropped messages
   in the trace is what exposed that.

## Reproduce

```bash
pip install "nest-core[plugins]"
nest run consensus                                                        # baseline
nest run examples/jesjohannesen-consensus-message-drop/scenario.yaml      # experiment

grep -o '"msg":"result:[^"]*"' traces/consensus_drop05.jsonl | sort | uniq -c   # empty
grep '"kind":"dropped"' traces/consensus_drop05.jsonl                           # the 3 drops
grep -c '"agent":"leader-0".*"kind":"receive".*vote:1:' traces/consensus_drop05.jsonl   # 16
grep -c '"agent":"leader-0".*"kind":"receive".*vote:1:accept' traces/consensus_drop05.jsonl   # 12

python -c "
from pathlib import Path
from nest_core.validators import validate_trace
for r in validate_trace(Path('traces/consensus_drop05.jsonl'), 'consensus'):
    print(('PASS' if r.passed else 'FAIL'), r.name, '-', r.detail)
"
```

## Use of AI and other help

I used Claude Code as a study partner. It read the consensus agent code and validators
and explained the mechanics, laid out four candidate settings with predicted outcomes, and
helped me sharpen the hypothesis into numbered, checkable predictions after I ran the
baseline. I chose message_drop, wrote the hypothesis file before running, and ran the
scenario, report, validators and trace greps myself. Claude then ran the counterfactual
vote comparison against both traces and drafted this README from my outputs, which I
reviewed and edited. All numbers come from the two traces and can be regenerated with the
commands above.

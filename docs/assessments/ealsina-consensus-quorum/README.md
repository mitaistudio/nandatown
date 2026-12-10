# Consensus: raising the quorum, and two ways the protocol fails quietly

**Author:** Eduard Alsina (<alsina@mit.edu>, [@ealsina](https://github.com/ealsina))
**Scenario:** `consensus` (Tier 1, state-machine brains, fully deterministic)
**Setting changed:** `task.config.quorum`, `0.667 -> 0.8`

---

## Part A - What the baseline does

`nest run consensus` runs 1 leader and 19 followers. The leader proposes a
value; each follower votes `accept` with probability 0.7
(`ctx.rng.random() > 0.3`); the leader tallies and commits if
`accepts / total >= quorum`. If a round aborts, the leader proposes again,
up to `rounds: 5`.

Baseline (`seed: 42`, `quorum: 0.667`):

| round | accepts | ratio | outcome |
|------:|--------:|------:|---------|
| 1 | 12/19 | 0.632 | aborted |
| 2 | 11/19 | 0.579 | aborted |
| 3 | 13/19 | 0.684 | **committed** |

382 trace events, 342 messages. Reruns are byte-identical.

## Part B - The experiment

**Hypothesis, written before running.** Because votes are i.i.d. Bernoulli(0.7),
accepts per round is `Binomial(19, 0.7)`. A round commits iff
`accepts >= ceil(quorum * 19)`. That is a *step* function of the quorum, so I
predicted the change would be sharp rather than gradual:

| quorum | min accepts | P(round commits) | P(run commits in 5 rounds) |
|-------:|------------:|-----------------:|---------------------------:|
| 0.667 | 13 | 0.666 | **0.996** |
| 0.800 | 16 | 0.133 | **0.511** |

Raising the bar by 0.133 should cost ~49 percentage points of commit rate,
because it moves the requirement from 13 accepts to 16 - and the binomial mass
between 13 and 16 is most of the distribution.

**Method.** One variable. Both arms use the same scenario file with only
`quorum` differing, swept over seeds 1-100 (`sweep.py`). Because failures are
off and the per-agent RNGs are untouched, the vote draws are *identical* across
arms - at `seed: 42` both arms produce accepts `[12, 11, 13]`. Only the
threshold moved.

**Result.**

| quorum | predicted | observed (n=100) |
|-------:|----------:|-----------------:|
| 0.667 | 0.996 | **1.000** |
| 0.800 | 0.511 | **0.580** |

The prediction holds. 0.580 vs 0.511 is ~1.4 standard errors
(SE ~ 0.05) - within noise, not a model failure.

The same model predicts a second, independent quantity - the mean number of
rounds tallied before stopping - and that matches too:

| quorum | predicted mean rounds | observed (n=100) |
|-------:|----------------------:|-----------------:|
| 0.667 | 1.50 | **1.61** |
| 0.800 | 3.83 | **3.75** |

## What surprised me

I went looking for how loss interacts with the quorum and found something
bigger. The QuickStart suggests `failures.message_drop: 0.0 -> 0.05` as a first
experiment - in the `marketplace` context, watching `delivery_rate` and
`deal_rate`. Carrying that same knob over to `consensus` is the obvious next
move, and there it does not degrade the rate. It stops the run entirely.

| message_drop | rounds tallied (seed 42) | trace events |
|-------------:|-------------------------:|-------------:|
| 0.0 | 3 | 382 |
| 0.01 | **0** | 114 |
| 0.05 | **0** | 112 |

At 1% loss the protocol produces *no tally at all*, with no error and a zero
exit code. The cause is in
[`consensus.py`](../../../packages/nest-core/nest_core/scenarios_builtin/consensus.py):

```python
self._votes.setdefault(rnd, []).append(vote)
if len(self._votes[rnd]) < self._num_followers:
    return
```

The leader tallies only on votes from **all 19** followers. There is no timeout
and no partial-quorum path. Round 1 needs 19 proposes plus 19 votes delivered -
38 independent survivals - so it completes with probability `(1-d)^38`. And
because the leader only re-proposes *after* a tally, one lost message in round 1
stalls the run permanently. The retry logic is unreachable.

That model predicts the stall rate exactly; measured against 60 seeds per point
(`dropsweep.py`):

| `message_drop` | observed tally rate (n=60) | predicted `(1-d)^38` |
|---------------:|--------------------------:|---------------------:|
| 0.0 | 1.000 | 1.000 |
| 0.005 | 0.767 | 0.827 |
| 0.01 | 0.650 | 0.683 |
| 0.02 | 0.517 | 0.464 |
| 0.05 | 0.133 | 0.142 |
| 0.1 | 0.017 | 0.018 |

The deeper point: **quorum is a liveness knob that only matters when the network
is perfect.** A protocol needing unanimity to evaluate a 2/3 threshold does not
tolerate 2/3 - it tolerates nothing.

## `success_rate` does not measure success

Before trusting my own numbers I checked them against the tool's built-in
metrics, and they disagree:

| run | outcome | reported `success_rate` | `delivery_rate` |
|---|---|---:|---:|
| baseline, quorum 0.667 | commits in round 3 | 1.0000 | 1.0000 |
| quorum 0.8 | **never commits** | **1.0000** | 1.0000 |
| `message_drop: 0.05` | **deadlocked** | 0.9167 | 0.9167 |

`success_rate` is numerically identical to `delivery_rate` in every run: it
measures whether *messages arrived*, not whether *consensus was reached*. A run
that commits nothing reports a perfect score, and the deadlocked run scores 0.92
only because 1 message in 12 was dropped - its 0.92 reflects the drop rate, not
the total protocol failure.

This matters for reading the rest of this report: my commit rates come from
parsing `result:` messages out of the trace (`analyze.py`), not from
`success_rate`. If you run `nest report` on both arms you will see 1.0000 twice.
That is the metric being blind, not a contradiction of the numbers above.

## The validators pass anyway

This is the part I would flag to the team:

```
$ validate_trace(Path('traces/drop_0.05.jsonl'), 'consensus')
  PASS consensus_agreement    - checked 0 committed rounds
  PASS consensus_validity     - all 0 committed values were proposed
  PASS consensus_no_conflict  - checked 0 rounds
```

All three validators report **PASS on a completely deadlocked run**. They encode
*safety* properties - nothing bad happened - and a system that does nothing
satisfies those vacuously. There is no *liveness* property asserting the
protocol eventually commits. A regression that bricks consensus entirely would
ship green.

The repo's own docs warn that validators are "regression signals, not formal
proofs." This is a concrete instance: the signal is real but one-sided.

Taken with the metric above, `consensus` currently has **no automatic signal of
any kind** that distinguishes a healthy run from one that never reaches
agreement. The headline metric says 1.0, all three validators say PASS, and the
exit code is 0.

## What I would build next

A `validate_consensus_liveness` check: assert at least one round was tallied,
and that a run which aborted did so with evidence of a real vote, not silence.
Roughly ten lines next to the existing validators, and it converts the failure
above from invisible to loud. A timeout path in `LeaderAgent` - tally on
quorum-eligible votes after N ticks rather than on all N - would be the actual
fix, but the validator is the thing that makes the bug *visible*, which matters
more.

## Reproducing

```bash
pip install "nest-core[plugins]"
nest run scenarios/consensus_baseline.yaml     # 3 rounds, commits
nest run scenarios/consensus_quorum080.yaml    # 5 rounds, never commits
python predict.py                              # a-priori binomial prediction
python sweep.py 0.0                            # quorum x 100 seeds
python dropsweep.py                            # drop rate x 60 seeds
```

`evidence/` holds the raw traces for the three seed-42 runs and the quorum
sweep results.

## Tools used

Claude Code (Opus) drove the environment setup, the seed sweeps, and this
write-up; I directed the experiment design and reviewed the traces and the
`consensus.py` source that explains the stall. Python 3.12 on Windows 11,
`nest-core` 0.1.4.

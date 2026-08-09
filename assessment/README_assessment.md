# Consensus: what happens when a single follower is isolated

MIT AI Studio Fall 2026 (MAS.665) NANDA Town Assessment.

**Scenario:** `consensus` (1 leader, 19 followers, quorum 0.667, up to 5 rounds)
**Setting changed:** `failures.network_partition` (one setting only)

## The change

The original scenario has no partition. I added a single `network_partition` group that
isolates one follower from everyone else:

```yaml
failures:
  message_drop: 0.0            # unchanged
  network_partition:           # the only setting I changed
    groups:
      - ["follower-0"]
      - ["leader-0", "follower-1", ..., "follower-18"]
```

`task.config` (`rounds: 5`, `quorum: 0.667`) and `message_drop` were left untouched.
Apart from the partition, only the `output.trace` path differs, so the two runs write
separate trace files.

This is the mildest partition the scenario allows: a single cut link, 1 agent out of 20.

## Hypothesis

The scenario advertises `quorum: 0.667`, which reads as fault tolerance. With 18 of 19
followers still reachable (94.7%), a two-thirds threshold should be met easily.
I expected the isolated follower to be harmless and the protocol to still commit.

## Evidence

| | baseline | one follower isolated |
|---|---|---|
| messages | 342 | 73 |
| dropped | 0 | 1 |
| leader sent / received | 114 / 57 | 19 / 18 |
| rounds started | 1, 2, 3 | 1 |
| rounds finished | 3 (`aborted`, `aborted`, `committed`) | **0** |
| `delivery_rate` | 1.0000 | **0.9730** |
| `success_rate` | 1.0000 | **0.9730** |

**Baseline:** the leader missed quorum in rounds 1 and 2 (`aborted`), then reached it in
round 3 (`committed`) and stopped. Consensus worked, it just took a few tries.

**After isolating `follower-0`:** the leader sent 19 proposals but received only 18 votes.
`follower-0` never received its proposal (1 dropped), so it never voted. The trace contains
**no `committed` and no `aborted` line at all**, and proposals stop at round 1. Not one round
ever finished.

## Investigation

The surprise was the gap between the metric and reality: `success_rate` read **97.3%** while
the protocol was completely stalled.

Reading `nest_core/scenarios_builtin/consensus.py` explained it. The leader tallies only after
this guard:

```python
if len(self._votes[rnd]) < self._num_followers:
    return
```

It waits for **all 19** votes before it ever evaluates quorum, and there is no timeout and no
retry. So a quorum below 1.0 looks fault tolerant but is not: vote collection silently requires
unanimous *delivery*. One missing vote is enough to hang the whole protocol forever.

I confirmed this two ways:

1. Grepping the traces. The baseline contains `result:1:aborted`, `result:2:aborted` and
   `result:3:committed`. The partitioned run contains no `result:` line at all, which means
   the tally never ran.
2. A control run isolating *every* follower (`consensus_partition_all`, `delivery_rate` 0.0,
   19 dropped) stalls in exactly the same place. Blocking 1 agent and blocking 19 produce the
   same outcome for the protocol: zero rounds finished.

The metric counts messages delivered, not whether the task progressed, so it never noticed.

## Files

```
assessment/
  README_assessment.md
  scenarios/
    consensus_baseline.yaml           # unmodified built-in scenario
    consensus_partition.yaml          # the experiment: one follower isolated
    consensus_partition_all.yaml      # control: every follower isolated
  assessment_traces/
    consensus_baseline.jsonl
    consensus_partition.jsonl
    consensus_partition_all.jsonl
  reports/
    report_consensus_baseline.html
    report_consensus_partition.html
    report_consensus_partition_all.html
```

Traces live under `assessment_traces/` because `traces/` is git-ignored.

## Reproduce

```bash
pip install "nest-core[plugins]"
nest run assessment/scenarios/consensus_baseline.yaml
nest run assessment/scenarios/consensus_partition.yaml
nest report ./traces/consensus_partition.jsonl -o report.html
```

On Windows I ran the CLI as `python -m nest_core.cli <command>`.

## Use of AI and other help

I used Claude Code (Sonnet for running scenarios and generating commands, Opus for
discussing hypotheses and experiment design).

Claude Code first set up a partition isolating *every* follower. I judged that too drastic
a departure from the baseline and narrowed it to a single follower, which is what produced
the interesting result. Rather than assuming how `network_partition` behaves, I had it read
the actual source (`FailureConfig`, the simulator, `consensus.py`) before designing the
experiment. I ran all commands and inspected the traces and metrics myself.

Docs used: `quickstart.md`, `writing-a-scenario.md`. No other human help.

# Quorum sensitivity: tightening safety makes the protocol *louder*

One-variable experiment on the built-in `consensus` scenario.

**Changed setting:** `task.config.quorum`, `0.667` → `0.9`. Nothing else — same
`seed: 42`, same 20 agents, same layers, `message_drop: 0.0`.

```
$ diff <(nest scenarios show consensus) consensus_quorum09.yaml
36c36
<     quorum: 0.667
---
>     quorum: 0.9
```

## Why this setting

The baseline run put the accept tallies right on the knife edge. With 19
followers, `ceil(0.667 × 19) = 13` votes are needed, and the three rounds
produced **12, 11, 13** accepts — the protocol committed on round 3 by exactly
one vote. A threshold that decides outcomes at ±1 vote is the most informative
knob in the file: small changes to it should be visible, and the effect should
be predictable to the integer.

It is also the more interesting half of a question the docs already answer.
The quickstart suggests raising `message_drop`, but it tells you the expected
result up front. `quorum` lets me commit to a number nobody handed me.

## Hypothesis (written before running)

`quorum: 0.9` needs `ceil(0.9 × 19) = 18` accepts. Because the seed is fixed and
each follower votes from its own RNG, **changing the quorum cannot change a
single vote** — it only changes how votes are counted. So the observed tallies
12/11/13 should reappear unchanged, and none of them reach 18.

| | baseline | predicted |
|---|---|---|
| outcome | committed @ round 3 | all rounds abort |
| rounds run | 3 | 5 |
| `message_count` | 342 | ~570 |

The message count goes **up**, which is the counterintuitive part: `rounds: 5`
is a cap, not a count — the protocol stops early on the first commit. Denying it
that commit makes it pay for all five rounds.

## Result

Confirmed, including the exact message count.

| | baseline `q=0.667` | experiment `q=0.9` |
|---|---|---|
| outcome | `result:3:committed:13/19` | all 5 rounds `aborted` |
| rounds run | 3 | 5 |
| `message_count` | 342 | **570** |
| validators | 3 PASS | 3 PASS |

```
baseline    r1 aborted 12/19   r2 aborted 11/19   r3 committed 13/19
experiment  r1 aborted 12/19   r2 aborted 11/19   r3 aborted   13/19
            r4 aborted 10/19   r5 aborted 15/19
```

Rounds 1–3 are vote-for-vote identical across the two runs. That is the
experiment's own control: it shows the quorum change touched the decision rule
and nothing else, so the difference in outcome is fully attributable to it.

## Two things worth flagging

**1. The headline metric is blind to this.** `nest report` shows
`success_rate = 1.0000` for *both* runs — including the one where consensus never
happened. `success_rate` here measures message delivery, not task outcome
(`delivery_rate` is also 1.0, `mean_latency` and `throughput` are 0 because
`in_memory` transport stamps every event `ts: 0.0`). Reading the report alone
would suggest the change did nothing. The signal lives in the `result:` lines of
the trace.

**2. All three validators pass vacuously.** With zero commits, they are
trivially satisfied — the detail strings say so if you read them
(`checked 0 committed rounds`). Source confirms it: `validate_consensus_agreement`,
`_validity`, and `_no_conflict` all iterate only over `committed_rounds`, so an
empty set skips every loop body. A protocol that never decides anything passes
every safety check. This is consistent with the quickstart's own heads-up that
validators are regression signals rather than proofs, but the failure mode is
sharp enough to be worth naming: **liveness is unchecked**.

## A likely bug found while investigating #2

`validate_consensus_agreement` hardcodes the 2/3 threshold rather than reading
`task.config.quorum`:

```python
if actual_accepts / actual_total < 2 / 3:
    violations.append(...)
```

So a scenario that configures a lower quorum and then correctly honors it gets
reported as a violation. Verified with a third run at `quorum: 0.5`:

```
result:1:committed:12/19          # 0.632 ≥ 0.5, correct per its own config
FAIL consensus_agreement - round 1: committed with only 12/19 accepts
```

The protocol did nothing wrong; the validator is asserting the default config
against a scenario that changed it. Happy to open this as a separate issue.

## Reproduce

```bash
nest run ./consensus_quorum09.yaml -o ./traces/consensus_quorum09.jsonl
nest inspect ./traces/consensus_quorum09.jsonl
```

Re-running the staged file reproduces the experiment trace byte-for-byte.

## Use of AI

Written with Claude (Claude Code). I chose the scenario and the variable; Claude
installed `nest-core`, ran the three simulations, parsed the `msg` fields out of
the JSONL into the round tables above, read the validator source to explain the
vacuous passes, and drafted this README. The `quorum: 0.5` run was Claude's
suggestion to turn the hardcoded-`2/3` observation from a code reading into
evidence. I reviewed the numbers against the raw traces before submitting.

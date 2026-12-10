**Author:** Carla Espallardo Ortega · MIT AI Studio Fall 2026 assessment
**Scenario:** `consensus` · **Changed:** `failures.message_drop` `0.0 → 0.2` · **Seed:** 42 (unchanged)

## What I changed

One line of `consensus.yaml`:

```yaml
failures:
  message_drop: 0.2    # was 0.0
```

Everything else is identical to the built-in `consensus` scenario. `seed: 42` was deliberately left untouched so the two traces are directly comparable. (`name` and `output.trace` were also renamed, for bookkeeping only.)

## Hypothesis (written before running)

Consensus needs a round trip: the proposal must reach a follower, and the vote must return. At 20% per-message loss the round trip survives with probability 0.8 × 0.8 = 0.64, so the leader should receive ≈ 12.2 of 19 votes. Quorum needs 0.667 × 19 ≈ 13.

I predicted the system would land just below quorum — that "20% loss" would really cost 36%, and `success_rate` would collapse rather than degrade smoothly.

**This was wrong**, and the reason is more interesting than the prediction.

## Result

| | baseline (0.0) | experiment (0.2) |
|---|---|---|
| Total events | 382 | 96 |
| Sends / receives / dropped | 171 / 171 / 0 | 28 / 16 / 12 |
| Rounds completed | 3 | 1 |
| `result` messages (commits) | 57 | **0** |
| `success_rate` | 1.0 | 0.5714 |
| `delivery_rate` | 1.0 | 0.5714 |
| Validators | 3 PASS, "1 committed rounds" | 3 PASS, **"0 committed rounds"** |

The leader sent 19 proposals; 9 arrived; those 9 voted; 7 votes returned. No value was ever committed.

## Three findings

### 1. The validators passed vacuously

```
PASS consensus_agreement - checked 0 committed rounds
PASS consensus_validity  - all 0 committed values were proposed
PASS consensus_no_conflict - checked 0 rounds
```

All green, over zero observations. 

### 2. The failure threshold is one message, not the quorum

I swept the drop rate to locate the cliff:

| `message_drop` | messages dropped | `result` msgs | committed |
|---|---|---|---|
| 0.0 | 0 | 57 | YES |
| **0.01** | **1** | 0 | **NO** |
| 0.05 | 3 | 0 | NO |
| 0.10 | 6 | 0 | NO |
| 0.20 | 12 | 0 | NO |

A single lost message is as fatal as a 20% loss rate. There is no graceful degradation and the quorum threshold is never reached, because it is never evaluated.

The leader will not tally until **all 19** votes have arrived. So `quorum: 0.667` is a threshold on the *content* of the votes (accept vs reject), not on *participation*. Under any message loss the leader blocks forever, never emits `result`, and never advances to round 2.

This is consistent with the documented limitation that reference scenarios "check whether agents *interact*, not whether a real implementation of the protocol *is correct*". The point of writing it down is that the `quorum` parameter reads as partial-failure tolerance, and it is worth knowing that it isn't.

### 3. Seed 42 is a tail draw, not a bug

Seed 42 dropped 10 of 19 proposals — p ≈ 0.0016 at a configured rate of 0.2, and an overall observed rate of 42.9%. Before concluding the injector was broken, I re-ran across eight seeds:

```
seed 42:   dropped=12/28  rate=0.429   ← outlier
seed 1:    dropped= 5/34  rate=0.147
seed 2:    dropped= 7/35  rate=0.200
seed 3:    dropped= 7/34  rate=0.206
seed 7:    dropped= 9/33  rate=0.273
seed 99:   dropped= 8/33  rate=0.242
seed 123:  dropped= 6/35  rate=0.171
seed 2024: dropped= 6/35  rate=0.171
```

The injector is correct. The default seed simply draws from the tail — worth knowing, because anyone reproducing this with the shipped seed sees a harsher result than the configured rate implies.

## Reproduce

```bash
pip install "nest-core[plugins]"
nest run consensus                        # baseline
nest run ./consensus-drop.yaml            # this scenario
nest inspect ./traces/consensus_drop20.jsonl

python -c "
from pathlib import Path
from nest_core.validators import validate_trace
for r in validate_trace(Path('traces/consensus_drop20.jsonl'), 'consensus'):
    print(('PASS' if r.passed else 'FAIL'), r.name, '-', r.detail)
"
```

## Notes

- `duration` and `mean_latency` are `0.0` in both traces. This is expected: the default `in_memory` transport is zero-latency, as documented in the README. It is not evidence about speed.
- I did not change the implementation. The finding is an observation about the reference scenario, not a proposed fix.

## Use of AI and other help

Claude (Anthropic, Opus) in Cowork mode, used conversationally throughout: explaining the quickstart and scenario guide in plain language, walking me through macOS setup (Python 3.14, venv), deriving the round-trip probability behind my hypothesis, and suggesting the drop-rate sweep, the seed sweep, and the source read that explained the result. I ran every scenario and both sweeps on my own machine and inspected the traces myself. Documentation: `docs/quickstart.md`, `docs/writing-a-scenario.md`, repo `README.md`, and the `nest_core` source. No human help.

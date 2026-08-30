# Voting: threshold 0.5 → 0.8 flips four of five decisions — and no validator checks decisions

MIT AI Studio (MAS.665) NANDA Town assessment. One setting changed in the built-in
`voting` scenario:

```yaml
task:
  config:
    threshold: 0.8   # built-in default: 0.5
```

## Why this setting, and what I expected

`threshold` is a pure decision rule: voters draw their votes before the threshold is
ever consulted, so with a fixed seed both runs contain the identical 90 votes — only
the coordinator's passed/rejected classification can change. Voters vote yes with
p = 0.7, and 0.8 of 18 voters means ≥ 15 yes votes; P(Bin(18, 0.7) ≥ 15) ≈ 0.165.
Prediction: most or all of the 5 rounds flip from passed to rejected, and the
validation layer reflects a governance change of this size.

## Results (seed 42, nest-core 0.1.4)

| Round | Yes/18 | threshold 0.5 | threshold 0.8 |
|------:|-------:|:--------------|:--------------|
| 1     | 12     | passed        | **rejected**  |
| 2     | 11     | passed        | **rejected**  |
| 3     | 12     | passed        | **rejected**  |
| 4     |  9     | passed        | **rejected**  |
| 5     | 15     | passed        | passed        |

- `diff` of the two 410-event traces: **exactly 8 events differ** — the four flipped
  `result:` send/receive pairs. The only changed bytes are `passed` → `rejected`.
- Validator output is **byte-for-byte identical** on both runs: all three voting
  validators PASS (`voting_tally_correct`, `voting_all_counted`,
  `voting_no_double_vote`).

## The surprise: validators never look at the decision

The outcome flips matched my prediction; the silent validators did not. Two earlier
PRs (#26, #58) raised this same threshold, saw the same silence, and traced it to
`metrics.py` (`success_rate` is a delivery-rate alias). The root cause is one layer
down, in `nest_core/validators.py`: `validate_voting_tally` parses the
`passed`/`rejected` token out of each `result:` message and **discards it into an
unused variable, `_result_str`**. It checks that announced counts match actual votes —
arithmetic honesty — but no validator ever compares the decision against the tally and
the configured threshold.

**Takeaway:** the validation layer verifies evidence, not policy. A coordinator that
rejected 12/18 under a majority rule — or passed 5/18 — would sail through every
check. "The tally is correct" and "the decision followed the rules" are different
properties, and whoever controls the threshold controls the outcome, invisibly. The
fix is a ~10-line decision-consistency validator (recompute `yes/total >= threshold`
per round); not built here, per the do-not-overbuild guidance.

## Reproduce

```bash
pip install "nest-core[plugins]"                     # tested on 0.1.4
nest scenarios cp voting ./voting_baseline.yaml      # baseline (unmodified)
nest run ./voting_baseline.yaml      -o baseline.jsonl
nest run ./voting_threshold_080.yaml -o thresh080.jsonl
diff baseline.jsonl thresh080.jsonl                  # 8 events, passed→rejected
python -c "
from pathlib import Path
from nest_core.validators import validate_trace
for t in ['baseline.jsonl','thresh080.jsonl']:
    print(t, [str(r) for r in validate_trace(Path(t), 'voting')])
"
```

## AI assistance disclosure

I used Claude (claude.ai) to explore the repo, docs, and prior PRs and to pilot the
experiment design — including spotting the unused `_result_str` variable — and Claude
Code to run the CLI locally and prepare this branch. I personally ran both scenarios
and verified every number above on my machine.

# Marketplace: 5% Message-Drop Experiment

A minimal, single-variable experiment on the built-in `marketplace` scenario
(50 buyers × 50 sellers, seed 42, 10,000 ticks). It changes exactly one setting
relative to the shipped baseline and compares the resulting trace, metrics, and
validator results.

## Hypothesis

Introducing a 5% message-drop rate should **reduce completed deals**, because
buyer–seller negotiation and payment confirmation depend on reliable message
exchange. Dropped messages should break negotiation/payment chains and leave
some buy requests unanswered.

## Single change

`scenarios/marketplace_message_drop_05.yaml` is a copy of `scenarios/marketplace.yaml`
with only one line changed:

```diff
 failures:
-  message_drop: 0.0
+  message_drop: 0.05
```

Everything else (seed `42`, agent counts, layers, task config, duration) is
identical, so the run stays deterministic and any difference is attributable to
the single changed setting.

## Commands

Baseline:

```bash
nest run marketplace -o traces/marketplace-baseline.jsonl
nest inspect traces/marketplace-baseline.jsonl
nest report traces/marketplace-baseline.jsonl -o reports/baseline.html
python -c "
from pathlib import Path
from nest_core.validators import validate_trace
for r in validate_trace(Path('traces/marketplace-baseline.jsonl'), 'marketplace'):
    print(('PASS' if r.passed else 'FAIL'), r.name, '-', r.detail)
"
```

Modified (5% message drop):

```bash
nest run scenarios/marketplace_message_drop_05.yaml -o traces/marketplace-drop05.jsonl
nest inspect traces/marketplace-drop05.jsonl
nest report traces/marketplace-drop05.jsonl -o reports/drop05.html
python -c "
from pathlib import Path
from nest_core.validators import validate_trace
for r in validate_trace(Path('traces/marketplace-drop05.jsonl'), 'marketplace'):
    print(('PASS' if r.passed else 'FAIL'), r.name, '-', r.detail)
"
```

Environment: `nest-core` 0.1.4, Python 3.13.5, `nest doctor` → 7/7 checks passed.

## Baseline results (`message_drop: 0.0`)

`nest inspect`:

| Field           | Value |
| --------------- | ----: |
| Total events    |  2200 |
| Agents          |   100 |
| Messages        |  2000 |
| Correlation IDs |  1000 |
| receive         |  1000 |
| send            |  1000 |
| dropped         |     0 |

`nest report` metrics:

| Metric              |   Value |
| ------------------- | ------: |
| deal_rate           |  0.5320 |
| delivery_rate       |  1.0000 |
| dropped_count       |       0 |
| success_rate        |  1.0000 |
| rejection_rate      |  0.4680 |
| mean_rounds_to_deal |  1.0226 |
| message_count       |    2000 |
| unique_pairs        |     467 |

Validator (`marketplace`):

```
PASS marketplace_no_double_sell - checked 266 sales
PASS marketplace_all_responded - all 500 requests answered
PASS marketplace_price_agreement -
```

## Modified results (`message_drop: 0.05`)

`nest inspect`:

| Field           | Value |
| --------------- | ----: |
| Total events    |  1386 |
| Agents          |   100 |
| Messages        |  1151 |
| Correlation IDs |   593 |
| receive         |   558 |
| send            |   593 |
| dropped         |    35 |

`nest report` metrics:

| Metric              |   Value |
| ------------------- | ------: |
| deal_rate           |  0.5724 |
| delivery_rate       |  0.9410 |
| dropped_count       |      35 |
| success_rate        |  0.9410 |
| rejection_rate      |  0.3783 |
| mean_rounds_to_deal |  1.0115 |
| message_count       |    1151 |
| unique_pairs        |     286 |

Validator (`marketplace`):

```
PASS marketplace_no_double_sell - checked 174 sales
FAIL marketplace_all_responded - 15 unanswered buy requests
PASS marketplace_price_agreement -
```

## Interpretation

The hypothesis holds on the invariant that matters most: with a 5% drop rate the
`marketplace_all_responded` validator **fails with 15 unanswered buy requests**,
and `delivery_rate`/`success_rate` fall from `1.00` to `0.941`. Absolute
completed sales drop from **266 → 174**, and total negotiation activity collapses
(correlation IDs `1000 → 593`, messages `2000 → 1151`). Dropping messages breaks
whole negotiation/payment chains, not just individual messages — a single dropped
message can abort an entire correlated exchange, which is why total activity falls
far more than the raw 5% drop.

Importantly, `marketplace_no_double_sell` and `marketplace_price_agreement` still
PASS: reliability degrades gracefully (fewer deals, some unanswered requests)
without corrupting core marketplace correctness (no double-sells, sold prices
still match offers).

## One unexpected observation

Even though completed deals fell in absolute terms, the **`deal_rate` metric went
up** (`0.5320 → 0.5724`) and `rejection_rate` went **down** (`0.4680 → 0.3783`).
The ratio-based metrics improved because dropped messages disproportionately
remove *rejections* and abandoned negotiations from the denominator: many chains
that would have ended in a rejection simply never complete, so the surviving
(fully delivered) negotiations skew toward successful deals. This is a good
reminder that a rate metric can move in the "wrong" direction while the underlying
system is clearly worse — the absolute counts and the validator failure tell the
real story.

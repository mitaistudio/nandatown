# Marketplace message-drop experiment

## Choice

I started from the built-in `marketplace` scenario because it is the first
scenario in the quickstart and has a clear buyer/seller outcome to compare. I
changed exactly one supported setting:

```yaml
failures:
  message_drop: 0.05
```

The baseline keeps `failures.message_drop: 0.0`. Both runs use seed `42`, 100
state-machine agents, 50 buyers, 50 sellers, `catalog_size: 200`, `rounds: 10`,
and `duration: "ticks: 10000"`.

## Hypothesis

A 5% message drop rate should reduce message delivery and probably reduce the
marketplace deal rate, because some buy requests or seller responses will never
arrive. I expected the effect on final deals to be noticeable but not
catastrophic because the drop rate is small and the scenario has multiple
buyers, sellers, and rounds.

## How to reproduce

```bash
uv sync
uv run nest doctor
uv run nest run marketplace -o ./traces/marketplace-baseline.jsonl
uv run nest run docs/hackathon/submissions/marketplace-message-drop/marketplace_message_drop.yaml
```

Then compute comparison metrics:

```bash
uv run python -c "
from nest_core.metrics import compute_metrics
metrics = ['delivery_rate', 'deal_rate', 'rejection_rate', 'message_count', 'dropped_count']
for label, path in [
    ('baseline', 'traces/marketplace-baseline.jsonl'),
    ('message_drop_0.05', 'traces/marketplace_message_drop.jsonl'),
]:
    print(label, compute_metrics(path, metrics))
"
```

Validate the traces:

```bash
uv run python -c "
from pathlib import Path
from nest_core.validators import validate_trace
for label, path in [
    ('baseline', 'traces/marketplace-baseline.jsonl'),
    ('message_drop_0.05', 'traces/marketplace_message_drop.jsonl'),
]:
    print(label)
    for r in validate_trace(Path(path), 'marketplace'):
        print(('PASS' if r.passed else 'FAIL'), r.name, '-', r.detail)
"
```

## Evidence

I ran both scenarios locally with `uv run` after `nest doctor` reported
`7/7 checks passed`.

| Run | delivery_rate | deal_rate | rejection_rate | sends | receives | dropped | sold sends | reject sends |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Baseline, `message_drop: 0.0` | 1.0000 | 0.5320 | 0.4680 | 1000 | 1000 | 0 | 266 | 234 |
| Modified, `message_drop: 0.05` | 0.9410 | 0.5724 | 0.3783 | 593 | 558 | 35 | 174 | 115 |

Validator output:

```text
baseline
PASS marketplace_no_double_sell - checked 266 sales
PASS marketplace_all_responded - all 500 requests answered
PASS marketplace_price_agreement -

message_drop_0.05
PASS marketplace_no_double_sell - checked 174 sales
FAIL marketplace_all_responded - 15 unanswered buy requests
PASS marketplace_price_agreement -
```

## Investigation

The delivery-rate part matched the hypothesis: changing `message_drop` to 5%
created 35 dropped messages and lowered delivery from 100% to about 94.1%.

The deal-rate result was surprising at first because it increased from 53.2% to
57.2%. Looking at counts made the reason clearer: the modified run had fewer
successful sales in absolute terms, 174 instead of 266. The rate increased
because it is computed as `sold` sends divided by `buy` sends, and the number of
buy sends fell from 500 to 304. Dropped early messages shortened some buyer
interaction paths, so the denominator shrank more than the successful-sale
count.

The failed `marketplace_all_responded` validator is also expected under message
loss. The baseline had all 500 requests answered, while the modified run left 15
buy requests unanswered because some outbound messages were dropped.

## AI and other help

I used ChatGPT/Codex to read the assignment and docs, run the scenario commands,
compare metrics, inspect traces, and draft this concise README. The experiment
choice, commands, and conclusions are recorded here so reviewers can verify the
work from the repository.

# Marketplace under message drop

**Author:** Elias Herrera (EHC1995)

**Scenario:** `marketplace`

**Setting changed:** `failures.message_drop`, `0.0` → `0.05`.

## Hypothesis

A 5% transit drop would lower `delivery_rate` below 1.0, cut completed deals, and make the `marketplace_all_responded` validator fail because some buy requests never get an answer. I expected `deal_rate` and message volume to fall together.

## Evidence

| | baseline | message_drop 0.05 |
|---|---|---|
| events | 2200 | 1386 |
| messages | 2000 | 1151 |
| `dropped` events | 0 | 35 |
| `delivery_rate` | 1.0000 | 0.9410 |
| `deal_rate` | 0.5320 | 0.5724 |
| `success_rate` | 1.0000 | 0.9410 |
| `unique_pairs` | 467 | 286 |
| `marketplace_no_double_sell` | PASS (266 sales) | PASS (174 sales) |
| `marketplace_all_responded` | PASS (500/500) | FAIL (15 unanswered) |
| `marketplace_price_agreement` | PASS | PASS |

Baseline: every send had a matching receive; validators all passed.

With drops: 35 messages marked `dropped` in the trace, delivery fell to ~94%, and 15 buy requests went unanswered — exactly the protocol invariant the validator is meant to catch.

## Investigation

I expected `deal_rate` to fall with delivery. It rose slightly (0.532 → 0.572) while absolute deals and unique pairs fell. Fewer conversations completed, but among the ones that finished a larger share closed as deals — selection bias from truncated negotiations, not “better” trading.

I also checked whether validators would stay green if I only looked at aggregate health metrics. They do not: `success_rate` and `delivery_rate` both sit near 0.94, but `marketplace_all_responded` fails. Aggregate delivery hides unanswered requests; the property check does not.

## Reproduce

```bash
pip install "nest-core[plugins]"
nest run assessment/scenarios/marketplace.yaml
nest run assessment/scenarios/marketplace_drop.yaml
nest inspect assessment/assessment_traces/marketplace.jsonl
nest inspect assessment/assessment_traces/marketplace_drop.jsonl
```

## Use of AI and other help

Cursor (Composer) for installing nest-core, running scenarios, packaging this assessment folder, and drafting answers. I reviewed the metrics, validator output, and traces myself against the quickstart docs.

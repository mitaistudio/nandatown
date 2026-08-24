# Experiment: message drop in the supply chain scenario

One-setting experiment on `scenarios/supply_chain.yaml`: flip `failures.message_drop`
from `0.0` to `0.05` and observe how a 5% per-message drop rate propagates through the
4-stage pipeline (supplier → manufacturer → distributor → retailer).

## The change

```diff
 failures:
-  message_drop: 0.0
+  message_drop: 0.05
```

Plus `dropped_count` and `delivery_rate` added to the scenario's `metrics:` list so the
report surfaces the numbers this experiment is about.

## Hypothesis

Each item must survive 4 consecutive sends (material → product → shipment → delivered),
so per-item end-to-end completion should be roughly `0.95^4 ≈ 81%` — expect ~2–3 of the
15 items to go missing, the `supply_chain_no_lost` validator to flip PASS → FAIL, and
`dropped` events to appear in the trace.

## Results (seed 42, `ticks: 10000`)

| Evidence | Before (`before.jsonl`) | After (`after.jsonl`) |
| --- | --- | --- |
| `supply_chain_pipeline` validator | PASS — all hops present | PASS — all hops present |
| `supply_chain_no_lost` validator | PASS — 15/15 materials delivered | **FAIL — 5 of 15 materials not delivered (round 1: 1 of 3; round 3: 1 of 3; round 4: 1 of 3; round 5: 2 of 3)** |
| `message_count` | 120 | 99 |
| `dropped_count` | 0 | 5 |
| `delivery_rate` | 1.0 | 0.904 |
| Items completing all 4 hops | 15/15 | 10/15 |

The 5 `dropped` events in `after.jsonl` show losses at every stage of the chain:
1 material (supplier → manufacturer), 1 product (manufacturer → distributor), and
3 shipments (distributor → retailer). Every drop upstream also silently starves each
downstream stage — `nest inspect` shows sends per stage decaying 15 → 14 → 13 → 10.

Seed 42 (10/15 = 67% completion) is an unlucky draw: seeds 7, 99, and 123 delivered
14/15, 13/15, and 13/15. Across all four seeds the mean completion is 50/60 ≈ 83%,
matching the `0.95^4 ≈ 81%` prediction.

## Reproduce

```bash
uv sync
uv run nest run scenarios/supply_chain.yaml -o traces/after.jsonl   # seed 42 from YAML
uv run nest inspect traces/after.jsonl
uv run python -c "
from pathlib import Path
from nest_core.validators import validate_trace
for r in validate_trace(Path('traces/after.jsonl'), 'supply_chain'):
    print(('PASS' if r.passed else 'FAIL'), r.name, '-', r.detail)"
```

Runs are deterministic: re-running the same command produces a byte-identical trace.
For the baseline, set `message_drop: 0.0` back (or check out the previous revision of
the YAML) and write to `traces/before.jsonl`. Committed copies of both traces live in
this directory.

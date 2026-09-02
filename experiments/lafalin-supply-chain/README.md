# Supply Chain Message-Drop Experiment

## Question

How does a 10% per-message drop rate affect a four-stage supply chain?

## Change and hypothesis

I changed exactly one supported setting: `failures.message_drop` from `0.0` to `0.10`. I kept seed 42, five rounds, three items per round, all four agents, and all layers unchanged. Because each material must survive several sequential handoffs, I expected the reduction in completed deliveries to be greater than 10%.

## Method

I ran the built-in `supply_chain` scenario as the baseline, copied it, changed the drop rate, and reran it.

```bash
nest run supply_chain -o traces/baseline.jsonl
nest inspect traces/baseline.jsonl
nest run experiments/lafalin-supply-chain/scenario.yaml -o traces/message_drop.jsonl
nest inspect traces/message_drop.jsonl
```

I validated both traces with `nest_core.validators.validate_trace(..., "supply_chain")`.

## Results

| Evidence | Baseline | 10% drop |
|---|---:|---:|
| Total events | 128 | 98 |
| Send events | 60 | 45 |
| Receive events | 60 | 36 |
| Dropped events | 0 | 9 |
| Delivered materials | 15/15 | 8/15 |
| `supply_chain_pipeline` | PASS | PASS |
| `supply_chain_no_lost` | PASS | FAIL |

The changed run lost 7 of 15 materials. Losses occurred in every round, and round 4 lost all 3 materials.

## Surprise and investigation

The 10% per-message failure rate caused 46.7% of materials to miss final delivery, showing how failure compounds across sequential handoffs. I also expected both validators might fail, but `supply_chain_pipeline` passed. Inspecting the trace and validator behavior showed that completed deliveries still had valid material, product, and shipment hops; the failure was completeness/liveness, captured by `supply_chain_no_lost`.

## Tools and help

I used Codex to read the official Quickstart and scenario guide, operate a hosted Google Colab notebook, run and compare the traces, inspect the validators, and help document the experiment. I verified the reported numbers from the actual Colab outputs.

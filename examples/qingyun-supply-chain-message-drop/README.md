# Supply Chain Message-Drop Experiment

## Choice

I changed only `failures.message_drop`, from `0.0` to `0.05`, in the built-in `supply_chain` scenario. All other settings, including `seed: 42`, remain unchanged.

## Baseline

The baseline used four agents and generated 128 events: 60 sends, 60 receives, four starts, and four stops. All 15 materials were delivered, the delivery rate was 100%, and both supply-chain validators passed.

## Hypothesis

I chose message dropping because every material depends on four consecutive handoffs. A small per-message failure rate may therefore compound across the pipeline. I expect the modified scenario to drop a small number of messages, deliver fewer than 15/15 materials, and possibly fail the `supply_chain_no_lost` validator. The theoretical probability that all four messages for one material succeed is `0.95^4`, or about 81.5%, although the exact seeded result may differ.

## Results

| Evidence | Baseline | 5% message drop |
| --- | ---: | ---: |
| Total events | 128 | 112 |
| Send events | 60 | 52 |
| Receive events | 60 | 47 |
| Dropped messages | 0 | 5 |
| Message delivery rate | 100% | 90.38% |
| Materials delivered | 15/15 (100%) | 10/15 (66.7%) |
| `supply_chain_pipeline` | PASS | PASS |
| `supply_chain_no_lost` | PASS | FAIL |

The modified run still exercised every supply-chain hop, but five materials did not complete the full pipeline. The loss occurred in rounds 1, 3, 4, and 5.

## Investigation

The 5% setting is a probability for each attempted send, not a guarantee that exactly 5% of a small sample will be dropped. In this run, 5 of 52 attempted sends were dropped (9.6%). I inspected the dropped trace events and found one loss from supplier to manufacturer, one from manufacturer to distributor, and three from distributor to retailer. Each affected a different material, and the protocol did not retry the failed handoff.

This explains why the message-level delivery rate remained 90.38% while end-to-end material delivery fell to 66.7%. I repeated the modified run with the same seed and compared the two SHA-256 hashes; they were identical, confirming that the result is reproducible.

## Reproduce

```bash
nest run supply_chain -o ./traces/supply-chain-baseline.jsonl
nest run ./examples/qingyun-supply-chain-message-drop/scenario.yaml -o ./traces/supply-chain-message-drop-005.jsonl
nest inspect ./traces/supply-chain-message-drop-005.jsonl
```

## Tools and help

I used the NANDA Town Quickstart and scenario guide, the NEST CLI, validators, grep, and shasum. I used OpenAI Codex for step-by-step explanations of unfamiliar commands and to improve the grammar and clarity of my write-up. I made the final experimental choices and personally ran both scenarios, inspected the resulting reports and trace records, and verified reproducibility myself.

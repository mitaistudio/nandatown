# Supply Chain Message-Drop Experiment

## Choice

I changed only `failures.message_drop`, from `0.0` to `0.05`, in the built-in `supply_chain` scenario. All other settings, including `seed: 42`, remain unchanged.

## Baseline

The baseline used four agents and generated 128 events: 60 sends, 60 receives, four starts, and four stops. All 15 materials were delivered, the delivery rate was 100%, and both supply-chain validators passed.

## Hypothesis (written before the modified run)

I chose message dropping because every material depends on four consecutive handoffs. A small per-message failure rate may therefore compound across the pipeline. I expect the modified scenario to drop a small number of messages, deliver fewer than 15/15 materials, and possibly fail the `supply_chain_no_lost` validator. The theoretical probability that all four messages for one material succeed is `0.95^4`, or about 81.5%, although the exact seeded result may differ.

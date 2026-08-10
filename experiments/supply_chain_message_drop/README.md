# Supply Chain Under Message Loss

## Question

How does message loss affect an end-to-end multi-agent supply chain?

## Scenario

I used NANDA Town's built-in `supply_chain` scenario, which models interactions among four agents: a supplier, manufacturer, distributor, and retailer. The scenario runs for five rounds with three simulated materials per round, for 15 materials total.

## Experiment

I changed exactly one supported setting:

`failures.message_drop: 0.0` → `failures.message_drop: 0.20`

All other settings, including the seed, were kept unchanged.

## Hypothesis

I chose `message_drop` because the supply-chain scenario depends on sequential communication across multiple agents. I expected delivery and success to fall, potentially by more than 20%, because dropping an upstream message could prevent later stages of the supply chain from completing.

## Results

In the baseline, all 15 simulated materials completed the supply chain. The trace contained 120 messages with no drops, and the validator reported `15/15 materials delivered`.

With `message_drop` set to 0.20, only 3 of 15 materials completed the full pipeline. The validator reported that 12 of 15 materials were not delivered. The trace recorded 12 dropped messages, and total message traffic fell from 120 to 46.

Downstream activity also decreased:

| Agent        | Baseline sends | Experiment sends |
| ------------ | -------------: | ---------------: |
| Supplier     |             15 |               15 |
| Manufacturer |             15 |                6 |
| Distributor  |             15 |                5 |
| Retailer     |             15 |                3 |

The `supply_chain_pipeline` validator still passed because all hops appeared at least once, while `supply_chain_no_lost` changed from PASS to FAIL.

## Investigation

One result initially confused me: the report showed a `delivery_rate` of 0.5862, even though only 3 of 15 materials completed the supply chain.

I compared the trace event counts and found 17 receive events and 29 send events. `17 / 29 = 0.5862`, indicating that this metric describes message-level delivery rather than end-to-end material delivery.

I also compared sends by agent. The supplier still initiated all 15 materials, but sends declined sharply at each downstream stage. This suggests that an upstream communication failure can prevent subsequent interactions from occurring, amplifying the impact of message loss across a multi-hop workflow.

## Tools and Help

I used the NANDA Town quickstart and scenario-writing documentation, the NEST CLI (`run`, `inspect`, and `report`), and the built-in validators. I also used ChatGPT (GPT-5.6 Sol) to help interpret the assignment, select the experiment, formulate my pre-run hypothesis, troubleshoot commands, and analyze the trace and metrics. I ran the commands and reviewed the resulting outputs myself.

## Reproduction

Baseline:

```bash
nest run supply_chain -o ./traces/supply_chain_baseline.jsonl
nest inspect ./traces/supply_chain_baseline.jsonl
nest report ./traces/supply_chain_baseline.jsonl -o supply_chain_baseline.html
```

Experiment:

```bash
nest run ./scenarios/supply_chain_message_drop.yaml -o ./traces/supply_chain_message_drop.jsonl
nest inspect ./traces/supply_chain_message_drop.jsonl
nest report ./traces/supply_chain_message_drop.jsonl -o supply_chain_message_drop.html
```

The experiment changes only `failures.message_drop` from `0.0` to `0.20`.


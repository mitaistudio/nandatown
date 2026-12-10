# Marketplace Message-Drop Experiment

## Scenario choice

I chose the built-in `marketplace` scenario to explore how communication failures affect interactions between buyers and sellers. The scenario simulates 50 buyers and 50 sellers negotiating over products.

I first ran the original scenario using seed `42` to establish a baseline.

## Experiment

I changed exactly one supported setting:

```yaml
failures:
  message_drop: 0.2
```

The baseline value was `0.0`.

I chose message loss because a marketplace depends on reliable communication between buyers and sellers. I wanted to understand whether unreliable communication would primarily reduce successful deals or reduce participation in the marketplace.

## Hypothesis

I expected a 20% message-drop rate to:

* Reduce delivery from 100% to approximately 80%.
* Produce roughly 400 dropped messages based on the baseline’s 2,000 message events.
* Reduce the deal rate because some negotiations would not be completed.

Both runs used seed `42`, 100 agents, and the same task configuration.

## Results

| Metric                    | Baseline | 20% message drop |
| ------------------------- | -------: | ---------------: |
| Delivery rate             |  100.00% |           80.92% |
| Dropped messages          |        0 |               50 |
| Message events            |    2,000 |              474 |
| Unique buyer-seller pairs |      467 |              141 |
| Deal rate                 |   53.20% |           53.42% |
| Rejection rate            |   46.80% |           26.03% |
| Mean rounds to deal       |   1.0226 |           1.0256 |

The delivery-rate prediction was accurate, while the remaining results differed from my initial expectations. Only 50 messages were explicitly dropped, total message activity fell by 76.3%, and the deal rate remained almost unchanged.

## Investigation

The experiment contained 262 send attempts, of which 50 were dropped:

```text
50 / 262 = 19.08%
```

This closely matches the configured 20% drop probability.

The trace showed that a dropped initial buyer request had a `send` event followed by a `dropped` event, with no corresponding `receive` event. A successfully delivered request had both `send` and `receive` events.

This explains the lower-than-expected dropped count. Dropping an early request prevents the seller from responding, so later messages in that negotiation are never created. Message loss therefore reduced the number of marketplace interactions more than it reduced the probability of a deal among interactions that continued.

## Reproduction

Run the baseline:

```bash
nest run marketplace \
  --output traces/marketplace-baseline.jsonl
```

Run the experiment:

```bash
nest run examples/marketplace-message-drop/marketplace-message-drop-20.yaml \
  --output traces/marketplace-message-drop-20.jsonl
```

Generate the reports:

```bash
nest report traces/marketplace-baseline.jsonl \
  --output marketplace-baseline-report.html

nest report traces/marketplace-message-drop-20.jsonl \
  --output marketplace-message-drop-20-report.html
```

## Use of AI and other help

I used Claude to understand the NANDA Town workflow, design the experiment, interpret the traces and metrics, and verify the changes.

The choice of setting, hypothesis, execution of the experiment, review of the evidence, and final conclusions were personally verified.


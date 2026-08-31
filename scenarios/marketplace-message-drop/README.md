# Marketplace Message Drop Experiment

## Choice

I chose the built-in marketplace scenario because I wanted to see how communication failures affect negotiation between buyers and sellers.

## Baseline

- `message_drop`: 0.0
- `deal_rate`: 0.5320
- `delivery_rate`: 1.0000
- `message_count`: 2000
- Buy requests sent: 500
- Sold: 266
- Rejected: 234

## Change

I changed exactly one supported setting:

```yaml
failures:
  message_drop: 0.05
```

## Hypothesis

I chose to change `message_drop` from 0% to 5% because marketplace transactions depend on successful communication between buyers and sellers. I expected the delivery rate to decrease and the number of dropped messages to increase. I also expected the deal rate to decrease, since some buyers or sellers might fail to receive messages needed to complete a transaction.

## Results

After changing `message_drop` to 0.05, the main results were:

- `delivery_rate`: 0.9410
- `dropped_count`: 35
- `deal_rate`: 0.5724
- `rejection_rate`: 0.3783
- `message_count`: 1151
- Buy requests sent: 304
- Sold: 174
- Rejected: 115

The delivery rate decreased as expected, but the deal rate unexpectedly increased from 53.2% to 57.24%.

## Investigation

Because the increase in deal rate was surprising, I inspected the trace more closely and separated the messages into `buy`, `sold`, and `reject` types.

In the baseline run, buyers sent 500 purchase requests. These resulted in 266 `sold` responses and 234 `reject` responses.

With a 5% message drop rate, buyers sent only 304 purchase requests. Of those, 15 `buy` messages were dropped before reaching sellers. Sellers received 289 requests and responded to all of them with either 174 `sold` or 115 `reject` messages. Another 20 seller responses were dropped on the way back to buyers.

The biggest change was therefore not just the 35 dropped messages, but the decrease in total purchase attempts from 500 to 304. My interpretation is that a dropped message can interrupt an agent's workflow and prevent later rounds of interaction, so a small communication failure can have a larger downstream effect on the system.

## What I Learned

My original hypothesis that message loss would reduce the deal rate was not supported by the result. However, I also learned that the higher deal rate did not necessarily mean the marketplace was performing better.

The experiment produced fewer purchase attempts and much less overall communication. Looking only at the deal rate would have hidden this change. Inspecting the trace helped me understand that system-level metrics can be misleading if I do not also look at the underlying interactions.

This experiment also showed me that failures in multi-agent systems can propagate beyond the individual message that fails. A small failure rate at the communication layer can change the later behavior of agents and the overall activity of the system.

## AI / Other Help

I used ChatGPT to help me understand the NANDA Town workflow, interpret the documentation and trace output, formulate the experiment, and investigate the unexpected increase in deal rate. I followed the NANDA Town Quickstart and scenario documentation, used the `nest` CLI to run and inspect the scenarios, and used basic shell commands and a short Python script to analyze message types in the JSONL traces. I ran the scenarios, changed the configuration, and executed the analysis commands myself.

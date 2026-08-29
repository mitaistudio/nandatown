
# Supply Chain Message-Drop Experiment

MIT AI Studio Fall 2026 NANDA Town onboarding assessment.

## Choice

I used the built-in `supply_chain` scenario, which passes materials through four agents:

`Supplier → Manufacturer → Distributor → Retailer`

I changed exactly one setting:

```yaml
failures:
  message_drop: 0.0 → 0.10
```

All other settings were unchanged.

## Hypothesis

Because each material depends on several sequential messages, I expected a 10% per-message drop probability to produce a larger-than-10% decline in end-to-end delivery. An early failure could prevent downstream agents from acting at all.

## Evidence

The baseline had 60 sends, 60 receives, no dropped messages, and both validators passed.

With 10% message drop, there were 45 sends, 36 receives, and 9 dropped messages. Message-level delivery was 80%, but only 8 of 15 materials reached the retailer (53.3%).

Validator results:

* PASS `supply_chain_pipeline`
* FAIL `supply_chain_no_lost` — 7 of 15 materials were not delivered

## Investigation

I inspected the dropped events in the JSONL trace and traced how messages propagated across stages. The flow shrank from 15 supplier sends to 12 messages reaching the manufacturer, 10 reaching the distributor, and 8 reaching the retailer.

I then inspected the scenario logic and found that there is no retry, timeout, or recovery mechanism. Each downstream send happens only after the previous message is received, so an early drop permanently stops that material’s path. This explained why end-to-end completion degraded much more than the message-level delivery metric alone suggested.

## AI / Help Disclosure

I used ChatGPT to help understand the NANDA Town scenario structure, interpret trace and validator outputs, and organize the writeup. I personally ran the baseline and treatment scenarios locally, inspected the traces, generated the reports, and ran the validators.
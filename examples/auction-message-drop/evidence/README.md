# Evidence Files

This folder contains the raw traces and inspection output from both auction runs.

## Files

- **default-run-trace.jsonl**: Full event log from the baseline auction (0% message drop). 570 messages across 5 rounds.
- **default-run-inspect.txt**: Inspector analysis of the default run showing metrics: success_rate=1.0, delivery_rate=1.0, message_count=570.

- **message-drop-trace.jsonl**: Full event log from the modified auction (20% message drop). 44 messages before the protocol broke down.
- **message-drop-inspect.txt**: Inspector analysis showing the collapsed metrics: success_rate=0.5714, delivery_rate=0.5714, dropped_count=12.

## How to inspect

From the repo root:

```bash
# View metrics from the default run
cat examples/auction-message-drop/evidence/default-run-inspect.txt

# View metrics from the message-drop run
cat examples/auction-message-drop/evidence/message-drop-inspect.txt

# Inspect the raw traces with the nest tool
nest inspect examples/auction-message-drop/evidence/default-run-trace.jsonl
nest inspect examples/auction-message-drop/evidence/message-drop-trace.jsonl

# Or use jq to explore the JSON event logs
jq '.type | unique' examples/auction-message-drop/evidence/default-run-trace.jsonl
jq '[.] | group_by(.agent_id) | map(length)' examples/auction-message-drop/evidence/message-drop-trace.jsonl
```

## Key findings

The baseline run completed all 5 rounds with 100% success. The message-drop run stalled after a partial first round, with only 57% success rate and 92% fewer messages. This demonstrates that the auction protocol has a hard synchronization requirement: the auctioneer must wait for all bidders to submit, and dropped messages prevent that coordination from completing.

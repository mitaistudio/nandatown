# Auction reliability under 5% message loss

## Part A: baseline scenario

I chose the built-in `auction` scenario. It has one auctioneer and 19 bidders
competing across five rounds. In each round, the auctioneer sends an announcement to
every bidder, waits for all 19 bids, selects the highest bid, and notifies everyone.

The original scenario completed normally with no message loss:

- 5 auctions completed
- 95 bids sent
- 5 winner notifications
- 90 loser notifications
- all three auction validators passed

## Part B: experiment

I changed exactly one supported setting:

```yaml
failures:
  message_drop: 0.0  # baseline
```

to:

```yaml
failures:
  message_drop: 0.05  # experiment
```

Everything else stayed the same, including seed 42, five rounds, 20 agents, layers,
duration, and metrics.

### Why I chose this setting

Messages between real agents can fail because of network interruptions, API timeouts,
or unavailable services. An agentic commerce system should handle occasional message
loss without leaving every participant waiting indefinitely.

### Hypothesis before running

I expected 5% message loss to reduce the number of completed auctions or notifications.
I did not expect such a small failure rate to stop the entire scenario in its first
round.

## Evidence

| Measure | Baseline (0% drop) | Experiment (5% drop) |
|---|---:|---:|
| Total trace events | 610 | 112 |
| Auction announcements sent | 95 | 19 |
| Bids sent | 95 | 17 |
| Dropped messages | 0 | 3 |
| Winner notifications | 5 | 0 |
| Loser notifications | 90 | 0 |

The baseline completed all five auctions. The experiment completed zero.

Validator results:

| Validator | Baseline | Experiment |
|---|---|---|
| `auction_winner_highest` | PASS (5 auctions checked) | PASS (0 auctions checked) |
| `auction_single_winner` | PASS (5 items checked) | PASS (0 items checked) |
| `auction_all_notified` | PASS | FAIL |

## Investigation

I inspected the three dropped events in the trace:

1. The announcement for item 1 never reached `bidder-13`.
2. The announcement for item 1 never reached `bidder-17`.
3. `bidder-16` sent a bid of 112, but it never reached the auctioneer.

The first two bidders never knew the auction had started, so they sent no bid. Seventeen
bidders sent bids, but one of those bids was also dropped. The auctioneer therefore
received only 16 of the 19 bids it expected.

The source code closes a round only when the number of received bids reaches the total
number of bidders. It has no deadline, retry, acknowledgement, or rule for proceeding
with the bids that arrived. As a result, the auction waited forever in round one and
never started rounds two through five.

A second surprising result was that two validators still reported PASS. Their details
said that they checked zero auctions. These were vacuous passes: they found no incorrect
winner because the system produced no winner at all. The notification validator caught
the failure because bidders were never told any result.

## What I learned

A 5% message-drop rate did not cause a 5% reduction in performance. It caused a 100%
loss of completed auctions. This is an example of failure amplification: one protocol
step depended on receiving every response, so a few missing messages blocked the whole
workflow.

A more resilient auction would need at least one of the following:

- a deadline after which it proceeds with the bids received;
- acknowledgements and retries for missing announcements or bids;
- an explicit cancellation result so participants are not left waiting;
- a minimum-participation threshold instead of requiring every bidder.

For agentic commerce, successful message delivery cannot be assumed. Recovery behavior
has to be part of the protocol.

## Reproduce

From the repository root:

```bash
pip install "nest-core[plugins]"
nest doctor

nest run auction -o traces/auction_baseline.jsonl
nest run experiments/auction_message_loss/auction_message_drop_05.yaml \
  -o traces/auction_message_drop_05.jsonl

nest inspect traces/auction_baseline.jsonl
nest inspect traces/auction_message_drop_05.jsonl
```

Validate the experiment:

```bash
python -c "
from pathlib import Path
from nest_core.validators import validate_trace
for result in validate_trace(Path('traces/auction_message_drop_05.jsonl'), 'auction'):
    print(('PASS' if result.passed else 'FAIL'), result.name, '-', result.detail)
"
```

Tier 1 is deterministic, so seed 42 reproduces the same trace.

## AI and other help

I used ChatGPT Codex to help inspect the NANDA Town documentation and auction source,
review possible experiments, create a reproducible GitHub Actions run, analyze the
generated traces, and draft this README. I changed direction after the first experiment
did not produce a meaningful finding. All numbers and technical claims above were
checked against the successful workflow artifact and actual JSONL traces. GitHub Actions
was used as the execution environment.

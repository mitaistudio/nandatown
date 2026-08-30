# Auction Reliability Under Message Loss

## Experiment

I used the built-in `auction` scenario, which includes one auctioneer, 19 bidders, and five auction rounds. I changed exactly one supported setting:

```yaml
failures:
  message_drop: 0.0
```

to:

```yaml
failures:
  message_drop: 0.05
```

The seed remained `42`, and all other settings were unchanged.

## Hypothesis

I expected a 5% message-drop rate to reduce the delivery and auction success rates because some bids or auction results might not reach their recipients. I expected the auction to continue operating, but with fewer successfully delivered messages.

## Results

| Metric                | Baseline | 5% message drop |
| --------------------- | -------: | --------------: |
| Agents                |       20 |              20 |
| Total events          |      610 |             112 |
| Messages              |      570 |              69 |
| Delivery rate         |     100% |          91.67% |
| Dropped messages      |        0 |               3 |
| Reported success rate |     100% |          91.67% |

The baseline completed all five auctions. The validators confirmed that the highest bidder won, every item had one winner, and all bidders were notified.

The modified scenario produced no completed auctions. Although two validators displayed `PASS`, they checked zero completed auctions and zero items. The `auction_all_notified` validator failed because many bidders were not notified about the first item.

## Investigation

The most surprising result was that dropping only three messages reduced the total message count from 570 to 69. The effect was therefore much larger than a proportional 5% reduction.

The trace suggests that the auction protocol behaves like a barrier: the auctioneer waits for responses from all 19 bidders before advancing. When required messages are missing, there is no timeout or retry mechanism, so the first round stalls and later rounds never begin.

This also showed that the report’s generic `success_rate` can be misleading. It reported 91.67%, while the auction-specific validators showed that zero auctions were completed.

## What I Learned

A small amount of message loss can cause a system-wide liveness failure when a multi-agent workflow requires unanimous responses. Delivery metrics alone are not sufficient; scenario-specific validators and raw traces are necessary to understand whether the intended task was actually completed.

## Reproduction

```bash
nest run auction
nest scenarios cp auction ./auction.yaml
# Change failures.message_drop from 0.0 to 0.05
nest run ./auction.yaml
nest report ./traces/auction.jsonl -o report.html
```

## AI Assistance Disclosure

I used ChatGPT and OpenAI Codex to help interpret the unfamiliar documentation, prepare commands for running reports and validators, reason about the trace results, and organize this README. I personally selected the experiment, ran the commands, reviewed the outputs, and verified the reported evidence.

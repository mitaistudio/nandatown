# Auction: cutting off 10 of 19 bidders halts the whole auction on item 1

**Scenario:** `auction`
**Change:** added `failures.network_partition`
---

## What I changed and why

The auction has one auctioneer selling 5 items to 19 bidders, and the baseline confirms it is a pure hub and spoke: `unique_pairs: 19`, so every message involves the auctioneer and no bidder ever talks to another.

That is why a partition here is not the marketplace case. Cutting a peer-to-peer market leaves two smaller working markets. Cutting a hub cannot split anything, it can only delete bidders. So I put the auctioneer with bidders 0 to 8 and left bidders 9 to 18 with nobody to talk to.

```yaml
failures:
  message_drop: 0.0
  network_partition:
    groups:
      - ["auctioneer-0", "bidder-0", "bidder-1", "bidder-2", "bidder-3",
         "bidder-4", "bidder-5", "bidder-6", "bidder-7", "bidder-8"]
      - ["bidder-9", "bidder-10", "bidder-11", "bidder-12", "bidder-13",
         "bidder-14", "bidder-15", "bidder-16", "bidder-17", "bidder-18"]
```

## Hypothesis (written before running)

I expected a smaller auction. All 5 items still sold, just among 9 bidders.

1. `auction_all_notified` fails, naming bidders 9 to 18 not notified
2. `auction_winner_highest` passes on 5 auctions
3. `auction_single_winner` passes on 5 items
4. `success_rate` stays at 1.0
5. Auctioneer sends fall from 190 to about 90

## What happened

In the baseline, each item runs a full cycle: the auctioneer sends 19 announces, gets 19 bids back, then sends 18 `lost` and 1 `won`. That is 57 sends per item, 285 across all 5, every one delivered.

The partitioned run produced this and nothing more:

```
item-1: {'auction': 19, 'bid': 9}
```

Nine announces got through, ten were dropped. The nine reachable bidders bid. Then silence. No `won`, no `lost`, no announce for item 2.

| | Baseline | Partitioned |
|---|---|---|
| Sends | 285 | 28 |
| Receives | 285 | 18 |
| Items sold | 5 | 0 |

```
PASS auction_winner_highest - checked 0 auctions
PASS auction_single_winner  - checked 0 items
FAIL auction_all_notified   - item item-1: {bidder-0 ... bidder-8} not notified
```

So the auction stopped rather than shrinking, and my predictions were wrong. Two checks passed on an auction where nothing happened, and the one failure names bidders 0 to 8, the nine that worked. The ten that were cut off are not mentioned.

## Investigation

Reading `validate_auction_all_notified` explains the wrong names:

```python
if msg.startswith("bid:"):
    ...
    bidders_per_item[item].add(bidder)
```

The list of bidders owed a result is built from bids that were sent. Bidders 9 to 18 never bid, so they never enter the list and the check never asks about them. The nine that did bid show up as violations because the auction stalled before results went out.

The same function has a second weakness. It only reads `send` events, so a bidder counts as notified when the auctioneer sends the result, not when the bidder gets it. That did not bite here since no results were sent, but had the auction finished with results dropped in transit, all ten cut-off bidders would be marked notified while knowing nothing. 

For the report metrics, `deal_rate` reads `0.0000` in both runs, so it cannot tell a healthy auction from a dead one. `success_rate` dropped to 0.6429, which looks meaningful until you see `delivery_rate` is also 0.6429 and 18/28 is 0.642857. It is the share of messages delivered: it measures the network, not the auction.

Both weaknesses are the same habit. The checks build their answers out of activity they can see: who is owed a result comes from who bid, who got one comes from what was sent. That works while the system is busy and breaks when it goes quiet, because silence reads as fine rather than as missing. A partition makes agents go quiet, so it is exactly the damage this style of checking is built to miss.

## Use of AI

I used Claude to help me understand the task and to organize and edit this README, and Claude Code to navigate the codebase and trace implementation details such as the auction validators while investigating the results. I also used AI assistance to identify relevant CLI commands throughout the experiment.
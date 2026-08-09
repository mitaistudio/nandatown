# Auction experiment: message loss

Part B experiment on the built-in **auction** scenario. One config change only: `failures.message_drop`.

## Scenario

- File: [`auction.yaml`](auction.yaml)
- Single change vs built-in auction: `failures.message_drop: 0.0` → `0.2`
- Everything else unchanged (seed `42`, 5 rounds, 1 auctioneer + 19 bidders)

## How to run

```bash
# Baseline (built-in defaults, message_drop 0.0)
nest run auction -o ./traces/auction.jsonl

# Experiment (this YAML)
nest run experiments/auction.yaml
# writes ./traces/auction_drop20.jsonl

nest inspect ./traces/auction.jsonl
nest inspect ./traces/auction_drop20.jsonl
nest report ./traces/auction.jsonl
nest report ./traces/auction_drop20.jsonl
```

## Choice and hypothesis

I changed only `failures.message_drop` in the auction scenario, from `0.0` to `0.2`. I chose it because auctions depend on reliable communication: auction messages reaching bidders and bid messages reaching the auctioneer, so random loss felt like a realistic problem to model. I hypothesized that as a result of this change, there would be fewer bids per item, a lower clearing price when the top bid was lost, and perhaps even an occasional missed won/lost notice if an outcome message is dropped.

## Evidence (before vs after)

Before the change (`message_drop` of `0.0`), the auction completed cleanly. `traces/auction.jsonl` had 610 events, 285 sends and 285 receives, 0 drops, and 5 won messages (for items 1 to 5). Every item collected 19 bids, and the nest report showed `delivery_rate` 1.0 and `dropped_count` 0. After setting `message_drop: 0.2`, `traces/auction_drop20.jsonl` collapsed to 96 events: 28 sends, 16 receives, and 12 dropped events. Instead of noisier clearings across all five items, bid traffic showed up for only the first item, and there were 0 won/lost messages. Compared to 19 bids per item in the baseline, the second run had only 9 bids sent and 7 received for the first item, and items 2 to 5 never appeared in the traffic. Report metrics fell to `delivery_rate` 0.57 and `dropped_count` 12.

## What surprised me and how I investigated

I expected a degraded auction: fewer bids per item, sometimes a lower clearing price, maybe a missed won/lost message. Instead, what I saw was a full collapse at the first item: 0 outcomes and no traffic for items 2–5. I investigated by comparing the two traces, then reading `AuctioneerAgent` to understand how it actually runs the auction and whether that could help explain the differences in outputs in the two scenarios. I saw that it only advances the auction after bids from all 19 bidders arrive, so with just 7 bids received under `message_drop: 0.2`, it never cleared item-1 or announced later items. To handle loss, I’d recommend a retry (re-send announces / re-request missing bids) and/or a timeout that closes with whatever bids arrived, so one dropped message can’t freeze the whole auction.

## Use of AI

I used Cursor to explore the repo and run and compare auction traces. Once Cursor understood the codebase, I could easily design experiments and explain output differences by seeing how underlying components and agents actually behave. In terms of prompts, I prompted Cursor to explore the repo and explain Nanda Town, then to walk through the auction scenario and list every `failures` / `task.config` lever it supports. Next I asked it to run baseline auction, change only `message_drop` to `0.2`, rerun, and compare trace metrics. Finally I had it identify the agents supporting the auction process and explain how `AuctioneerAgent` and `BidderAgent` work.

## What I would build next

I’d build a smarter auction host that doesn’t freeze when messages get lost. If some bidders don’t answer, it would ask again, and after a waiting period it would sell the item using whatever bids it got. In our test with 20% message loss, the current auction sold nothing because it waited forever for every bidder. The result would be a more resilient auction process in the face of network uncertainty.

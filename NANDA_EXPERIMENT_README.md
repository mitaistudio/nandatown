# NANDA Town Task — Auction Scenario Experiment

## Part A — Explore

I ran the built-in **auction** scenario:
This scenario simulates 1 auctioneer and 19 bidders (20 agents total) competing across 5 rounds, using the `contract_net` coordination protocol and `alternating_offers` negotiation protocol, with a perfect (zero-loss) network by default.

## Part B — Design an experiment

**Setting changed:** `failures.message_drop`, from `0.0` to `0.3`

I picked this setting because it directly tests the resilience of the agent-to-agent communication layer, which felt like the most realistic and interesting failure mode to explore.

**Hypothesis (before running):**
I expected a 30% message drop rate to cause a moderate drop in successful message delivery, roughly proportional to the drop rate itself, since some bids and offers would fail to reach their recipients. I assumed the auction would still complete, just with a somewhat lower success_rate.

**How I ran it:**
- Baseline: nest run auction (message_drop: 0.0)
- Modified: nest run auction.yaml (message_drop: 0.3)
- Both runs used the same seed (42) and agent count (20).

## Results / Evidence

| Metric | Baseline (drop: 0.0) | Modified (drop: 0.3) |
|---|---|---|
| Messages sent | 285 | 27 |
| Messages received | 285 | 13 |
| Messages dropped | 0 | 14 |
| Total trace events | 610 | 94 |

## Investigation — what was surprising

I expected the drop rate to cause a proportional decline in successful messages, something like 30% fewer deliveries. What actually happened was much more dramatic: total message volume collapsed by over 90% (285 to 27 sends), even though the drop rate itself was only 30%.

The reason is structural, not just statistical. This scenario's coordination (contract_net) and negotiation (alternating_offers) protocols are turn-based: each message typically triggers the next agent's response. When an early message in a negotiation chain gets dropped, there's nothing left to trigger the following messages in that thread, so the failure doesn't just remove one exchange, it silently cancels every downstream exchange that would have followed from it.

This suggests that for turn-based, multi-round agent protocols, message reliability matters far more than the raw drop percentage would suggest.

## Use of AI / other help

I used Claude to help set up my local environment (Homebrew, Python 3.12, virtual environment), troubleshoot a YAML formatting issue, and write Python one-liners to parse and compare trace files. All experiment design decisions were my own.

# Auction Under Message Loss

## Question
How does message loss affect an auction that requires every bidder to respond before a round can close?

## Scenario
I used NANDA Town's built-in `auction` scenario, which models 1 auctioneer and 19 bidders competing over 5 rounds. Each round, the auctioneer announces an item, waits for a bid from all 19 bidders, then declares the highest bidder the winner before moving to the next round.

## Experiment
I changed exactly one setting:

`failures.message_drop: 0.0` → `failures.message_drop: 0.05`

## Hypothesis
I chose `message_drop` because I expected the auction's success rate and the number of messages delivered to fall by roughly the same amount as the drop rate (~5%). I also hypothesized that `dropped_count` would land close to `(19 bidders × 5 rounds) × 0.05 ≈ 4.75`, i.e. about 5 drops.

## Results
In the baseline run, `success_rate` (equivalently `delivery_rate`) was `1.0000`, `dropped_count` was `0`, and `message_count` was `570`.

With `message_drop` set to `0.05`, `success_rate` fell to `0.9167`, `dropped_count` was `3`, and `message_count` fell to `69` — far below the ~5% decline I had predicted. `unique_pairs` stayed at `19` in both runs, meaning every bidder still exchanged at least one message with the auctioneer before things stalled; it was the *depth* of the auction, not its reach, that collapsed.

| Metric | Baseline | 5% drop |
|---|---:|---:|
| delivery_rate / success_rate | 1.0000 | 0.9167 |
| dropped_count | 0 | 3 |
| message_count | 570 | 69 |

## Investigation
The message-count collapse (570 → 69) initially surprised me — a 5% drop rate shouldn't cause an 88% drop in total traffic. Reading the auctioneer's logic explained it: the auctioneer only tallies a round and moves to the next one once it has received a bid from **all 19** bidders. A single dropped bid stalls that round permanently, and every later round depends on the previous one closing, so one early drop can cancel the rest of the auction outright.

That also explains why `success_rate` fell by more than 5%: the probability that at least one of 19 independent bids is dropped in a given round, at a 5% per-message drop rate, is `1 − (0.95)^19 ≈ 0.62` — a 62% chance of stalling a round, not a 5% chance. With 3 recorded drops landing early, most of the 5 planned rounds never happened, which is why `message_count` fell so much further than the drop rate alone would suggest.

I also confirmed why the baseline was `570` and not some smaller number: each round sends 3 message types (announcement, bid, result) to all 19 bidders = 57 sends/round × 5 rounds = 285 sends, and `message_count` counts both sends *and* matching receives, so `285 × 2 = 570`.

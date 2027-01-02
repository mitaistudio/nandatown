# Auction experiment: keeping the auction open for the late bidder

**Author:** Jenny Yu (GitHub: jennyjihyeyu)
**Scenario:** `auction` (built-in Lab scenario)
**NANDA Town commit:** cd58d75
**Change:** auctioneer `close_after`, 3.0 → 7.0 (one setting; `diff baseline.yaml changed.yaml` shows one line)

## Why this setting
In the original auction, bidder-late bids 950 at t=6.7, after the auction has closed, so its bid is rejected and bidder-y wins with 900. I wanted to see what happens when the timing rule no longer excludes anyone, and whether the checks still pass when the outcome legitimately changes.

## Hypothesis (written before running the changed version)
bidder-late's bid now arrives before the close, so bidder-late wins with 950 and is the only bidder charged. The award should happen later than 3.5. The `bidding` stage ("late bids rejected") may not pass, because no bid will be late. The other stages should still pass, with 6000 cents conserved.

## How to reproduce
    nandatown run experiments/jennyyu-auction-close-after/baseline.yaml
    nandatown run experiments/jennyyu-auction-close-after/changed.yaml
Both files use seed 42, so the one changed line is the only difference.

## Results
| | Baseline (close_after 3.0) | Changed (close_after 7.0) |
|---|---|---|
| Run | sim-495a23a7067c | sim-7627be945b22 |
| Verdict | PASSED | FAILED at `bidding` |
| Bids counted | x 700, y 900 | x 700, y 900, late 950 |
| bidder-late's bid | rejected at t=6.7, "task closed" (ev-52) | accepted at t=6.7 (ev-33) |
| Award | bidder-y, 900, t=3.5 (ev-31) | bidder-late, 950, t=7.5 (ev-34) |
| Payment | bidder-y → auctioneer, 900 (ev-37) | bidder-late → auctioneer, 950 (ev-40) |
| award, settlement, delivery, ledger | all passed | all passed |
| Money conserved | 6000 cents | 6000 cents |

The hypothesis held on every point.

## Investigation
The verdict was FAILED even though the auction behaved correctly: the highest bid won, one payment matched the award, and money was conserved. I read the auction validator in `src/nandatown/sim/validators.py` (line 1075). The bidding stage passes only if exactly two bids are placed and at least one is rejected. That hardcodes the original script instead of a general rule like "accept bids before the close, reject bids after it." So the failure reflects a test tied to the default config, not a broken auction.

A smaller surprise: event times run behind the config values. The auction was announced at t=0.5 (ev-18), and the award came exactly close_after later (3.5 and 7.5), so the close timer starts at the announcement. Bids arrived 0.7 after bid_delay: 0.5 from the announcement plus about 0.2 more, likely message delivery time.

## Use of AI and other help
I used Claude (Anthropic) as a guide throughout. It explained setup and Git steps, suggested several candidate settings and recommended close_after, helped draft the hypothesis and this README, and pointed me to validators.py. I ran every command myself, personally inspected the baseline and changed-run output, and checked the validator line in my own checkout. No other help.
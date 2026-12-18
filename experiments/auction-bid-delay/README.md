# Auction experiment: what if the highest bidder bids earlier?

**Scenario:** `auction` (Lab, seed 42). NANDA Town commit: `cd58d758b902d5091d131b85603f1787ad692a11` (nandatown 0.2.0).

## Choice and hypothesis
I changed one setting: bidder-late `bid_delay` 6.0 -> 2.0 (`auction-changed.yaml` vs `auction-baseline.yaml`; `diff` shows only this line). Everything else is held fixed (x=700, y=900, late=950, close_after 3.0, seed 42).
Why I chose it: this bidder had the highest bid of 950 but only lost because of its timing, I felt that the bid amount would make it win if we remove the delay 
Hypothesis: with a shorter delay, bidder-late's bid arrives before the auction closes, so it wins because it bids the highest amount (950).
When I wrote it:  before changing the baseline and running the code again

## Evidence
| | Baseline | Changed |
|---|---|---|
| Winner | bidder-y, 900 (ev-31) | bidder-late, 950 (ev-34) |
| Payment | 1 payment, 900 (ev-37) | 1 payment, 950 (ev-40) |
| bidder-late's bid | rejected, "task closed" (ev-52) | counted; no bid_rejected event |
| Duration | 6.7 logical s | 3.8 logical s |
| Verdict | PASSED | FAILED (first broken stage: bidding) |
Raw logs: `baseline/events.jsonl`, `changed/events.jsonl`, reports in each folder. The hypothesis held.

## Surprise and investigation
Surprise: the verdict was FAILED, which I did not predict, even though award, settlement, delivery and money conservation all passed.
Explanation I tested: the failing check is built around the original story. I read `src/nandatown/sim/validators.py` (~line 1074): the "bidding" stage passes only if exactly 2 bids were placed and at least one was rejected. My run had 3 on-time bids and no rejection, so it failed.
Conclusion: FAILED here reflects the scenario's built-in expectation, not a broken auction.
Limitation: one seed (42), scripted agents, one run per setting; I did not test other delay values or seeds.

## Rerun
`nandatown run experiments/auction-bid-delay/auction-changed.yaml --out /tmp/changed`

## Tools and help
Claude (AI assistant) explained the project and settings, suggested commands, and helped draft this README. I ran the commands, read the baseline and changed output, and checked the validator code myself.

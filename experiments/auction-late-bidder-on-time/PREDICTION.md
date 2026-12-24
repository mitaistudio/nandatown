# Prediction (written before running the changed scenario)

Scenario: `auction` (seed 42), NANDA Town commit cd58d75.
Baseline already run: bidder-y won at 900; bidder-late's 950 bid at t=6.7 was rejected ("task closed"); all 6 stages passed.

Change: `bidder-late.bid_delay` 6.0 -> 2.0. Everything else held fixed
(seed 42, close_after 3.0, all valuations and balances, default layers).

Why this setting: the baseline only "proves" late-bid rejection because one bidder is scripted to be late.
Moving that bidder inside the window tests whether the auction behaves correctly when the highest
bidder is on time, and whether the `bidding` check depends on a late bid existing.

Prediction:
1. bidder-late bids ~t=2.7 (bid_delay + ~0.7s latency seen in baseline), before close at 3.0.
2. bidder-late wins and pays 950; bidder-y and bidder-x are not charged. Settlement, delivery and
   ledger_conserved still pass (6000 cents conserved).
3. No bid_rejected event. The `bidding` stage will NOT be a clean "Passed": I expect it to report
   insufficient evidence / not tested (no late bid to reject), so the overall verdict may not be PASSED.

Drafted with help from Claude; I reviewed it before the run.

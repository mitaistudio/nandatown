# Auction experiment: what if the best bid arrives on time?

Scenario: auction, commit cd58d75, seed 42.

## Baseline (unchanged run sim-0c3cfe30fa42)
Three bidders. bidder-x bids 700, bidder-y bids 900, and bidder-late
bids 950 but with bid_delay 6.0, after the auction closes at
close_after 3.0. Result: bidder-y wins and pays 900 (ev-31, ev-37);
the 950 bid is rejected with reason "task closed" (ev-52). Verdict
PASSED, 6 of 6 tested stages, 6000 cents conserved.

## The one change
bidder-late bid_delay: 6.0 -> 2.0, so its bid lands before the close.
Held fixed: seed 42, close_after 3.0, all valuations and balances,
every other agent.

## Hypothesis (written before running)
The late bidder now becomes an on-time bidder and holds the highest
bid, so I predict:
1. bidder-late wins and pays 950; bidder-y and bidder-x pay nothing.
2. The ledger still conserves 6000 cents.
3. Verdict stays PASSED. My uncertainty is the "bidding" stage, which
   is described as "late bids rejected": with no late bid left, I
   predict it still passes on the on-time bids, but it may instead
   report "not tested" because that behavior is never exercised.

## Result
First run (sim-62dd85cbba34) came back INCOMPLETE: "no validator
registered for 'auction_late_on_time'". Investigation: scenario.py
lines 73-74 default the validator to the scenario name, so renaming
the scenario detached it from the auction checks. Fix: added
"validator: auction", the same pattern the built-in
capability_spoofing_weak_auth.yaml uses. This is a label fix, not a
second setting change. Rerun below.

Separately, on Python 3.15 the editable install stopped resolving
("No module named 'nandatown'"); worked around with PYTHONPATH=src.
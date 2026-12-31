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
("No module named 'nandatown'"); worked around with PYTHONPATH=src.## Result (run sim-eaf1cc156eb2)
Winner: bidder-late at 950 cents (ev-34 task_awarded; ev-40
payment_settled, bidder-late -> auctioneer, 950). Its bid landed at
2.7 s, before the 3.0 s close (ev-33). No bid_rejected event.
Stages: announced, award, settlement, delivery, ledger_conserved all
Passed (6000 cents conserved); bidding FAILED, "expected two on-time
bids and the late bid rejected". Verdict FAILED.

Prediction check: (1) and (2) held. (3) was wrong: the bidding stage
neither passed nor went untested; it failed.

Further check: src/nandatown/sim/validators.py line 1075 requires
len(bids) == 2 and at least one rejection. The validator encodes the
shipped scenario's shape, not the general rule. The award stage,
checked separately, confirms the highest on-time bid won, so the
protocol behaved correctly and the evaluator is the limitation.

Limitation: one scenario, one seed, one changed value, deterministic
Lab mode only; no network faults or model-driven agents.

## Tools and help
Claude (claude.ai) gave me the setup commands, drafted the hypothesis
text, and pointed me to scenario.py and validators.py. I ran every
command, made the YAML edits, read the events.jsonl entries, and
checked the line-1075 claim myself.

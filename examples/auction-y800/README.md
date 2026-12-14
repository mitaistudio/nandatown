# Auction scenario: underfunded bidder-y

## The change
In the built-in `auction` scenario, I changed one setting: bidder-y's
`balance_cents`, from 2000 to 800. Everything else, including the seed (42),
is unchanged. I also renamed the scenario to `auction_y800` and updated its
description so it wouldn't clash with the original.

## Why I chose it
I wanted to know whether the system compares a bid to a bidder's balance
before it announces a winner. I first considered lowering bidder-x's balance,
but 1000 still covers x's 700 bid, so it couldn't test anything. At 800,
bidder-y can no longer afford its own 900 bid, so the change actually matters.

## My prediction (before running)
I predicted the system would disqualify bidder-y, so bidder-x would win and
pay 700, and the ledger total would be 4800 cents (2000 + 800 + 2000).
My first guess had been that y would still win, because the scenario
description never mentions balance as a constraint. I revised it after
reasoning that the payments layer tracks balances.

## Evidence
- Original run: bidder-y won at 900 (bids were x: 700, y: 900, rule:
  "highest") and paid 900. The late bidder's bid was rejected. Verdict:
  PASSED, 6000 cents conserved.
- Changed run: the run crashed with `PaymentError: bidder-y lacks 900`.
  It did not produce a report, and no new run folder was saved.

## Investigation
Reading the traceback and code:
- The bidder always bids its `valuation_cents` and never references its
  balance.
- When told it won, the bidder calls `pay` with no balance check and no
  error handling.
- The payments layer's `transfer` checks the balance. If funds are short,
  it records a `payment_rejected` event and raises `PaymentError`.
- A search for "balance" in `agents.py` found no matches, so I found no
  balance check in the agent code. I did not read the auctioneer's
  winner-selection code line by line.

My interpretation (an inference from the traceback): bidder-y was awarded
the item, and the balance was only enforced when money moved. The error was
unhandled, so it stopped the whole run before any verdict was written.

## What surprised me
My prediction was wrong in two ways. I expected a disqualification at the
award step, but the check happens at payment. I also expected a clean
outcome, but the result was a crash with no evidence bundle, unlike the
scenario that fails on purpose (`capability_spoofing_weak_auth`), which
finishes and records a FAILED verdict.

## Use of AI and other help
I used Claude to explain the repository and commands, help me read errors
and code, and suggest comparing 600 versus 800 with a table of possible
behaviors. That table turned out to be incomplete: it missed the case where
balance is only checked at payment. I chose the setting, wrote my
predictions, ran the experiments in Google Colab, and drew the conclusions.
Claude drafted this README from my results.

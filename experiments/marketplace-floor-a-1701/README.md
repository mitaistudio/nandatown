# Experiment: lower seller-a's floor price in `marketplace`

Tested on `main` at `cd58d75`, nandatown 0.2.0, evaluator `lab-0.2.6`, seed 42.

## The change

[`marketplace_floor_a_1701.yaml`](marketplace_floor_a_1701.yaml) is a copy of
`src/nandatown/sim/scenarios/marketplace.yaml` with one value changed:

```diff
-  - name: seller-a ... config: {sku: widget, ask_cents: 2100, floor_cents: 1800, ...}
+  - name: seller-a ... config: {sku: widget, ask_cents: 2100, floor_cents: 1701, ...}
```

`floor_cents` is the lowest offer a seller will accept during negotiation.
seller-b's floor is 1700, so this puts seller-a's floor one cent above it.

```bash
nandatown run marketplace                                                         # original
nandatown run experiments/marketplace-floor-a-1701/marketplace_floor_a_1701.yaml  # changed
```

## Why I chose it and what I expected (written before running)

I wanted to understand how a seller's floor affects who wins the sale
(I called it "the auction" at the time; it is the marketplace negotiation).

My prediction, as I wrote it before running:

> "seller b will sell it because seller a is starting with a higher ask price"

## Evidence

|                   | Original (seller-a floor 1800)                                  | Changed (seller-a floor 1701) |
| ----------------- | --------------------------------------------------------------- | ----------------------------- |
| Verdict           | PASSED, 8 of 8 stages                                           | PASSED, 8 of 8 stages         |
| Events recorded   | 65                                                              | 65                            |
| Round 1           | buyer picks seller-b, offers 1596, seller-b counters 1795, sold | same                          |
| Round 2           | buyer returns to seller-b only, same prices, sold               | same                          |
| seller-b received | 7180 cents                                                      | 7180 cents                    |
| seller-a received | 0                                                               | 0                             |

Apart from the run ID, the two event logs are identical line for line.

What happened to seller-a in both runs:

```
ev-14 quote_request   buyer-1  -> seller-a
ev-17 quote_response  seller-a -> buyer-1   {"unit_cents": 2100}
ev-19 quote_response  seller-b -> buyer-1   {"unit_cents": 1995}
ev-22 negotiation_started  buyer-1, seller: seller-b
```

seller-a was asked for a quote once and never entered a negotiation. In
round 2 the buyer asked only seller-b (ev-43).

Where the code uses the setting: `floor_cents` is read only in
`Seller.handle_nego_offer` (`src/nandatown/sim/agents.py`, lines 61-72), which
runs when a seller receives an offer. The buyer chooses which seller to
negotiate with in `Buyer.close_quotes` (lines 118-128).

## What I learned

The prediction was right, though the reasoning was only partly accurate. Seller-a lost round 1 because of its higher asking price. Because the buyer collects quotes and negotiates exclusively with the lowest bidder, seller-a was eliminated at the quote stage—before its floor price could ever come into play. In this marketplace, asking price alone determines the winner; the floor price only determines the final payout for the seller who wins that first step.

## Use of AI and other help

The choice of setting, the prediction and the "What I learned" section are mine.

I used Claude Code (Anthropic's AI coding assistant) in my local checkout. It
set up the Python environment, listed the scenario's settings and what each
one controls, made the one-line file edit, ran both scenarios, compared the
event logs, and pointed me to where `floor_cents` is used in the code. It
drafted this README's structure and the evidence section from the run output.

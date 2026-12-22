# Marketplace: a lower asking price wins the buyer, but the buyer pays more

Scenario: built-in `marketplace` (seed 42), commit `cd58d758b902d5091d131b85603f1787ad692a11`, nandatown 0.2.0, evaluator lab-0.2.6.

## Change

One value in `marketplace_ask.yaml`, a copy of `src/nandatown/sim/scenarios/marketplace.yaml`:

    seller-a ask_cents: 2100 -> 1950

Everything else is unchanged: floors (seller-a 1800, seller-b 1700), seller-b ask 1995, buyer cap 1900, quantity 2, two rounds, seed, fault, layers.

Why: in the baseline the lowest quote and the best final price come from the same seller, so the run cannot show which one the buyer chooses on. This change separates them.

## Prediction (before running)

The buyer switches to seller-a and opens at 1560. Seller-a counters at the midpoint, 1755, which is below its own 1800 floor, and the deal goes through anyway.

## Result

    nandatown run marketplace --out runs/baseline
    nandatown run experiments/chenyu-marketplace-ask/marketplace_ask.yaml --out runs/ask

| | Baseline | Changed | Event |
|---|---|---|---|
| Seller chosen | seller-b | seller-a | ev-22 |
| Opening offer | 1596 | 1560 | ev-23 |
| Counter, accepted | 1795 | 1800 | ev-26, ev-29 |
| Escrow per round | 3590 | 3600 | ev-30, ev-55 |
| Buyer paid, two rounds | 7180 | 7200 | ev-36, ev-60 |
| Seller-b earned | 7180 | 0 | |
| Verdict | PASSED 8/8 | PASSED 8/8 | |

Amounts are cents. Changed run, `events.jsonl` line 26:

    {"event_id":"ev-26","run_id":"sim-6447172c897f","at":1.6,"observer":"seller-a","kind":"counter_made","subject":"n-1","detail":{"cents":1800}}

The lower quote won the buyer, who then paid 5 cents more per widget. The two `report.md` files differ only in run ID and rerun command, although all of seller-b's revenue moved to seller-a.

## Surprise and further check

I predicted a counter of 1755; the trace shows 1800. `src/nandatown/sim/agents.py` line 71 is `counter = max(floor, (offered + ask) // 2)`: the seller never counters below its floor.

Check: if the floor sets the price, lowering the ask again should not change it. A plain midpoint at `ask_cents: 1850` would be 1665.

    sed 's/ask_cents: 1950/ask_cents: 1850/' experiments/chenyu-marketplace-ask/marketplace_ask.yaml > runs/check_ask1850.yaml
    nandatown run runs/check_ask1850.yaml --out runs/check

Result: opening offer 1480, counter 1800, escrow 3600. Same price. The ask decides which seller wins; the floor, which the buyer cannot see, decides what it pays.

Limitation: three ask values with scripted, deterministic agents that haggle for one round.

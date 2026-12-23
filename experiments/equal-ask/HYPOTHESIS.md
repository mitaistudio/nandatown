# Hypothesis (written before running)

Change: seller-a `ask_cents` 2100 -> 1995, so both sellers ask the same price.
Everything else (floors, buyer, fault, seed 42) is unchanged.

Prediction: with no price difference, the buyer will split its two rounds,
buying once from seller-a and once from seller-b ("1 and 1").

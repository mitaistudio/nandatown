# The verified liar: capability_spoofing with a self signed card

## Hypothesis (written and committed before running the change)

Baseline: capability_spoofing, seed 42, commit cd58d75, run sim-abd13196eb9b (PASSED).

Change: spoofer forge_key_of: shadow -> spoofer. Nothing else changes (same seed, agents, prices, stock and layers). The validator line only makes sure the run is scored by the same capability_spoofing checks.

Why: in real life the bigger risk is not a fake identity. It is a real agent that lies about what it can do. A signature proves who you are, not what you can do.

Prediction: the card will verify, so spoof_detected fails. The buyer will see two sellers. The spoofer quotes 1 cent, so the buyer will choose it, offer 0 cents, and then wait, because the spoofer never answers offers. No money moves, so ledger_conserved passes, but containment and honest_trade_completed fail.

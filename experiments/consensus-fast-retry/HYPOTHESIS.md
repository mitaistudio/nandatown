# Hypothesis (written 2026-12-18T18:43:00Z, before running the changed scenario)

Change: proposer `retry_after` 1.5 -> 0.15. Held fixed: seed 42, agents, faults, max_time, all layers.

Why: memory.v1 latency is 0.1 s each way, so a prepare->ack round trip is 0.2 s.
A retry timer shorter than the round trip fires before any ack can arrive.

Prediction:
- Verdict still PASSED (proposer counts acks in a set of senders, so repeats are not double-counted).
- Commit moves from t=2.2 to about t=0.85.
- More traffic: proposer re-sends prepare to all 3 acceptors at ~0.65 (no ack yet),
  then to the 2 still missing at ~0.80: about 8 prepares vs 5 in the baseline.
- Same two acks dropped as baseline (the 1st and 3rd prepare_ack); no further drops.

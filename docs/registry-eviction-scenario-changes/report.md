NANDA Town System Fitness Report
========================================
Run:       sim-06174bd66b7f
Scenario:  registry_eviction (seed 7)
Faults:    none
Agents:    seller-honest (seller), seller-rival (rival_forger), buyer-1 (buyer)
Releases:  evaluator lab-0.2.6, nandatown 0.2.0, python 3.13.5
Duration:  1.9 logical seconds, deterministic
Verdict:   FAILED
First broken stage: listing_intact (a quote request must arrive at the honest seller after the forgery)
Rerun:     nandatown run src/nandatown/sim/scenarios/registry_eviction copy.yaml --seed 7

The journey: bring, connect, attempt, disrupt, inspect, improve.

Stages (each one a separate claim with its own failure boundary):
  forgery_detected        Passed               the forged card was recorded as unverified or refused [ev-15]
  listing_intact          Failed               a quote request reached the honest seller after the forged card [ev-15]
                          note: a quote request must arrive at the honest seller after the forgery
  honest_trade_completed  Failed               the real trade still went through [ev-37]
                          note: the honest seller must be paid for an order placed after the forgery
  ledger_conserved        Passed               money was conserved across every movement [ev-32, ev-37]
                          note: 10000 cents conserved across every movement
  privacy                 Not tested           not exercised in this run
                          note: no redaction declared by this scenario

Events recorded: 42. Intents recorded: 16.
This result applies only to the named agents, releases, scenario, failure, evaluator, and time window.
One run is one scoped observation, not a certificate.
Improve: fix what failed and rerun the same profile.

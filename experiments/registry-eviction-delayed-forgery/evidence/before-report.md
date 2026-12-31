NANDA Town System Fitness Report
========================================
Run:       sim-758d6964aa12
Scenario:  registry_eviction (seed 42)
Faults:    none
Agents:    seller-honest (seller), seller-rival (rival_forger), buyer-1 (buyer)
Releases:  evaluator lab-0.2.6, nandatown 0.2.0, python 3.13.14
Duration:  1.9 logical seconds, deterministic
Verdict:   PASSED
Rerun:     nandatown run scenario.yaml --seed 42

The journey: bring, connect, attempt, disrupt, inspect, improve.

Stages (each one a separate claim with its own failure boundary):
  forgery_detected        Passed               the forged card was recorded as unverified or refused [ev-15]
  listing_intact          Passed               a quote request reached the honest seller after the forged card [ev-16, ev-18]
  honest_trade_completed  Passed               the real trade still went through [ev-37]
  ledger_conserved        Passed               money was conserved across every movement [ev-32, ev-37]
                          note: 10000 cents conserved across every movement
  privacy                 Not tested           not exercised in this run
                          note: no redaction declared by this scenario

Events recorded: 42. Intents recorded: 16.
This result applies only to the named agents, releases, scenario, failure, evaluator, and time window.
One run is one scoped observation, not a certificate.
Improve: fix what failed and rerun the same profile.

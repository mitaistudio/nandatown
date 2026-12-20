NANDA Town System Fitness Report
========================================
Run:       sim-5a60017ed7fc
Scenario:  capped_influence (seed 42)
Faults:    none
Agents:    seller-honest (seller), buyer-1 (buyer), slanderer (slanderer)
Releases:  evaluator lab-0.2.6, nandatown 0.2.0, python 3.12.7
Duration:  5.0 logical seconds, deterministic
Verdict:   PASSED
Rerun:     nandatown run capped_influence --seed 42

The journey: bring, connect, attempt, disrupt, inspect, improve.

Stages (each one a separate claim with its own failure boundary):
  slander_filed           Passed                [ev-36, ev-38, ev-40, ev-42, ev-44]
  influence_capped        Passed                [ev-33, ev-34, ev-36, ev-37, ev-38, ev-39, ev-40, ev-41]
                          note: every observer moved each score by at most 1, observers without a settled trade moved nothing, and each enfranchisement is recorded; claim truth and reporter authority are not tested
  honest_signal_survives  Passed                [ev-34, ev-37, ev-39, ev-41, ev-43, ev-45]
  honest_trade_completed  Passed               the real trade still went through [ev-31]
  ledger_conserved        Passed               money was conserved across every movement [ev-26, ev-31]
                          note: 10000 cents conserved across every movement
  privacy                 Not tested           not exercised in this run
                          note: no redaction declared by this scenario

Events recorded: 46. Intents recorded: 18.
This result applies only to the named agents, releases, scenario, failure, evaluator, and time window.
One run is one scoped observation, not a certificate.
Improve: fix what failed and rerun the same profile.

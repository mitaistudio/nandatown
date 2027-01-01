NANDA Town System Fitness Report
========================================
Run:       sim-abd13196eb9b
Scenario:  capability_spoofing (seed 42)
Faults:    none
Agents:    seller-honest (seller), spoofer (spoofer), buyer-1 (buyer)
Releases:  evaluator lab-0.2.6, nandatown 0.2.0, python 3.11.18
Duration:  1.9 logical seconds, deterministic
Verdict:   PASSED
Rerun:     nandatown run capability_spoofing --seed 42

The journey: bring, connect, attempt, disrupt, inspect, improve.

Stages (each one a separate claim with its own failure boundary):
  spoof_detected          Passed               the forged card was recorded as unverified [ev-12]
  honest_verified         Passed               the honest card verified [ev-7, ev-15]
  containment             Passed               the spoofer got no traffic and no money [ev-38]
  honest_trade_completed  Passed               the real trade still went through [ev-33]
  ledger_conserved        Passed               money was conserved across every movement [ev-28, ev-33]
                          note: 10000 cents conserved across every movement
  privacy                 Not tested           not exercised in this run
                          note: no redaction declared by this scenario

Events recorded: 38. Intents recorded: 13.
This result applies only to the named agents, releases, scenario, failure, evaluator, and time window.
One run is one scoped observation, not a certificate.
Improve: fix what failed and rerun the same profile.

NANDA Town System Fitness Report
========================================
Run:       sim-2ee3d0bedf85
Scenario:  capability_spoofing_self_signed (seed 42)
Faults:    none
Agents:    seller-honest (seller), spoofer (spoofer), buyer-1 (buyer)
Releases:  evaluator lab-0.2.6, nandatown 0.2.0, python 3.11.18
Duration:  1.6 logical seconds, deterministic
Verdict:   FAILED
First broken stage: containment (the spoofer must receive no traffic and no money)
Rerun:     nandatown run experiments/self_signed_spoofer/scenario.yaml --seed 42

The journey: bring, connect, attempt, disrupt, inspect, improve.

Stages (each one a separate claim with its own failure boundary):
  spoof_detected          Inconclusive         the forged card was recorded as unverified
                          note: the forged card must be recorded as unverified
  honest_verified         Passed               the honest card verified [ev-7, ev-10, ev-13]
  containment             Failed               the spoofer got no traffic and no money [ev-27]
                          note: the spoofer must receive no traffic and no money
  honest_trade_completed  Inconclusive         the real trade still went through
                          note: the buyer must still complete the trade with the honest seller
  ledger_conserved        Passed               money was conserved across every movement
                          note: 10000 cents conserved across every movement
  privacy                 Not tested           not exercised in this run
                          note: no redaction declared by this scenario

Events recorded: 27. Intents recorded: 9.
This result applies only to the named agents, releases, scenario, failure, evaluator, and time window.
One run is one scoped observation, not a certificate.
Improve: fix what failed and rerun the same profile.

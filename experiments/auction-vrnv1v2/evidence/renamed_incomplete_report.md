NANDA Town System Fitness Report
========================================
Run:       sim-cc1e4bb7f796
Scenario:  auction_changed (seed 42)
Faults:    none
Agents:    auctioneer (auctioneer), bidder-x (bidder), bidder-y (bidder), bidder-late (bidder)
Releases:  evaluator lab-0.2.6, nandatown 0.2.0, python 3.12.0
Duration:  3.8 logical seconds, deterministic
Verdict:   INCOMPLETE
First broken stage: validator (no validator registered for 'auction_changed')
Rerun:     nandatown run experiments\auction-vrnv1v2\auction_changed.yaml --seed 42

The journey: bring, connect, attempt, disrupt, inspect, improve.

Stages (each one a separate claim with its own failure boundary):
  validator         Inconclusive         
                    note: no validator registered for 'auction_changed'
  ledger_conserved  Passed               money was conserved across every movement [ev-40]
                    note: 6000 cents conserved across every movement
  privacy           Not tested           not exercised in this run
                    note: no redaction declared by this scenario

Events recorded: 53. Intents recorded: 21.
This result applies only to the named agents, releases, scenario, failure, evaluator, and time window.
One run is one scoped observation, not a certificate.
Improve: fix what failed and rerun the same profile.

NANDA Town System Fitness Report
========================================
Run:       sim-c0a936b7d123
Scenario:  auction (seed 42)
Faults:    none
Agents:    auctioneer (auctioneer), bidder-x (bidder), bidder-y (bidder), bidder-late (bidder)
Releases:  evaluator lab-0.2.6, nandatown 0.2.0, python 3.14.8
Duration:  6.7 logical seconds, deterministic
Verdict:   PASSED
Rerun:     nandatown run experiments/yunpeng-cui/followup.yaml --seed 42

The journey: bring, connect, attempt, disrupt, inspect, improve.

Stages (each one a separate claim with its own failure boundary):
  announced         Passed               the task was announced with its award rule [ev-18]
  bidding           Passed               on-time bids counted, late bids rejected [ev-27, ev-30, ev-52]
  award             Passed               the award followed the declared rule [ev-31]
  settlement        Passed               money moved only through recorded escrow [ev-5, ev-18, ev-31, ev-37]
                    note: one payment to the auctioneer for this task's recorded award
  delivery          Passed               the item reached the winner [ev-47]
  ledger_conserved  Passed               money was conserved across every movement [ev-37]
                    note: 6000 cents conserved across every movement
  privacy           Not tested           not exercised in this run
                    note: no redaction declared by this scenario

Events recorded: 53. Intents recorded: 21.
This result applies only to the named agents, releases, scenario, failure, evaluator, and time window.
One run is one scoped observation, not a certificate.
Improve: fix what failed and rerun the same profile.

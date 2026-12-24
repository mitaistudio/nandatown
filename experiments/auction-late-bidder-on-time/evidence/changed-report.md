NANDA Town System Fitness Report
========================================
Run:       sim-84134fbf12f8
Scenario:  auction (seed 42)
Faults:    none
Agents:    auctioneer (auctioneer), bidder-x (bidder), bidder-y (bidder), bidder-late (bidder)
Releases:  evaluator lab-0.2.6, nandatown 0.2.0, python 3.13.18
Duration:  3.8 logical seconds, deterministic
Verdict:   FAILED
First broken stage: bidding (expected two on-time bids and the late bid rejected)
Rerun:     nandatown run experiments/auction-late-bidder-on-time/auction_late_bidder_on_time.yaml --seed 42

The journey: bring, connect, attempt, disrupt, inspect, improve.

Stages (each one a separate claim with its own failure boundary):
  announced         Passed               the task was announced with its award rule [ev-18]
  bidding           Failed               on-time bids counted, late bids rejected [ev-27, ev-30, ev-33]
                    note: expected two on-time bids and the late bid rejected
  award             Passed               the award followed the declared rule [ev-34]
  settlement        Passed               money moved only through recorded escrow [ev-5, ev-18, ev-34, ev-40]
                    note: one payment to the auctioneer for this task's recorded award
  delivery          Passed               the item reached the winner [ev-50]
  ledger_conserved  Passed               money was conserved across every movement [ev-40]
                    note: 6000 cents conserved across every movement
  privacy           Not tested           not exercised in this run
                    note: no redaction declared by this scenario

Events recorded: 53. Intents recorded: 21.
This result applies only to the named agents, releases, scenario, failure, evaluator, and time window.
One run is one scoped observation, not a certificate.
Improve: fix what failed and rerun the same profile.

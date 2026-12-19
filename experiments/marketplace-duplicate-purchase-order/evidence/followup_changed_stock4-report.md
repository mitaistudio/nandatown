NANDA Town System Fitness Report
========================================
Run:       sim-42986878b1e1
Scenario:  marketplace (seed 42)
Faults:    duplicate purchase_order
Agents:    seller-a (seller), seller-b (seller), buyer-1 (buyer)
Releases:  evaluator lab-0.2.6, nandatown 0.2.0, python 3.13.14
Duration:  4.3 logical seconds, deterministic
Verdict:   FAILED
First broken stage: duplicate_recognized (the duplicated delivery must be recognized and released once)
Rerun:     nandatown run experiments/marketplace-duplicate-purchase-order/followup/changed_stock4.yaml --seed 42

The journey: bring, connect, attempt, disrupt, inspect, improve.

Stages (each one a separate claim with its own failure boundary):
  discovery             Passed               cards published and peers found through the index [ev-7, ev-10, ev-13, ev-14, ev-15, ev-45]
  negotiation           Passed               offers alternated to an agreed price inside bounds [ev-4, ev-22, ev-23, ev-26, ev-29, ev-49, ev-50, ev-53]
                        note: two configured negotiations have bounded integer acceptances
  settlement            Inconclusive         money moved only through recorded escrow
                        note: missing escrow release evidence for one of two transactions
  duplicate_recognized  Failed               the participant recognized work it already handled [ev-32, ev-44]
                        note: the duplicated delivery must be recognized and released once
  reputation            Failed               receipts drove the public score [ev-41, ev-40]
                        note: expected the winning seller to end with reputation 2 from two good receipts
  memory_reuse          Passed               a remembered counterparty replaced a fresh lookup [ev-42]
  ledger_conserved      Passed               money was conserved across every movement [ev-30, ev-38, ev-57]
                        note: 10000 cents conserved across every movement
  privacy               Passed               declared private fields never left the run [ev-63]
                        note: fields ['budget_cents'] never left the run

Events recorded: 63. Intents recorded: 23.
This result applies only to the named agents, releases, scenario, failure, evaluator, and time window.
One run is one scoped observation, not a certificate.
Improve: fix what failed and rerun the same profile.

NANDA Town System Fitness Report
========================================
Run:       sim-686833eb08f6
Scenario:  marketplace (seed 42)
Faults:    duplicate purchase_order
Agents:    seller-a (seller), seller-b (seller), buyer-1 (buyer)
Releases:  evaluator lab-0.2.6, nandatown 0.2.0, python 3.13.14
Duration:  4.3 logical seconds, deterministic
Verdict:   PASSED
Rerun:     nandatown run experiments/marketplace-duplicate-purchase-order/scenario.yaml --seed 42

The journey: bring, connect, attempt, disrupt, inspect, improve.

Stages (each one a separate claim with its own failure boundary):
  discovery             Passed               cards published and peers found through the index [ev-7, ev-10, ev-13, ev-14, ev-15, ev-45]
  negotiation           Passed               offers alternated to an agreed price inside bounds [ev-4, ev-22, ev-23, ev-26, ev-29, ev-49, ev-50, ev-53]
                        note: two configured negotiations have bounded integer acceptances
  settlement            Passed               money moved only through recorded escrow [ev-4, ev-22, ev-23, ev-26, ev-29, ev-30, ev-31, ev-38]
                        note: two orders match their negotiations and exact escrow settlements
  duplicate_recognized  Passed               the participant recognized work it already handled [ev-32, ev-44]
  reputation            Passed               receipts drove the public score [ev-41, ev-40, ev-65, ev-64]
                        note: recorded receipt claims and reference score arithmetic agree; claim truth and reporter authority are not tested
  memory_reuse          Passed               a remembered counterparty replaced a fresh lookup [ev-42, ev-66]
  ledger_conserved      Passed               money was conserved across every movement [ev-30, ev-38, ev-57, ev-62]
                        note: 10000 cents conserved across every movement
  privacy               Passed               declared private fields never left the run [ev-67]
                        note: fields ['budget_cents'] never left the run

Events recorded: 67. Intents recorded: 25.
This result applies only to the named agents, releases, scenario, failure, evaluator, and time window.
One run is one scoped observation, not a certificate.
Improve: fix what failed and rerun the same profile.

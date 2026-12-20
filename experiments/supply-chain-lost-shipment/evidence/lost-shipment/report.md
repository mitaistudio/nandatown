NANDA Town System Fitness Report
========================================
Run:       sim-9cddb80a7148
Scenario:  supply_chain_lost_shipment (seed 42)
Faults:    drop part_delivery
Agents:    customer (customer), maker (manufacturer), axle-1 (supplier), axle-2 (supplier), wheel-1 (supplier), wheel-2 (supplier)
Releases:  evaluator lab-0.2.6, nandatown 0.2.0, python 3.12.2
Duration:  1.8 logical seconds, deterministic
Verdict:   FAILED
First broken stage: milestones (each awarded part must be paid through escrow, including the delayed delivery)
Rerun:     nandatown run experiments/supply-chain-lost-shipment/scenario.yaml --seed 42

The journey: bring, connect, attempt, disrupt, inspect, improve.

Stages (each one a separate claim with its own failure boundary):
  procurement       Passed               every component went to the lowest bid [ev-43, ev-46]
  milestones        Failed               each part was paid through its own escrow [ev-55]
                    note: each awarded part must be paid through escrow, including the delayed delivery
  assembly_order    Inconclusive         parts before assembly, assembly before delivery
                    note: all parts must arrive before assembly, and assembly before the final delivery
  customer_settled  Inconclusive         the customer paid exactly once
                    note: the customer's escrow must be released exactly once
  ledger_conserved  Passed               money was conserved across every movement [ev-26, ev-44, ev-47, ev-55]
                    note: 14000 cents conserved across every movement
  privacy           Not tested           not exercised in this run
                    note: no redaction declared by this scenario

Events recorded: 59. Intents recorded: 31.
This result applies only to the named agents, releases, scenario, failure, evaluator, and time window.
One run is one scoped observation, not a certificate.
Improve: fix what failed and rerun the same profile.

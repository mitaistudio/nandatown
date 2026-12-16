NANDA Town System Fitness Report
========================================
Run:       sim-48e7307565b9
Scenario:  supply_chain (seed 42)
Faults:    delay part_delivery
Agents:    customer (customer), maker (manufacturer), axle-1 (supplier), axle-2 (supplier), wheel-1 (supplier), wheel-2 (supplier)
Releases:  evaluator lab-0.2.6, nandatown 0.2.0, python 3.11.13
Duration:  3.4 logical seconds, deterministic
Verdict:   PASSED
Rerun:     nandatown run runs/checks/check_750.yaml --seed 42

The journey: bring, connect, attempt, disrupt, inspect, improve.

Stages (each one a separate claim with its own failure boundary):
  procurement       Passed               every component went to the lowest bid [ev-43, ev-46]
  milestones        Passed               each part was paid through its own escrow [ev-55, ev-60, ev-67, ev-51]
  assembly_order    Passed               parts before assembly, assembly before delivery [ev-64, ev-66]
  customer_settled  Passed               the customer paid exactly once [ev-67]
  ledger_conserved  Passed               money was conserved across every movement [ev-26, ev-44, ev-47, ev-55, ev-60, ev-67]
                    note: 12750 cents conserved across every movement
  privacy           Not tested           not exercised in this run
                    note: no redaction declared by this scenario

Events recorded: 71. Intents recorded: 36.
This result applies only to the named agents, releases, scenario, failure, evaluator, and time window.
One run is one scoped observation, not a certificate.
Improve: fix what failed and rerun the same profile.

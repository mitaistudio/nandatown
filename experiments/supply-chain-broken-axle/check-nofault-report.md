NANDA Town System Fitness Report
========================================
Run:       sim-c304daf477a4
Scenario:  supply_chain (seed 42)
Faults:    none
Agents:    customer (customer), maker (manufacturer), axle-1 (supplier), axle-2 (supplier), wheel-1 (supplier), wheel-2 (supplier)
Releases:  evaluator lab-0.2.6, nandatown 0.2.0, python 3.11.7
Duration:  2.4 logical seconds, deterministic
Verdict:   FAILED
First broken stage: milestones (each awarded part must be paid through escrow, including the delayed delivery)
Rerun:     nandatown run /private/tmp/claude-501/s/665471120496/scratchpad/supply_chain_nofault.yaml --seed 42

The journey: bring, connect, attempt, disrupt, inspect, improve.

Stages (each one a separate claim with its own failure boundary):
  procurement       Passed               every component went to the lowest bid [ev-43, ev-46]
  milestones        Failed               each part was paid through its own escrow [ev-54, ev-59, ev-66]
                    note: each awarded part must be paid through escrow, including the delayed delivery
  assembly_order    Passed               parts before assembly, assembly before delivery [ev-63, ev-65]
  customer_settled  Passed               the customer paid exactly once [ev-66]
  ledger_conserved  Passed               money was conserved across every movement [ev-26, ev-44, ev-47, ev-54, ev-59, ev-66]
                    note: 14000 cents conserved across every movement
  privacy           Not tested           not exercised in this run
                    note: no redaction declared by this scenario

Events recorded: 70. Intents recorded: 36.
This result applies only to the named agents, releases, scenario, failure, evaluator, and time window.
One run is one scoped observation, not a certificate.
Improve: fix what failed and rerun the same profile.

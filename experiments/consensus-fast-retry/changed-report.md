NANDA Town System Fitness Report
========================================
Run:       sim-b822c6bc2a9b
Scenario:  consensus_fast_retry (seed 42)
Faults:    drop prepare_ack, drop prepare_ack
Agents:    proposer (proposer), acceptor-1 (acceptor), acceptor-2 (acceptor), acceptor-3 (acceptor)
Releases:  evaluator lab-0.2.6, nandatown 0.2.0, python 3.11.7
Duration:  1.0 logical seconds, deterministic
Verdict:   PASSED
Rerun:     nandatown run experiments/consensus-fast-retry/scenario.yaml --seed 42

The journey: bring, connect, attempt, disrupt, inspect, improve.

Stages (each one a separate claim with its own failure boundary):
  quorum_commit     Passed               commit only after a quorum of acknowledgements [ev-44]
                    note: each commit follows 2 distinct eligible acknowledgements for its value
  agreement         Passed               every honest agent committed the same value [ev-56, ev-59, ev-62]
  fault_recovered   Passed               the dropped message was retried and recovered [ev-23, ev-28, ev-29, ev-40]
  ledger_conserved  Passed               money was conserved across every movement [ev-65]
                    note: complete run recorded no money moved
  privacy           Not tested           not exercised in this run
                    note: no redaction declared by this scenario

Events recorded: 65. Intents recorded: 24.
This result applies only to the named agents, releases, scenario, failure, evaluator, and time window.
One run is one scoped observation, not a certificate.
Improve: fix what failed and rerun the same profile.

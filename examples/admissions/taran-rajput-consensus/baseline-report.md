NANDA Town System Fitness Report
========================================
Run:       sim-bfd4a3c27967
Scenario:  consensus (seed 42)
Faults:    drop prepare_ack, drop prepare_ack
Agents:    proposer (proposer), acceptor-1 (acceptor), acceptor-2 (acceptor), acceptor-3 (acceptor)
Releases:  evaluator lab-0.2.6, nandatown 0.2.0, python 3.12.16
Duration:  3.5 logical seconds, deterministic
Verdict:   PASSED
Rerun:     nandatown run consensus --seed 42

The journey: bring, connect, attempt, disrupt, inspect, improve.

Stages (each one a separate claim with its own failure boundary):
  quorum_commit     Passed               commit only after a quorum of acknowledgements [ev-38]
                    note: each commit follows 2 distinct eligible acknowledgements for its value
  agreement         Passed               every honest agent committed the same value [ev-45, ev-48, ev-51]
  fault_recovered   Passed               the dropped message was retried and recovered [ev-23, ev-28, ev-30]
  ledger_conserved  Passed               money was conserved across every movement [ev-52]
                    note: complete run recorded no money moved
  privacy           Not tested           not exercised in this run
                    note: no redaction declared by this scenario

Events recorded: 52. Intents recorded: 18.
This result applies only to the named agents, releases, scenario, failure, evaluator, and time window.
One run is one scoped observation, not a certificate.
Improve: fix what failed and rerun the same profile.

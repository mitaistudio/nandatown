NANDA Town System Fitness Report
========================================
Run:       sim-0add14eb943c
Scenario:  consensus (seed 42)
Faults:    drop prepare_ack, drop prepare_ack
Agents:    proposer (proposer), acceptor-1 (acceptor), acceptor-2 (acceptor), acceptor-3 (acceptor)
Releases:  evaluator lab-0.2.6, nandatown 0.2.0, python 3.14.6
Duration:  2.0 logical seconds, deterministic
Verdict:   FAILED
First broken stage: fault_recovered (the dropped acknowledgements must force a retry of the missing acceptors)
Rerun:     nandatown run experiments/consensus-nth-counting/scenario.yaml --seed 42

The journey: bring, connect, attempt, disrupt, inspect, improve.

Stages (each one a separate claim with its own failure boundary):
  quorum_commit     Passed               commit only after a quorum of acknowledgements [ev-30]
                    note: each commit follows 2 distinct eligible acknowledgements for its value
  agreement         Passed               every honest agent committed the same value [ev-36, ev-39, ev-42]
  fault_recovered   Failed               the dropped message was retried and recovered [ev-23]
                    note: the dropped acknowledgements must force a retry of the missing acceptors
  ledger_conserved  Passed               money was conserved across every movement [ev-43]
                    note: complete run recorded no money moved
  privacy           Not tested           not exercised in this run
                    note: no redaction declared by this scenario

Events recorded: 43. Intents recorded: 14.
This result applies only to the named agents, releases, scenario, failure, evaluator, and time window.
One run is one scoped observation, not a certificate.
Improve: fix what failed and rerun the same profile.

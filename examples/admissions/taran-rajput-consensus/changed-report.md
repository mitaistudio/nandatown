NANDA Town System Fitness Report
========================================
Run:       sim-b5b3408a221b
Scenario:  consensus (seed 42)
Faults:    drop prepare_ack, drop prepare_ack
Agents:    proposer (proposer), acceptor-1 (acceptor), acceptor-2 (acceptor), acceptor-3 (acceptor), acceptor-4 (acceptor), acceptor-5 (acceptor), acceptor-6 (acceptor), acceptor-7 (acceptor), acceptor-8 (acceptor), acceptor-9 (acceptor), acceptor-10 (acceptor), acceptor-11 (acceptor), acceptor-12 (acceptor), acceptor-13 (acceptor), acceptor-14 (acceptor), acceptor-15 (acceptor), acceptor-16 (acceptor), acceptor-17 (acceptor), acceptor-18 (acceptor), acceptor-19 (acceptor), acceptor-20 (acceptor), acceptor-21 (acceptor), acceptor-22 (acceptor), acceptor-23 (acceptor), acceptor-24 (acceptor), acceptor-25 (acceptor), acceptor-26 (acceptor), acceptor-27 (acceptor), acceptor-28 (acceptor), acceptor-29 (acceptor), acceptor-30 (acceptor), acceptor-31 (acceptor), acceptor-32 (acceptor), acceptor-33 (acceptor), acceptor-34 (acceptor), acceptor-35 (acceptor), acceptor-36 (acceptor), acceptor-37 (acceptor), acceptor-38 (acceptor), acceptor-39 (acceptor), acceptor-40 (acceptor), acceptor-41 (acceptor), acceptor-42 (acceptor), acceptor-43 (acceptor), acceptor-44 (acceptor), acceptor-45 (acceptor), acceptor-46 (acceptor), acceptor-47 (acceptor), acceptor-48 (acceptor), acceptor-49 (acceptor)
Releases:  evaluator lab-0.2.6, nandatown 0.2.0, python 3.12.16
Duration:  2.0 logical seconds, deterministic
Verdict:   FAILED
First broken stage: fault_recovered (the dropped acknowledgements must force a retry of the missing acceptors)
Rerun:     nandatown run assessment-runs/experiment/consensus-50-agents.yaml --seed 42

The journey: bring, connect, attempt, disrupt, inspect, improve.

Stages (each one a separate claim with its own failure boundary):
  quorum_commit     Passed               commit only after a quorum of acknowledgements [ev-376]
                    note: each commit follows 25 distinct eligible acknowledgements for its value
  agreement         Passed               every honest agent committed the same value [ev-450, ev-453, ev-456, ev-459, ev-462, ev-465, ev-468, ev-471]
  fault_recovered   Failed               the dropped message was retried and recovered [ev-253, ev-258]
                    note: the dropped acknowledgements must force a retry of the missing acceptors
  ledger_conserved  Passed               money was conserved across every movement [ev-595]
                    note: complete run recorded no money moved
  privacy           Not tested           not exercised in this run
                    note: no redaction declared by this scenario

Events recorded: 595. Intents recorded: 198.
This result applies only to the named agents, releases, scenario, failure, evaluator, and time window.
One run is one scoped observation, not a certificate.
Improve: fix what failed and rerun the same profile.

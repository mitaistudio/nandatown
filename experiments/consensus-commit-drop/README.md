# Consensus: Drop a Commit Instead of an Acknowledgement

**Scenario:** `consensus` (Lab), NANDA Town commit `cd58d758b902d5091d131b85603f1787ad692a11`
**One change:** second fault `kind: prepare_ack` → `kind: commit`.
Everything else is fixed: the first dropped `prepare_ack`, `nth: 2`, the agents, seed 42 and the scenario name. 

Note: The copied `description:` line still describes the original scenario; the run does not use it.

## Why this setting
The original scenario tests message loss before commitment, which can be recovered by retries. I wanted to test message loss after commitment, where there is no retry (`src/nandatown/sim/agents.py:394`).

## Hypothesis
The proposer would still reach quorum and commit, but one acceptor would miss the commit message, so the agents would no longer all agree on the committed value.

## Evidence

| | Baseline (`sim-58166c79d5a9`) | Changed (`sim-ba2a2a9e8952`) |
|---|---|---|
| Dropped | 2 `prepare_ack` | 1 `prepare_ack`, 1 `commit` to acceptor-2 |
| Retry | yes (t=2.0) | no |
| Acceptors that committed the value | 3 of 3 | **2 of 3** |
| `quorum_commit` | Passed | Passed |
| `agreement` | Passed | **Failed** |
| `fault_recovered` | Passed | **Failed** |
| Verdict | PASSED | **FAILED** |
| Events / logical time | 52 / 3.5 s | 41 / 2.0 s |

Changed run output:
`First broken stage: agreement (every acceptor must commit the configured proposed value)`

The dropped commit, `evidence/changed-sim-ba2a2a9e8952/events.jsonl` line 33:
`"kind":"message_dropped","subject":"m-8","detail":{"to":"acceptor-2","kind":"commit","fault":"drop"}`

The shorter run is consistent with reaching quorum without the retry cycle.

## Investigation
I was surprised that `fault_recovered` also failed after the change. I first thought this might mean the system tried and failed to recover the dropped commit. I checked the trace and proposer logic to understand why. The changed run had no `proposal_retry` event, and the proposer has no retry mechanism for commit messages. It reached quorum at t=0.7 and marked itself committed. When the retry timer fired at t=2.0, `check()` immediately returned because `self.committed` was already true. I also checked the validator and found that `fault_recovered` requires a dropped message, a `proposal_retry`, and extra `prepare` messages (`src/nandatown/sim/validators.py:1283`).

I concluded that `fault_recovered` failed because it assumes a lost acknowledgement always forces a retry, but here the other two acknowledgements already formed a quorum, so no retry was needed. On the other hand, the `agreement` failure directly shows that one acceptor never learned the committed value.

**Limitation:** this was a single deterministic scenario, so it does not show behavior under other seeds, fault positions, or larger groups.

## Reproduce
    nandatown run consensus --seed 42
    nandatown run experiments/consensus-commit-drop/scenario.yaml --seed 42
    nandatown verify experiments/consensus-commit-drop/evidence/changed-sim-ba2a2a9e8952

Both full run bundles are in `evidence/`, copied unchanged from `runs/`.

## AI Tools and help
I used Claude to help me inspect the consensus code, reason about the retry behavior, interpret the validator results, and drafted this README.
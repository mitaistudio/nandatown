# Does a larger group make consensus harder?

MIT AI Studio Spring 2027 — NANDA Town assessment

## Experiment

I chose the built-in `consensus` Lab scenario at commit `cd58d758b902d5091d131b85603f1787ad692a11`. It begins with one proposer, three acceptors, a retry interval of 1.5 logical seconds, and two explicitly injected dropped prepare acknowledgements.

After an earlier exploratory retry-timer experiment, I decided to investigate group size instead. I returned to the original baseline and changed only the `agents` configuration: 4 total agents (1 proposer, 3 acceptors) to 50 (1 proposer, 49 acceptors). The original three acceptors, seed 42, value v42, retry interval 1.5, two fault rules, and max_time 60 were held fixed. Before the larger run I expected more disagreement and less efficient work as the number of agents increased.

## Evidence

Both runs used NANDA Town 0.2.0, evaluator lab-0.2.6 and the built-in deterministic scripted agents, with no LLM calls.

| Measurement | Baseline | 50 agents |
| --- | ---: | ---: |
| Quorum | 2 | 25 |
| Messages sent | 13 | 147 |
| Messages dropped | 2 | 2 |
| Retry cycles | 1 | 0 |
| Proposer commits | 2.2 s | 0.7 s |
| All acceptors commit | 2.3 s | 0.8 s |
| Acceptors committing v42 | 3/3 | 49/49 |
| Total simulated time | 3.5 s | 2.0 s |
| Evaluator verdict | PASSED | FAILED |

The greater group size increased absolute communication volume but did not increase disagreement: 49/49 acceptors committed the same value, and consensus was reached faster. Event ev-376 in changed-events.jsonl records quorum 25 and commitment at 0.7 s; ev-594 records the last acceptor committing v42 at 0.8 s. The complete traces and reports are included.

## Investigation and limitation

The failed verdict surprised me because the agreement and quorum stages passed. I checked the event counts and then inspected the consensus validator in `src/nandatown/sim/validators.py` (lines 1278–1286): `fault_recovered` requires dropped events, at least one retry, and more prepare messages than acceptors. There are two fixed acknowledgement drops in both runs. With three acceptors only one first-round acknowledgement survives; with 49 acceptors, 47 survive and the proposer needs just 25. The retry condition never occurs, which explains the failed recovery stage, not a failure of agreement. The trace records 147 messages (49 prepares, 49 acknowledgements including two dropped, and 49 commits).

This scenario uses one proposer, a fixed number of losses, constant logical delivery latency and scripted acceptors, so it does not demonstrate scaling under network congestion, competing proposals, or probabilistic loss.

## Reproduce

From the repository root:
```sh
nandatown run consensus --out /tmp/nanda-baseline
nandatown run examples/admissions/taran-rajput-consensus/consensus-50-agents.yaml --out /tmp/nanda-50-agents
```
The two captured result bundles passed `nandatown verify`, including verification of the modified run's FAILED verdict.

## Tool use

I chose the scenario, population size and hypothesis. ChatGPT/Dot set up NANDA Town, ran and verified the experiments, counted events, inspected the validator, and drafted this evidence report. No external model participated in the simulation. I reviewed both original run reports before proceeding with the submission.

# Consensus under Byzantine behavior

## Why I chose this scenario

I chose the built-in `consensus` scenario because I was interested in how resilient collective agent decision-making is when some participants become unreliable.

## Change

I changed exactly one supported setting:

`failures.byzantine_agents: 0.10`

All other settings remained unchanged, including the seed (`42`), 20 agents, 5 rounds, and quorum (`0.667`).

## Hypothesis

Before running the experiment, I expected 10% Byzantine agents to reduce reliability but not stop consensus completely. Since 90% of agents remained non-Byzantine and the quorum threshold was 66.7%, I expected the system to retain enough support to reach agreement, perhaps after more rounds.

## Evidence

Baseline:
- 382 total events
- 171 sends / 171 receives
- 3 proposal rounds observed
- 1 committed round
- Final commit: `13/19`

With 10% Byzantine agents:
- 116 total events
- 38 sends / 38 receives
- Only round 1 was observed
- 0 committed rounds

In round 1, all 19 followers sent votes, but only 17 votes appeared as received by the leader. The missing responses were from `follower-9` and `follower-13`.

## What surprised me and how I investigated it

I expected degradation, not complete loss of progress.

I first compared `nest inspect` output and validator results. I then inspected the trace directly with `grep` to compare follower votes, proposals, and commits.

The baseline progressed through three proposals and committed in round 3. The Byzantine run stopped after round 1 and produced no commit.

This showed me that the quorum percentage alone was not enough to predict resilience. The way the protocol handles missing or unusable responses also matters for liveness.

## Tools and help used

I used the NANDA Town Quickstart and scenario documentation, Terminal commands (`nest run`, `nest inspect`, `grep`), NANDA Town validators, and ChatGPT to understand unfamiliar tooling, interpret outputs, structure the investigation, and document the experiment. I personally ran the scenario, inspected the traces, and made the experimental decisions.

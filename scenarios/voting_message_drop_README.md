# Voting Under Communication Failures

## Research question

How does communication reliability affect collective decision-making among agents?

## Motivation

I chose the voting scenario because it provides a simple model of collective
decision-making. This is relevant to my interest in building a Planning
Intelligence System for municipalities, where different actors and information
sources need to communicate before decisions can be made.

## Hypothesis

I expected that increasing message failures would reduce successful
communication among the proposer, coordinator, and voters, potentially making
it harder for the agents to reach consensus.

## Experiment

I compared two runs:

- **Baseline:** `message_drop = 0.0`
- **Experiment:** `message_drop = 0.20`

All other settings remained unchanged: 20 agents, 1 proposer, 1 coordinator,
18 voters, 5 rounds, threshold 0.5, seed 42, and 10,000 ticks.

## Evidence

| Metric | Baseline | 20% message loss |
|---|---:|---:|
| Total events | 410 | 92 |
| Messages | 370 | 40 |
| Send events | 185 | 26 |
| Receive events | 185 | 14 |
| Dropped events | 0 | 12 |
| Proposer messages sent | 90 | 18 |
| Coordinator messages received | 90 | 6 |

The most surprising result was that total recorded messages fell from 370 to
40. This was much larger than the 20% message-loss setting itself.

This suggests that communication failures can have cascading effects: when an
early interaction fails, subsequent interactions may never occur.

## Relevance to municipal planning

This is relevant to my Planning Intelligence System because municipal
decision-making depends on information arriving from many actors and sources,
including cadastral data, financial data, environmental information, satellite
imagery, surveys, and expert knowledge.

A missing information exchange may therefore affect not only one piece of
information but also downstream analysis and decisions.

## Use of AI

I used AI as a learning assistant to help me understand NANDA Town, configure
the experiment, formulate the hypothesis, interpret the trace results, and
connect the findings to municipal planning.

I independently ran the experiments and inspected the resulting traces.

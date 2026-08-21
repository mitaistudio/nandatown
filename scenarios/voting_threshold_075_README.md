# Voting with a Supermajority Threshold

## Experiment

I explored NANDA Town's built-in `voting` scenario, which uses one proposer, one coordinator, and 18 voters across five rounds.

I changed exactly one setting:

- `task.config.threshold`: `0.5` → `0.75`

I chose the voting threshold because I wanted to test how requiring a supermajority rather than a simple majority affects collective decision-making without changing the agents or introducing communication failures.

## Baseline

With the original `0.5` threshold:

| Round | Yes | No | Support |
|---|---:|---:|---:|
| 1 | 12 | 6 | 66.7% |
| 2 | 11 | 7 | 61.1% |
| 3 | 12 | 6 | 66.7% |
| 4 | 9 | 9 | 50.0% |
| 5 | 15 | 3 | 83.3% |

The baseline reported:

- `success_rate`: 1.0
- `delivery_rate`: 1.0
- `message_count`: 370
- `dropped_count`: 0

## Hypothesis

Increasing the threshold from `0.5` to `0.75` will substantially reduce successful decisions. Based on the baseline vote distributions, I expect rounds 1–4 to fall below the new threshold, while round 5 should still pass. I expect message count and delivery rate to remain unchanged because the intervention changes the decision rule, not communication between agents.

## Results

_To be completed after running the experiment._

## Investigation

_To be completed after comparing the experimental trace with the baseline._

## What I learned

_To be completed._

## Use of AI / Other Help


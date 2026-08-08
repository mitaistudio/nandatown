# NANDA Town Task — John Santa Maria

## What this is

One experiment on the marketplace scenario. I changed one failure
setting, predicted the result, and investigated what actually happened.

## Files in this folder

- my.yaml — the modified scenario
- marketplace.jsonl — baseline trace
- marketplace_byzantine.jsonl — trace with the change
- README.md — this file

## The change

I turned failures.byzantine_agents from 0.0 to 0.10. That makes 10% of
the 100 agents send garbled, useless messages. Everything else is
unchanged, including seed 42. I also renamed the scenario and its output
file so the baseline trace would not be overwritten. That is bookkeeping,
not a second change.

## Why this change

I am building a tool for small corner stores in Mexico. In that market,
unreliable counterparties are normal, not the exception. I wanted to see
if damage from bad agents stays contained to them or spreads to the rest
of the market.

## Hypothesis, written before running

The deal rate would go down. If the damage spreads, it would go down by
more than 10%.

## Results

| Metric | Baseline | Byzantine 10% |
|---|---|---|
| Conversations | 1,000 | 543 |
| Messages | 2,000 | 1,086 |
| Deal rate | 53.2% | 60.8% |
| Completed deals (approx) | 532 | 330 |
| Unique buyer-seller pairs | 467 | 257 |
| Delivery rate | 100% | 100% |

## What surprised me and how I investigated

My prediction missed. The deal rate went up, not down. I did not believe
bad agents were good for the market, so I looked underneath the
percentage. Completed deals actually fell by about 200. Conversations
dropped by almost half. The rate only improved because so much activity
disappeared. The surviving conversations were the clean ones.

Two more things stood out. Delivery stayed at 100% because garbled
messages still arrive, they are just useless. So delivery monitoring
cannot see this failure. And deals plus rejections no longer covered all
conversations. About 1% ended in neither.

The main lesson. A healthy-looking percentage can hide a collapsing
market. Check the volume behind every rate.

## Reproduce it

pip install "nest-core[plugins]"
nest run marketplace
nest run ./my.yaml
nest inspect ./traces/marketplace.jsonl
nest inspect ./traces/marketplace_byzantine.jsonl

Same seed gives identical traces, so these numbers reproduce exactly.

## AI and other help

Claude chat as a guide throughout. I have no coding background. It
explained forks, pull requests, and terminal basics, suggested the
byzantine_agents experiment, checked my YAML edit, and pushed back on my
first reading of the results. I chose the scenario, ran every command
myself, and made the final calls. I also used the official quickstart
and writing-a-scenario docs.

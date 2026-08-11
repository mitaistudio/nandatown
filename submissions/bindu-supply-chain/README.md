\# NANDA Town assessment: supply\_chain under message loss



\*\*Scenario:\*\* `supply\_chain` (built-in) — supplier → manufacturer → distributor → retailer, 4 agents, 3 items/round, 5 rounds, seed 42.



\*\*Change:\*\* `failures.message\_drop` raised from `0.0` (baseline) to `0.2` in

\[`supply\_chain\_message\_drop.yaml`](./supply\_chain\_message\_drop.yaml). Everything

else (agents, layers, task.config, duration, seed) is identical to the

built-in `supply\_chain` scenario so the two runs are directly comparable.



\## Hypothesis



The reference `supply\_chain` agents forward each hop as a single message with

no acknowledgment or retry. I expected that a 20% per-message drop rate would

hurt the 4-hop pipeline more than a single-hop system, because a dropped

`material`, `product`, or `shipment` message has no way to be resent — loss

should compound across hops rather than being capped at 20%.



\## Result



| | baseline (`message\_drop=0.0`) | modified (`message\_drop=0.2`) |

|---|---|---|

| `supply\_chain\_pipeline` validator | PASS — all hops present | PASS — all hops present |

| `supply\_chain\_no\_lost` validator | PASS — 15/15 materials delivered | \*\*FAIL — 12 of 15 materials not delivered\*\* (losses in 4 of 5 rounds) |

| total messages | 120 | 46 |

| supplier → manufacturer → distributor → retailer sends | 15 / 15 / 15 / 15 | 15 / 6 / 5 / 3 |



Reproduce:



```bash

pip install "nest-core\[plugins]"

nest run supply\_chain -o traces/supply\_chain\_baseline.jsonl

nest run supply\_chain\_message\_drop.yaml -o traces/supply\_chain\_dropped.jsonl



python -c "

from pathlib import Path

from nest\_core.validators import validate\_trace

for name in ('supply\_chain\_baseline', 'supply\_chain\_dropped'):

&#x20;   print('--', name)

&#x20;   for r in validate\_trace(Path(f'traces/{name}.jsonl'), 'supply\_chain'):

&#x20;       print(('PASS' if r.passed else 'FAIL'), r.name, '-', r.detail)

"

```



Raw traces for both runs are included as `.jsonl` files in `traces/` in this folder.



\## What surprised me



Naively, if each of the 4 hops independently drops a message 20% of the time,

an item should survive all 4 hops with probability (0.8)^4 ≈ 41%, so I

expected roughly 6 of 15 materials to make it through. Only 3 did (20%).



Reading the raw trace event-by-event (`kind`, `agent`, `to`, `corr`, `msg`)

showed why: the realized drop rate isn't a flat 20% at every hop — it was

60% at the supplier→manufacturer hop, 17% at manufacturer→distributor, 40%

at distributor→retailer, and 0% at retailer→supplier, purely from random

variance with such a small number of messages per hop (15, 6, 5, and 3

respectively). What's structural rather than chance is that there is no

retry: once a message like `material:1:raw-supplier-0-r1-i0` is dropped, it

never reappears later in the trace. Every downstream agent's totals shrink

accordingly (manufacturer 15→6 received, distributor 6→5, retailer 5→3),

and the loss compounds multiplicatively through the chain rather than being

capped at the configured 20%.



I also noticed `supply\_chain\_pipeline` still passes under message loss: it

only checks that whatever \*was\* delivered has a consistent hop history, not

that everything survived. It can't catch this failure mode on its own — you

need `supply\_chain\_no\_lost` (or the raw counts) to see the loss.



\## Tools and help used



Claude (Cowork) as a coding agent: cloned `mitaistudio/nandatown`, read

`docs/quickstart.md` and `docs/writing-a-scenario.md`, set up a Python 3.12

environment with `uv` on Windows, installed `nest-core\[plugins]`, and ran

`nest doctor / run / inspect`. Used a Python script against

`nest\_core.validators.validate\_trace` to compare baseline vs. message\_drop=0.2

traces, and read the raw JSONL trace directly to inspect per-hop send/drop

events rather than relying on the summary alone. No custom agent code was

needed since this was a config-only change (failures.message\_drop) using the

built-in supply\_chain scenario.



\## What I'd build next



A retry/backoff middleware for the comms layer that resends a dropped

message up to N times before giving up, plus a validator that reports

per-hop loss attribution (which hop lost how many items) instead of only a

pass/fail count. This directly targets what I found: the pipeline has no

self-healing under message\_drop, and the existing validators don't localize

where in the chain loss occurs, so a contributor tuning failure-tolerance

has to grep raw traces by hand instead of reading a metric.


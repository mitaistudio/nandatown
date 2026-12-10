# `supply_chain` × `message_drop`: one knob, three hops, and a validator that does not notice

**Scenario:** `supply_chain` (built-in)
**Setting changed:** `failures.message_drop`, `0.0` → `0.05` — exactly one line

```console
$ diff scenarios/supply_chain.yaml scenarios/supply_chain_message_drop.yaml
43c43
<   message_drop: 0.0
---
>   message_drop: 0.05
```

---

## Why this scenario and this knob

I work in textile manufacturing. A four-stage chain in which every stage waits
on the one before it is the system I sit inside every day, and the failure I
actually see is not a crash — it is a hand-off that quietly does not arrive and
that nobody notices until the end of the line. `failures.message_drop` is the
one supported knob that models exactly that.

## Hypothesis, written before the run

Each material crosses four messages: supplier → manufacturer → distributor →
retailer → supplier. Nothing in the reference stack retries. So survival should
compound as `0.95^4 ≈ 81.5%` — about 12 of 15 materials delivered. I expected
`supply_chain_no_lost` to fail and `supply_chain_pipeline` to keep passing.

## What happened

| | baseline (`0.0`) | changed (`0.05`) |
|---|---|---|
| events | 128 | 112 |
| sends | 60 | 52 |
| receives | 60 | 47 |
| dropped | 0 | 5 |
| `supply_chain_pipeline` | PASS | **PASS** |
| `supply_chain_no_lost` | PASS — 15/15 delivered | **FAIL — 5 of 15 not delivered** |

Per hop, at seed 42:

| hop | sent | arrived | dropped |
|---|---|---|---|
| supplier → manufacturer | 15 | 14 | 1 |
| manufacturer → distributor | 14 | 13 | 1 |
| distributor → retailer | 13 | 10 | 3 |

Two things stand out. Delivery was 10/15 = 66.7%, well below my predicted
81.5%. And total sends fell from 60 to 52 — a material dropped at the first hop
also erases the sends it would have caused downstream. Dropped messages (5)
equals lost materials (5) exactly: there is no retry anywhere in this stack, so
one lost message is one lost order.

The run is deterministic: re-running the same file produced a byte-identical
trace (`cmp` clean).

## What surprised me, and what I did about it

**1. The observed drop rate looked wrong — it was not.** Five drops out of 52
sends is 9.6%, not 5%. Before concluding the knob was miscalibrated I looked at
the sample size: n = 52. `sweep.py` re-runs the same scenario across seeds 1–100
and pools the counts: **302 dropped / 5588 sends = 5.40%**, against a configured
5.00% (expected 279, σ ≈ 16). The knob is fine. A single 15-material run is far
too small to read a rate off it. Seed 42 turned out to be the **worst of the 100
runs**; I had come close to drawing a mechanism conclusion from a tail draw.

**2. My hop count was wrong — this one was a real error.** Across 100 seeds,
delivery averaged **1295/1500 = 86.3%**. `0.95^3 = 85.7%` fits that; my
`0.95^4 = 81.5%` does not. Reading the validator explains why:
`validate_supply_chain_no_lost` counts `send` events whose body begins with
`delivered:`, and the retailer emits that *after receiving* from the
distributor. The fourth message, retailer → supplier, can drop without changing
the count. Only three hops are on the critical path. I had counted the messages
in the diagram instead of asking which messages the metric actually depends on.

**3. The structural validator is blind to volume.** `supply_chain_pipeline`
PASSED while a third of the materials were lost. Its docstring says why:
*"Every **delivered** product traces back through all 4 hops."* It checks the
shape of what survived and is silent about what did not — survivorship bias
written into a check. A run can be structurally perfect and still lose a third
of its orders. If I were adding one thing to this scenario, it would be a
validator that asserts a *delivery ratio*, not just hop structure.

One more number worth stating plainly: at 5% per-hop loss with no retries, only
**6 of 100 seeds** delivered all 15 materials. The reliability of a serial chain
is not the reliability of its links.

## Reproduce

```bash
pip install "nest-core[plugins]"

# baseline
nest run supply_chain -o ./traces/baseline.jsonl
nest inspect ./traces/baseline.jsonl

# one setting changed
nest run ./scenarios/supply_chain_message_drop.yaml -o ./traces/drop.jsonl
nest inspect ./traces/drop.jsonl

# validators, either trace
python -c "
from pathlib import Path
from nest_core.validators import validate_trace
for r in validate_trace(Path('traces/drop.jsonl'), 'supply_chain'):
    print(('PASS' if r.passed else 'FAIL'), r.name, '-', r.detail)
"

# the 100-seed investigation behind surprises 1 and 2
python docs/submissions/supply-chain-message-drop/sweep.py
```

`sweep.py` varies `seed` only — that is an investigation tool, not part of the
experiment. The experiment itself changes one setting and nothing else.

## Tools and help

Claude Code (Opus) as a coding agent throughout: running the CLI, writing
`sweep.py`, and reading `nest_core.validators` source when the numbers did not
match the hypothesis. The repo's own `docs/quickstart.md` and
`docs/writing-a-scenario.md` for the scenario schema and the `failures` block.
No other tutorials, templates, or human help. The hypothesis, the decision to
sweep seeds rather than accept the first result, and the three conclusions are
mine; the agent was fastest at the parts that were mechanical.

# Supply chain with one lossy link

MIT AI Studio assessment. I ran the built-in `supply_chain` scenario, changed
exactly one setting, and compared the traces.

**The change:** `failures.message_drop`, `0.0` to `0.05`.

[`scenarios/supply_chain_drop.yaml`](../../scenarios/supply_chain_drop.yaml) is a
copy of `scenarios/supply_chain.yaml` with that one line different. `name` and
`output.trace` also change so the two runs write separate traces. Seed, agent
count, all 12 layers, `task.config` and `duration` are identical.

## Why that knob

`supply_chain` is a straight line. The supplier sends `material` to the
manufacturer, the manufacturer sends `product` to the distributor, the
distributor sends `shipment` to the retailer, and the retailer sends
`delivered` back to the supplier. Four hops. Reading
`nest_core/scenarios_builtin/supply_chain.py`, every stage is a pure
`on_message` forwarder: no acks, no timeouts, no retries, no state that would
let anyone notice a message never arrived.

So this is the one failure knob whose effect should multiply rather than add.
In `marketplace` a dropped message costs one buyer/seller pair and the rest of
the market carries on. Here it kills the whole order at whatever hop it dies,
and nobody finds out.

## Hypothesis, written before running it

With 15 orders and independent per hop drops at rate `p`:

* an order reaches the retailer with probability `(1-p)^3`, so about 86% at
  `p = 0.05`,
* the supplier learns about it with probability `(1-p)^4`, about 81%, since the
  confirmation hop can die too,
* meanwhile the metric the scenario actually asks for, `success_rate`, is
  `receives / sends` in `nest_core/metrics.py`. That is a per hop number. It
  should still read around 0.95 and hide most of the damage.

In short: a 5% link should cost roughly 15 to 20% of the orders, and the
headline metric should not show it.

## What happened

Baseline, `nest run supply_chain`, seed 42:

```
Total events:       128
Messages:           120
receive                  60
send                     60

PASS supply_chain_pipeline - all hops present
PASS supply_chain_no_lost  - 15/15 materials delivered
```

delivery_rate 60/60 = 1.0000.

With `message_drop: 0.05`, same seed:

```
send 52, receive 47, dropped 5

PASS supply_chain_pipeline - all hops present
FAIL supply_chain_no_lost  - 5 of 15 materials not delivered
     (round 1: 1 of 3; round 3: 1 of 3; round 4: 1 of 3; round 5: 2 of 3)
```

delivery_rate 47/52 = 0.9038.

The funnel in the trace shows the compounding directly:

| hop | sends |
|---|---|
| `material:` | 15 |
| `product:` | 14 |
| `shipment:` | 13 |
| `delivered:` | 10 |

Five messages died, one at the first hop, one at the second, three at the
third. 10 of 15 orders completed. A 5% link cost 33% of the work, and the
metric named `success_rate` reported 0.90.

Worth noting which validator caught it. `supply_chain_pipeline` still passed,
because it only asks whether each delivery has a matching material, product
and shipment behind it. Everything that arrived was well formed. Only
`supply_chain_no_lost`, which counts sent against delivered per round, saw the
loss. A validator that checks the shape of what arrived cannot tell you about
what never did.

## The part that did not match, and what I did about it

10 of 15 is 67%, not the 86% I predicted. That is a big enough miss that I did
not want to write it off as luck.

First I checked whether the drops were somehow correlated instead of
independent. In `nest_core/sim/simulator.py`, `_should_drop` samples a
dedicated `_failure_rng` once per delivery event, seeded separately from the
per agent RNGs. That is the reason the docs can claim agents stay deterministic
when you toggle failures on and off, and it means the four hops of one order
really are four independent coin flips. The mechanism looked right.

So I tested the distribution instead of arguing about one draw.
[`sweep.py`](sweep.py) drives `ScenarioRunner` directly over 200 seeds at each
drop rate ([full output](evidence/sweep-200-seeds.txt)):

```
=== message_drop = 0.05, 200 seeds ===
  realized drop rate:  588/11152 = 0.0527
  funnel:              material 3000 -> product 2863 -> shipment 2708 -> delivered 2581 -> confirmed 2412
  reached retailer:    mean 0.8603 sd 0.0853, analytic (1-p)^3 = 0.8574
  confirmed@supplier:  mean 0.8040 sd 0.1012, analytic (1-p)^4 = 0.8145
  runs losing nothing: 11/200
```

Both predictions land inside noise. Seed 42 is a 1.4 sigma unlucky draw, not a
bug, and I would have drawn the wrong conclusion from it on its own.

The number I did not predict is the last line. Only 11 of 200 seeds finished
with every order intact. At a 5% link, a clean four hop run is the exception,
not the normal case with occasional bad days. That is the result I actually
take away from this: on a serial chain with no recovery, "mostly reliable
links" and "mostly reliable pipeline" are not the same claim, and the gap grows
with every hop you add.

## Reproduce

```bash
uv sync
uv run nest doctor

uv run nest run supply_chain
uv run nest run scenarios/supply_chain_drop.yaml

uv run nest inspect ./traces/supply_chain.jsonl
uv run nest inspect ./traces/supply_chain_drop.jsonl

uv run python -c "
from pathlib import Path
from nest_core.validators import validate_trace
for r in validate_trace(Path('traces/supply_chain_drop.jsonl'), 'supply_chain'):
    print(('PASS' if r.passed else 'FAIL'), r.name, '-', r.detail)
"

uv run python experiments/supply-chain-message-drop/sweep.py --seeds 200
```

`evidence/` holds both seed 42 traces, the validator output, and the sweep run
so the numbers above can be checked without rerunning anything.

## Limits

One scenario, 15 orders per run, one drop rate. The sweep says the mean is
where the arithmetic says it should be, which is a check on my reasoning about
this simulator, not a finding about real supply chains. The scenario has no
retry or ack logic at all, so this measures a pipeline with no recovery. Adding
one would be the obvious next experiment, and the interesting question is
whether it fixes the 20% or just moves it into latency.

## Files

| path | what |
|---|---|
| [`scenarios/supply_chain_drop.yaml`](../../scenarios/supply_chain_drop.yaml) | the scenario, one line different from `supply_chain.yaml` |
| [`sweep.py`](sweep.py) | 200 seed sweep over both drop rates |
| [`evidence/baseline-seed42.jsonl`](evidence/baseline-seed42.jsonl) | baseline trace |
| [`evidence/drop05-seed42.jsonl`](evidence/drop05-seed42.jsonl) | trace with drops |
| [`evidence/validators.txt`](evidence/validators.txt) | validator output for both |
| [`evidence/sweep-200-seeds.txt`](evidence/sweep-200-seeds.txt) | sweep output |

`sweep.py` passes `ruff check`, `ruff format --check` and `pyright` per
`CONTRIBUTING.md`. Nothing outside this directory and the one new scenario file
is touched.

## Tools

Claude Code (Opus 5) against a local clone, running `uv sync`, `nest doctor`,
`nest run`, `nest inspect`, and the sweep. The approach that mattered was
reading the source before trusting the metric: `supply_chain.py` to see there
was no retry path, `metrics.py` to find that `success_rate` is per hop,
`validators.py` to see which invariant would actually catch a loss, and
`simulator.py` to check the drop RNG when the first result disagreed with my
prediction. Docs used: `docs/quickstart.md`, `docs/writing-a-scenario.md`,
`CONTRIBUTING.md`. I picked the scenario and the knob, wrote the hypothesis
before the run, and decided to sweep seeds when the single run missed.

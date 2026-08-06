# Supply chain under a network partition

**Author:** Gonzalo Rodriguez (`GonzaloRM1`)

**Scenario:** `supply_chain` (4 agents: supplier → manufacturer → distributor → retailer)

**Setting changed:** `failures.network_partition.groups` — added, splitting the four
agents into `[supplier-0, manufacturer-0]` and `[distributor-0, retailer-0]`.
That is the only functional change; see the diff note at the bottom.

## Why this choice

I picked `supply_chain` because supply chains are an area I'm actively
interested in, and I wanted to spend the experiment on a system whose failure
modes I'd recognise rather than on whichever scenario was most convenient.

That interest also shaped the setting I changed. Real supply chains rarely fail
by losing a few percent of messages at random; they fail when a link goes down
and one stage is cut off from the next — a closed border, a port strike, a
supplier that stops answering. `network_partition` is the setting that models
that, and it's deterministic: it removes a specific edge every time instead of
sprinkling random loss. So anything surprising in the result would trace back to
one known cause.

It's also the opposite shape from where the other assessment PRs have looked.
They probe probabilistic damage (`message_drop`, `byzantine_agents`) on
scenarios with wide redundancy — `marketplace` has 50 buyers and 50 sellers, and
a 5% loss there is absorbed; PR #3 found `deal_rate` actually *rose* under drop.
`supply_chain` has four agents, no redundancy, and every hop load-bearing.

## Hypothesis (written before running)

Severing manufacturer → distributor kills the chain at its midpoint. I predicted:

1. `delivery_rate` drops sharply and `dropped_count` becomes non-zero.
2. `distributor-0` and `retailer-0` go silent — they can't forward what never arrived.
3. **Both** validators fail, because zero goods reach the retailer. A validator
   named `supply_chain_pipeline` on a completely severed pipeline should fail.

Predictions 1 and 2 held. **Prediction 3 was wrong**, and that turned out to be
the interesting part.

## Evidence

| | baseline | partitioned |
|---|---|---|
| total events | 128 | 68 |
| `message_count` | 120 | 45 |
| `delivery_rate` | 1.0000 | 0.5000 |
| `dropped_count` | 0 | 15 |
| `unique_pairs` | 4 | 2 |
| `supplier-0` | sent 15, recv 15 | sent 15, recv 0 |
| `manufacturer-0` | sent 15, recv 15 | sent 15, recv 15 |
| `distributor-0` | sent 15, recv 15 | **sent 0, recv 0** |
| `retailer-0` | sent 15, recv 15 | **sent 0, recv 0** |
| `supply_chain_no_lost` | PASS (15/15 delivered) | FAIL (15 sent, **0 delivered**) |
| `supply_chain_pipeline` | PASS | **PASS** ← unexpected |

The chain is as broken as it can be: half the agents never sent a single
message and not one material reached the retailer. `supply_chain_pipeline`
still reports **"all hops present."**

## Investigation

**First, I checked it wasn't an artifact of my own setup.** `supply_chain_no_lost`
does fail on the same trace, so the trace is being read and the run really is
broken. The disagreement is between the two validators, not between me and the tool.

**Then I read the validator** (`packages/.../validators.py`,
`validate_supply_chain_pipeline`). Its structure:

```python
deliveries: set[tuple[str, str]] = set()
...             # populated only from messages starting with "delivered:"
missing: list[str] = []
for rnd, product in sorted(deliveries):
    if rnd not in material_rounds:  missing.append(...)
    ...
if missing:  return [ValidationResult(..., False, ...)]
return [ValidationResult("supply_chain_pipeline", True, "all hops present")]
```

The check is *conditional on deliveries existing*. It verifies that every
delivery traces back through material → product → shipment. It never verifies
that any delivery happened. With the chain cut, `deliveries` is empty, the loop
body never executes, `missing` stays empty, and the function falls through to
the unconditional `True`.

This is a vacuous truth, and it is monotone in the wrong direction — **the more
of the pipeline you destroy, the more likely this validator is to pass.** At
total severance it cannot fail. My run is the degenerate case that makes the
gap visible.

Worth being precise about scope: the validator is not wrong about what it
measures. It is a *provenance* check — "nothing was delivered that wasn't
properly made" — and that statement is genuinely true of my trace. The bug is
that its name, its docstring ("Every delivered product traces back through all
4 hops"), and its PASS/`all hops present` output all read as a *liveness*
guarantee. A reader seeing PASS concludes the pipeline worked. Only the
companion `supply_chain_no_lost` is actually load-bearing here.

A one-line guard would close it, e.g. failing when `deliveries` is empty but
`material_rounds` is not.

**One secondary detail I got wrong at first.** I assumed the topology was a
line, so a single cut. It's a ring — `unique_pairs` is 4 across 4 agents, and
in the baseline `supplier-0` has `recv=15`, meaning the retailer closes the
loop back to the supplier. My grouping therefore cuts *two* edges
(manufacturer→distributor and retailer→supplier). Only the first is ever
exercised, because the chain dies there and the retailer never sends: 30 sends
attempted, 15 delivered, 15 dropped, hence `delivery_rate` of exactly 0.5000.

## Reproducing this

From the repository root, with `pip install "nest-core[plugins]"` done:

```bash
nest run ./assessment/scenarios/supply_chain.yaml
nest run ./assessment/scenarios/supply_chain_partition.yaml

nest report assessment/assessment_traces/supply_chain.jsonl
nest report assessment/assessment_traces/supply_chain_partition.jsonl
```

To reproduce the validator disagreement, which is the actual finding:

```bash
python -c "
from pathlib import Path
from nest_core.validators import validate_trace
for t in ['supply_chain', 'supply_chain_partition']:
    print(t)
    for r in validate_trace(Path(f'assessment/assessment_traces/{t}.jsonl'), 'supply_chain'):
        print('  ', 'PASS' if r.passed else 'FAIL', r.name, '-', r.detail)
"
```

Expected: `supply_chain_pipeline` PASSes on both; `supply_chain_no_lost` passes
on the baseline and fails on the partitioned run with `15 materials sent but 0
delivered`. Runs are seeded (`seed: 42`) and deterministic.

## Use of AI and other help

I worked with Claude Code (Claude Opus) on this. The division of labour:

**Directed by me.** Choosing `supply_chain`, for the domain reason above, and
choosing to model a link failure rather than random loss. The initial hypothesis
— which turned out to be wrong in the interesting way. And the call, once the
metrics were in, not to stop at the comparison table: `supply_chain_pipeline`
returning PASS looked wrong to me, and chasing that instead of writing up the
deltas is what produced the actual finding. I verified every number in the table
against the tool output myself; nothing here is quoted from memory or estimate.

**Executed by Claude.** Running the scenarios, generating the traces and
reports, assembling the comparison table, retrieving
`validate_supply_chain_pipeline` from the installed package once I wanted to see
why it passed, and drafting this README from the findings.

**Where it went wrong, on both sides.** I expected both validators to fail.
Claude, during scouting, predicted the opposite failure mode — that the severed
pipeline would keep shipping phantom goods, with `distributor-0` sending without
receiving. The per-agent counts falsified both of us at once (`sent=0, recv=0`),
and that contradiction is what pointed at the real question: not *did the chain
break*, but *why did a validator say it hadn't*. Neither of us would have found
it from the metrics alone.

I did not use an LLM inside the scenario; `brain: state-machine` is unchanged
from the built-in.

## Files

```
assessment/
  README_assessment.md                        this file
  scenarios/supply_chain.yaml                 baseline (built-in, output path retargeted)
  scenarios/supply_chain_partition.yaml       baseline + network_partition
  assessment_traces/supply_chain.jsonl        baseline trace
  assessment_traces/supply_chain_partition.jsonl
  reports/report_baseline.html                nest report -o
  reports/report_partition.html
```

`diff` between the two scenario files shows exactly three hunks: the `name` and
`description` strings, the `output.trace` path, and the five-line
`network_partition` block. Only the last changes behaviour.

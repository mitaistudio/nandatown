# Supply chain under a network partition

**Author:** Gonzalo Rodriguez (`GonzaloRM1`)

**Scenario:** `supply_chain` (supplier → manufacturer → distributor → retailer)

**Setting changed:** `failures.network_partition.groups` — added, splitting the
four agents into `[supplier-0, manufacturer-0]` and `[distributor-0, retailer-0]`.

## Why this choice

Supply chains are an area I'm interested in, so I wanted a system whose failure
modes I'd recognise. That shaped the setting too: real chains rarely fail by
losing a few percent of messages at random — they fail when a link goes down and
one stage is cut off from the next. `network_partition` models that, and it
removes a specific edge every run instead of sprinkling random loss, so any
surprise traces back to one known cause.

It's also the opposite shape from the other assessment PRs, which probe random
damage on redundant scenarios — `marketplace` has 50 buyers and 50 sellers, so a
5% loss is absorbed. `supply_chain` has four agents and every hop load-bearing.

## Hypothesis (written before running)

Cutting manufacturer → distributor kills the chain at its midpoint:
`delivery_rate` falls, `distributor-0` and `retailer-0` go silent, and **both**
validators fail, since zero goods reach the retailer.

The first two held. The third was wrong, and that was the finding.

## Evidence

| | baseline | partitioned |
|---|---|---|
| `message_count` | 120 | 45 |
| `delivery_rate` | 1.0000 | 0.5000 |
| `dropped_count` | 0 | 15 |
| `unique_pairs` | 4 | 2 |
| `distributor-0` | sent 15, recv 15 | **sent 0, recv 0** |
| `retailer-0` | sent 15, recv 15 | **sent 0, recv 0** |
| `supply_chain_no_lost` | PASS (15/15) | FAIL (15 sent, **0 delivered**) |
| `supply_chain_pipeline` | PASS | **PASS** ← unexpected |

Half the agents never send a message, nothing reaches the retailer, and
`supply_chain_pipeline` still reports **"all hops present."**

## Investigation

`supply_chain_no_lost` fails on the same trace, so the run really is broken. The
disagreement is between the two validators, not between me and the tool.

Reading `validate_supply_chain_pipeline`:

```python
missing: list[str] = []
for rnd, product in sorted(deliveries):   # populated only from "delivered:" messages
    if rnd not in material_rounds:  missing.append(...)
if missing:  return [ValidationResult(..., False, ...)]
return [ValidationResult("supply_chain_pipeline", True, "all hops present")]
```

Every problem is recorded *inside* the loop. Cut the chain and `deliveries` is
empty, so the loop never runs, `missing` stays empty, and the function falls
through to the unconditional `True`. It's a vacuous truth, monotone in the wrong
direction: **the more of the pipeline you destroy, the more certainly this
validator passes.** At total severance it cannot fail.

It isn't miscomputing. It's a provenance check — "nothing was delivered that
wasn't properly made" — named and reported like a liveness check, so a PASS
reads as "the pipeline worked." Failing when `deliveries` is empty but
`material_rounds` is not would close the gap.

One detail I had wrong: the topology is a ring, not a line (`supplier-0` shows
`recv=15` in the baseline), so my grouping cuts two edges. Only
manufacturer→distributor is ever exercised, because the chain dies there — 30
sends attempted, 15 delivered, 15 dropped, hence exactly 0.5000.

## Reproducing

```bash
nest run ./assessment/scenarios/supply_chain.yaml
nest run ./assessment/scenarios/supply_chain_partition.yaml
nest report assessment/assessment_traces/supply_chain_partition.jsonl

python -c "
from pathlib import Path
from nest_core.validators import validate_trace
for t in ['supply_chain', 'supply_chain_partition']:
    print(t)
    for r in validate_trace(Path(f'assessment/assessment_traces/{t}.jsonl'), 'supply_chain'):
        print('  ', 'PASS' if r.passed else 'FAIL', r.name, '-', r.detail)
"
```

Runs are seeded (`seed: 42`) and deterministic.

## Use of AI

**Mine:** the scenario, the choice to model a link failure rather than random
loss, the hypothesis, and the decision to chase the unexpected PASS instead of
writing up the metric deltas. I checked every number above against tool output.

**Claude Code (Opus):** running the scenarios, generating traces and reports,
retrieving the validator source once I wanted to know why it passed, drafting
this README.

We both guessed wrong first — I expected both validators to fail, it expected
the severed pipeline to keep shipping phantom goods — and the per-agent counts
(`sent=0, recv=0`) falsified both at once. No LLM inside the scenario;
`brain: state-machine` is unchanged from the built-in.

## Files

```
assessment/
  scenarios/supply_chain.yaml                     baseline
  scenarios/supply_chain_partition.yaml           baseline + network_partition
  assessment_traces/*.jsonl                       raw traces for both runs
  reports/report_baseline.html, report_partition.html
```

`diff` between the two scenario files shows three hunks: the `name`/`description`
strings, the five-line `network_partition` block, and the `output.trace` path.
Only the middle one changes behaviour.

# Supply chain at 100x workload: linear scaling, a frozen clock, and an event budget the validators sleep through

**Scenario:** `supply_chain` (built-in) · **Setting changed:** `task.config.items_per_round` 3 → 30 → 300 (one variable, swept) · **Everything else identical** (seed 42, 4 agents, 5 rounds, `duration: "ticks: 10000"`).

## The change

```diff
 task:
   type: supply_chain
   config:
-    items_per_round: 3
+    items_per_round: 300   # also ran 30 as a linearity midpoint
     rounds: 5
```

## Hypothesis (written before running)

> In the supply-chain game we turn items from 3 per round to 30, then 300 — same 4 workers,
> same rules, same time budget. I expect message traffic to grow roughly linearly (~10x, ~100x),
> and I expect the pipeline to show strain somewhere — latency, completion, or truncation by the
> fixed 10,000-tick budget. If instead it scales perfectly with zero latency, that itself is the
> finding: the default transport is idealized, and this test measures protocol correctness under
> volume, not capacity.

## What happened

| | baseline (3) | 30 | 300 | probe: 600 |
|---|---|---|---|---|
| items total | 15 | 150 | 1,500 | 3,000 |
| messages sent | 60 | 600 | 6,000 | 12,000 |
| messages received | 60 | 600 | 6,000 | **9,996** |
| per-agent balance | 15/15 all | 150/150 all | 1,500/1,500 all | supplier recv **996**, others 3,000 |
| duration (simulated) | 0.0 | 0.0 | 0.0 | 0.0 |
| `success_rate` | 1.0 | 1.0 | 1.0 | 0.833 |
| `dropped_count` | 0 | 0 | 0 | **0** |
| validators (`supply_chain_pipeline`, `supply_chain_no_lost`) | pass | pass | pass | **pass** — "3000/3000 materials delivered" |

At 30 and 300 the scaling is *perfectly* linear — exactly 10x and 100x the baseline's 60
messages, every agent balanced, zero simulated time, run completing in under a second of wall
clock. The strain half of the hypothesis was falsified. The 600 column is a follow-up probe of
the same variable, explained below.

## Where it differed from the hypothesis, and the investigation

**1. Why zero strain? Because the clock never moves.** Every one of the 12,008 trace events at
300 items/round carries timestamp `0.0`. The reference in-memory transport delivers into the
recipient's queue at the current logical instant, and no handler in this scenario ever schedules
a delay — so simulated time cannot advance. `mean_latency` and `duration` are structurally zero
here; they are instruments that *cannot* register load in this scenario, no matter how much work
flows through it.

**2. So what is a "tick"?** Not a unit of time. In
`packages/nest-core/nest_core/sim/simulator.py` the run loop is
`while self._queue and self._tick_count < max_ticks` — one tick is consumed per *processed
event*. The scenario file's `duration: "ticks: 10000"` reads like a simulated-time limit but is
actually an event-processing budget. That predicted a cliff: 300 items/round consumed
~6,004 ticks of the 10,000 — the ceiling existed, we just hadn't reached it.

**3. Probing the cliff (same variable, 600 items/round).** Forecast: 3,000 items × 4 hops =
12,000 deliveries > 10,000 budget → truncation. Result, with surgical arithmetic: 9,996 events
processed (10,000 minus 4 agent starts). The scheduler runs the pipeline *breadth-first* — all
items complete hop 1, then all hop 2, then all hop 3 (9,000 events + 4 starts) — leaving budget
for only **996 of the 3,000 final confirmations** back to the supplier. Exactly matching the
trace: `supplier-0 recv=996`. Every item physically reached the retailer, but the supplier never
learned the fate of 2,004 of them. Under budget truncation, the acknowledgment layer dies first,
because it is always last.

**4. Do the instruments admit it?** Mixed, and instructive:
- `success_rate` / `delivery_rate` drop to 0.833 — the only honest signals.
- `dropped_count` stays **0** — nothing was "dropped"; the run simply stopped. The failure is
  misattributed to nowhere.
- `duration` and `mean_latency` stay 0 — blind, as established above.
- Both supply-chain validators **pass**, reporting "3000/3000 materials delivered".
  `validate_supply_chain_no_lost` (`packages/nest-core/nest_core/validators.py`) counts only
  `send` events — a confirmation *sent* counts as a delivery, whether or not it was ever
  received. The official correctness checks certify a run in which one-sixth of all messages
  were never delivered.
- Nothing anywhere reports "event budget exhausted."

## Takeaway

Scaling this 4-stage agent pipeline 100x proved the protocol stays *correct* under volume, but
the experiment says nothing about *capacity* — there is no queueing, latency, or contention to
fail in the idealized transport. The real limit turned out to be an unadvertised one (an event
budget masquerading as a time limit), and when it bites, it silently eats the acknowledgment
layer while validators that count sends-not-receipts keep reporting success. In real agentic
workflows — especially pipelines driving external tools — "all steps executed" and "the
orchestrator knows they executed" are different claims, and instruments must be pointed at the
second one.

## Reproduce

Runs are seed-deterministic (`seed: 42`): you will get byte-identical traces and these exact
numbers.

```bash
pip install "nest-core[plugins]"          # Python 3.12+
nest run supply_chain                     # baseline: 60 msgs, success 1.0
nest run examples/supply-chain-items-per-round/scenario_items30.yaml    # 600 msgs, linear
nest run examples/supply-chain-items-per-round/scenario_items300.yaml   # 6000 msgs, linear
nest run examples/supply-chain-items-per-round/probe600.yaml            # the cliff
nest inspect traces/supply_chain_items600.jsonl                         # supplier recv=996
nest report  traces/supply_chain_items600.jsonl -o report.html          # success 0.833, dropped 0
python -c "from nest_core.validators import validate_trace; from pathlib import Path; \
print(*validate_trace(Path('traces/supply_chain_items600.jsonl'), 'supply_chain'), sep='\n')"
```

Small traces (`traces/`) are committed for the baseline and 30x runs; the 300 and 600 traces
(1.7 MB / 3.1 MB) are omitted and regenerate identically with the commands above.

## AI and other help (disclosure)

- **Claude Code** set up the environment, ran all simulations, dug through the engine source
  during the investigation, and drafted this README under my direction; I reviewed and approved
  the experiment design at each step.
- **ChatGPT** helped me compare candidate experiments and pointed me to `items_per_round` after
  I had surveyed which settings existing PRs had already covered.
- The scenario choice and the hypothesis above are mine and were recorded before the modified
  scenarios were run. I also reran the scenarios myself and verified the numbers match
  (seed-deterministic).
- No other libraries, templates, or human help.

# NANDA Town — Supply-Chain Message-Drop Experiment

## Environment
- Python 3.12.10; `nest-core 0.1.4` with `[plugins]`; `nest doctor` → 7/7 checks passed.
- Scenario: `supply_chain_drop10.yaml`, a copy of the built-in `supply_chain` (via `nest scenarios cp`)
  with a single field changed.

## Experiment
One setting changed: `failures.message_drop` `0.0` → `0.10`. Seed 42 and everything else
(rounds 5, items_per_round 3, 4 agents, 10000 ticks) unchanged. Baseline and drop run were each
executed once with `nest run`; traces inspected with `nest inspect` / `nest report` and checked
with the built-in `supply_chain` validators.

### Hypothesis (recorded before the run — unchanged)
I chose a 10% message-drop rate because I wanted to see how a modest communication failure
affects a multi-step agent system. My hypothesis is that the effect on the overall supply chain
will be greater than 10%, because successful completion depends on several agents communicating
in sequence. A single lost message may interrupt later steps in the chain.

### Raw results (seed 42, single run)
| Metric | Baseline (0%) | 10% drop | Change |
|---|---|---|---|
| success_rate / delivery_rate | 1.00 | 0.80 | -20% |
| message_count | 120 | 81 | -39 |
| dropped_count | 0 | 9 | +9 |
| sends / receives | 60 / 60 | 45 / 36 | -15 / -24 |
| agent_count / unique_pairs | 4 / 4 | 4 / 4 | same |

The 9 drops were spread across every hop: 3 material (supplier→mfr), 2 product (mfr→dist),
2 shipment (dist→retailer), 2 delivered-ack (retailer→supplier).

### What `delivery_rate` actually means (correction)
An earlier draft read the 0.80 delivery_rate as ~2× system-level amplification. That was wrong.
Inspecting `nest_core/metrics.py` (lines 57-80) shows `delivery_rate = receives / sends`, and
`success_rate` is an alias for the same function — a per-message ratio, **not** end-to-end
completion. So 0.80 = 36/45: 9 of 45 transmitted messages were dropped in this single seeded run.
`message_drop=0.10` is a per-message probability (~4.5 drops expected over 45 sends); seed 42
happened to drop 9 (~20% empirical). Because delivery_rate is linear in drops, it cannot amplify —
0.80 is not evidence of chain amplification.

### End-to-end evidence (the real finding)
The pipeline is a strict 1-to-1 relay — each received message triggers exactly one downstream send:
`supplier —material→ manufacturer —product→ distributor —shipment→ retailer —delivered(ack)→ supplier`.
Tracing all 15 items (5 rounds × 3) by their `good-manufacturer-0-N` id:
- **8 of 15 items reached the retailer** (shipment received) = 53%.
- **6 of 15 items completed the full acknowledgment loop** back to the supplier = 40%.

Damage is position-dependent: an early **material** drop kills the product, shipment, and ack that
would have followed (3 downstream messages), while a late **ack** drop kills nothing downstream —
the goods already reached the retailer and only the closing confirmation was lost. This
position-dependent cascade, not the delivery_rate number, is what supports the hypothesis.

### Built-in validators (`validate_trace(..., "supply_chain")`)
| Validator | Baseline | 10% drop |
|---|---|---|
| `supply_chain_pipeline` | PASS — all hops present | **PASS — all hops present** |
| `supply_chain_no_lost` | PASS — 15/15 delivered | **FAIL — 7 of 15 not delivered** |

Two points reinforce the analysis: (1) `pipeline` still passes under drops, meaning every item that
*was* delivered traces back through all four hops — drops truncate the chain cleanly rather than
producing corrupted or orphaned deliveries. (2) `no_lost` reports the loss per origin round:
**round 4 lost all 3 items** while rounds 1/2/3/5 lost 1 each. Round 4's three items each failed at a
*different* hop (material drop, product drop, shipment drop) — a compact illustration of how drops at
any stage remove an item from the final tally.

### The 9 drops traced (line numbers in `supply_chain_drop10.jsonl`)
| # | line | dropped msg | hop | downstream sends killed | reached retailer? |
|---|------|-------------|-----|--------------------------|-------------------|
| 1 | 34 | material r3-i1 | supplier→mfr | 3 | NO — never manufactured |
| 2 | 41 | material r4-i2 | supplier→mfr | 3 | NO — never manufactured |
| 3 | 44 | material r5-i1 | supplier→mfr | 3 | NO — never manufactured |
| 4 | 51 | product good-3 | mfr→dist | 2 | NO — never shipped |
| 5 | 64 | product good-10 | mfr→dist | 2 | NO — never shipped |
| 6 | 73 | shipment good-4 | dist→retailer | 1 | NO — lost in transit |
| 7 | 82 | shipment good-9 | dist→retailer | 1 | NO — lost in transit |
| 8 | 87 | delivered good-1 | retailer→supplier | 0 | YES — only ack lost |
| 9 | 90 | delivered good-6 | retailer→supplier | 0 | YES — only ack lost |

Drops #1-#7 each caused a real failed delivery (item never reached the retailer); #8-#9 did not
(goods arrived; only the acknowledgment to the supplier was lost).

### Traffic: 120 → 81 (-33%)
Suppressed downstream sends = 3×3 + 2×2 + 2×1 + 2×0 = 15 (sends 60→45). Missing receives = 9 drops
+ 15 suppressed = 24 (receives 60→36). Total eliminated = 39. A drop early in the chain deletes an
entire tail of work, so traffic falls 33% even though only ~20% of transmissions were dropped.

### Caveat
Single seed, so the 20% empirical drop vs the 10% configured rate is sampling variance. A
multi-seed sweep would be needed to estimate the true average end-to-end impact.

## AI / tools disclosure
This assessment was completed with AI assistance, used transparently:
- **Claude Code** — executed commands on my machine (installing Python and `nest-core`, running all
  `nest` commands, editing files, inspecting traces, and Git/GitHub mechanics) under my direction.
- **ChatGPT** — helped me understand the assignment, choose and frame the experiment, interpret
  results, and plan the investigation.

I directed the experiment, reviewed every command's output and the trace evidence myself, and
verified the results and conclusions reported here. I take responsibility for the accuracy of this
work.

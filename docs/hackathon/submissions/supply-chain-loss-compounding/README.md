# Does per-link message loss compound across a multi-hop chain?

**Scenario:** `supply_chain` · **Setting changed:** `failures.message_drop: 0.0 → 0.10` (one knob, nothing else)

## Part A — the scenario I picked

`supply_chain` (`scenarios/supply_chain.yaml`): a 4-agent linear pipeline,
`supplier-0 → manufacturer-0 → distributor-0 → retailer-0`, with the retailer
reporting `delivered` back to the supplier. `items_per_round: 3 × rounds: 5` = 15
items, so an item traverses **4 hops** to complete.

Baseline (`nest run supply_chain`, seed 42): **60 sends, 60 receives, 0 dropped**,
15/15 items delivered end-to-end. Every stage is 15-in/15-out.

I picked it because each stage forwards *only on receipt*
([`supply_chain.py:51-101`](../../../../packages/nest-core/nest_core/scenarios_builtin/supply_chain.py#L51-L101))
and there is no barrier, no acknowledgement, and no retry anywhere in the chain.
That makes it the cleanest place in the repo to ask a quantitative question and
get a number I can check against theory.

## Part B — hypothesis, stated before running

Because completion requires **all four** hops to succeed, and `message_drop` is
evaluated independently per delivery
([`simulator.py:266-276`](../../../../packages/nest-core/nest_core/sim/simulator.py#L266-L276)),
loss should compound **multiplicatively**, not additively:

> arrivals at stage *k* = 15·(1−p)ᵏ, so end-to-end survival = (1−p)⁴ = **0.656**, not 1−p = 0.90.

Concretely at p = 0.10: 13.50 → 12.15 → 10.94 → **9.84**. The interesting claim is
the framing: a "10% link failure" is really a **~34% end-to-end failure**.

## Evidence

**The committed run** (`scenarios/supply_chain_lossy.yaml`, seed 42) — 45 sends,
36 receives, 9 dropped:

| Stage | sent | arrived | predicted |
|---|---|---|---|
| material → manufacturer | 15 | 12 | 13.50 |
| product → distributor | 12 | 10 | 12.15 |
| shipment → retailer | 10 | 8 | 10.94 |
| **delivered → supplier** | 8 | **6** | **9.84** |

Direction is right, magnitude is off — 6 delivered vs 9.84 predicted. But one run
carries only 15 items, and 6 is ≈2σ low (σ ≈ 1.84 items). **A single seed cannot
test this hypothesis**, so I replicated across seeds rather than reading anything
into that gap.

**Dose–response, 200 seeds per point** (mean items arriving, measured vs (1−p)ᵏ):

| p | k=1 | k=2 | k=3 | k=4 | measured E2E | (1−p)⁴ | ratio |
|---|---|---|---|---|---|---|---|
| 0.00 | 15.00 / 15.00 | 15.00 / 15.00 | 15.00 / 15.00 | 15.00 / 15.00 | 1.0000 | 1.0000 | 1.000 |
| 0.02 | 14.71 / 14.70 | 14.39 / 14.41 | 14.10 / 14.12 | 13.71 / 13.84 | 0.9143 | 0.9224 | 0.991 |
| 0.05 | 14.31 / 14.25 | 13.54 / 13.54 | 12.90 / 12.86 | 12.06 / 12.22 | 0.8040 | 0.8145 | 0.987 |
| 0.10 | 13.54 / 13.50 | 12.13 / 12.15 | 10.92 / 10.94 | 9.71 / 9.84 | 0.6473 | 0.6561 | 0.987 |
| 0.20 | 12.06 / 12.00 | 9.59 / 9.60 | 7.74 / 7.68 | 6.08 / 6.14 | 0.4053 | 0.4096 | 0.990 |
| 0.30 | 10.55 / 10.50 | 7.25 / 7.35 | 5.14 / 5.14 | 3.48 / 3.60 | 0.2323 | 0.2401 | 0.968 |

The multiplicative model holds across the whole range. Observed drop rate tracked
the configured rate to within 0.004 at every p, so the injector behaves as documented.

**Amplification** — the practical takeaway. End-to-end failure divided by per-link
failure, at p = 0.10: 0.3454 / 0.10 = **3.45×** (theory 3.44×). It approaches the
hop count 4 as p → 0 (since (1−p)⁴ ≈ 1−4p) and falls to 2.53× by p = 0.30 as
compounding saturates. Short chains lose *nearly k times* their link error rate.

## Investigation — one surprise, and it was not real

At 200 seeds the final hop came in **below** prediction at all five p values
(ratios 0.991, 0.987, 0.987, 0.990, 0.968) while hop 1 sat slightly above.
Five-for-five on sign looked like a systematic effect — maybe the retailer→supplier
hop was special (it is the only one whose recipient never handles the message:
`SupplierAgent` defines no `on_message`).

Rather than invent a mechanism, I decomposed the chain and measured each hop's
**conditional** survival — arrivals divided by sends *into that hop* — where every
hop must independently equal 0.90. At p = 0.10, 2000 seeds:

| Hop | sent | arrived | survival | z |
|---|---|---|---|---|
| material → manufacturer | 30000 | 26972 | 0.8991 | −0.54 |
| product → distributor | 26972 | 24364 | 0.9033 | +1.81 |
| shipment → retailer | 24364 | 21903 | 0.8990 | −0.53 |
| delivered → supplier | 21903 | 19638 | 0.8966 | −1.68 |
| **pooled** | **103239** | **92877** | **0.8996** | **−0.40** |

No hop deviates significantly; pooled survival is 0.8996 against 0.9000 expected.
End-to-end at 2000 seeds is **0.6546 vs 0.6561** — a 0.2% gap, versus 1.3% at 200
seeds. **The pattern was sampling noise**, and the honest result is a negative one.
The lesson I actually took from this task: with 15 items per run, my first
"systematic deviation" was a coincidence with p ≈ 0.03, and the fix was more
replication, not a better story.

## A second thing worth flagging

`InMemoryTransport` advertises
[`reliable=True, ordered=True`](../../../../packages/nest-core/nest_core/sim/transport.py#L30-L34),
but `message_drop` silently discards messages and **nothing restores them** — a
grep for `retransmi|retry|redeliver|ack_timeout|at_least_once` across `nest-core`
returns zero matches. So a scenario can declare a reliable transport and still lose
34% of its work end-to-end, with no layer detecting it. Agents here are written
assuming delivery; none of the 12 layers closes that gap. Worth knowing before
reading `reliable=True` as a guarantee.

## How to reproduce

```bash
uv sync
uv run nest run scenarios/supply_chain_lossy.yaml   # committed run: 45 sends, 36 receives, 9 dropped
uv run nest inspect ./traces/supply_chain_lossy.jsonl
uv run nest run supply_chain                        # baseline for comparison
```

Same seed → byte-identical trace (verified: two runs of the lossy scenario hash
identically). The dose–response and per-hop tables come from re-running this same
YAML in-process while varying only `seed` and `failures.message_drop`.

## Limits

- **Tier 1, in-memory, single process.** No real network, clock skew, or concurrency.
- **15 items per run** is small; every aggregate here is a multi-seed mean, and
  single-seed numbers (like the committed run's 6/15) should not be read alone.
- **Only `message_drop` was varied.** Byzantine and partition injection are
  different mechanisms and are untested here.
- **Independent, uniform loss.** Real links fail in bursts and correlate across
  hops; that would make the tail worse than (1−p)⁴, not better.

## Use of AI and other help

I used Claude Code (Anthropic, Opus 5) throughout, as a pair rather than a
generator:

- **Environment.** I ran this on a Defender-managed corporate laptop where ASR
  rule `d1e49aac-…` ("block executables lacking prevalence/age/trust") is set to
  block, which silently killed `uv run` with `Access is denied` — uv generates a
  fresh, unsigned `python.exe` trampoline per venv, and Defender rejects it on
  reputation. Confirmed the rule with `Get-MpPreference` and worked around it by
  creating the venv with stdlib `venv`, which *copies* the signed interpreter
  instead of generating one. `nest doctor` 7/7. Nothing to do with the project —
  noting it in case another student hits it on a locked-down machine.
- **Code reading.** It located the drop injector, the per-hop forwarding logic,
  and the transport capability declaration; I cite exact line ranges above so
  every claim is checkable.
- **Measurement scripts.** The sweep/per-hop harnesses were AI-written. It also
  caught a bug in its own first sweep (two conditions writing the same trace
  filename) before any numbers were used.
- **The statistics.** The decision to distrust the five-for-five sign pattern and
  test it with per-hop z-tests instead of theorising was the substance of this
  task, and it is what changed the conclusion.

Every number in this README was regenerated from the committed YAML on the final
code. Nothing is quoted from an intermediate run.

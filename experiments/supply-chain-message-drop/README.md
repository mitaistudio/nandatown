# Supply-chain reliability under per-hop message loss

**Scenario:** `supply_chain` — a 4-stage pipeline (supplier → manufacturer → distributor → retailer).
**One setting changed:** `failures.message_drop`, `0.0 → 0.15`. `supply_chain_drop.yaml` is the built-in
`supply_chain` with *exactly that one line* changed. To characterise the effect I then swept that single
knob `0.00–0.30` across 5 seeds (`sweep.py`).

## Hypothesis (written before running)
A unit must survive 3 hops, so end-to-end delivery should fall **super-linearly** — roughly `(1−p)³`, not
`1−p` — and possibly **worse** if a dropped hand-off stalls the units queued behind it (a feedback/stall effect).

## Evidence

| message_drop | delivery % (mean, 5 seeds) | `(1−p)³` | range (min–max) | `no_lost` |
|---:|---:|---:|:--:|:--|
| 0.00 | 100 | 100 | 100–100 | **PASS** (5/5) |
| 0.05 | 85 | 86 | 67–93 | FAIL (0/5) |
| 0.10 | 68 | 73 | 53–87 | FAIL |
| 0.15 | 45 | 61 | 27–60 | FAIL |
| 0.20 | 41 | 51 | 20–60 | FAIL |
| 0.25 | 32 | 42 | 20–47 | FAIL |
| 0.30 | 25 | 34 | 13–40 | FAIL |

![delivery vs drop](delivery_vs_drop.png)

- **Not linear.** 30% per-hop loss → only **25%** delivered (linear would be 70%). Compounding over 3 hops turns a small per-step failure into systemic collapse.
- **Two regimes.** At ≤10% drop, observed tracks `(1−p)³` almost exactly (85.3 vs 85.7 at 5%) — clean independent-hop compounding. **Above ~15% it drops *below* `(1−p)³`** (45 vs 61) — worse than independent hops predict.
- **Fragile invariant.** `no_lost` PASSes only at `drop = 0`; any drop ≥ 5% fails all 5 seeds.

## What surprised me, and how I investigated
1. **Huge variance.** At 10–20% drop, single runs ranged ~20–60% delivery. My first one-shot at 20% gave 3/15 (20%) and looked catastrophic — but the 5-seed mean is 41%; that seed was an unlucky outlier. *Lesson: never trust one seed.*
2. **The sub-`(1−p)³` gap** above ~15%. The per-round breakdown (printed by `sweep.py`) shows later rounds delivering less than early ones — consistent with a **stall**: a dropped hand-off strangles the units queued behind it. Suggestive but noisy (3 units/round); confirming it means reading a low-delivery trace to check whether an early drop precedes a downstream shutdown.

## Reproduce
```bash
pip install "nest-core[plugins]" matplotlib
python sweep.py     # 7 drops × 5 seeds → table + sweep_results.csv
python chart.py     # → delivery_vs_drop.png
```

## AI / tools disclosure
Built with **Claude Code** (Anthropic) as a pair-programmer: it explained NANDA Town's structure, wrote
`sweep.py` and `chart.py` against the `nest_core` API, and helped frame the two-model (independent-drop vs
stall) hypothesis. I ran every command and read the traces myself. **Tier-1 only** — deterministic, no LLM
agents, no API keys. Docs used: NANDA Town `README` and `docs/writing-a-scenario.md`.

# Marketplace under a 5% message drop

**One-knob failure-injection experiment on the built-in `marketplace` scenario.**

TL;DR — raising `failures.message_drop` from 0.0 to 0.05 (the only changed
setting):

1. **Stalled 65% of buyers permanently** (predicted analytically before running:
   ~64%). The buyer protocol is a serial chain with no retry and no timeout, so
   a 5% per-message loss compounds to `1 − 0.95²⁰ ≈ 64%` chance of death per
   10-round session. Market volume fell ~35–40%, not 5%.
2. **The rate metrics said the opposite.** `delivery_rate` read a healthy 0.95
   and `deal_rate` significantly *improved* (+0.04). Rates mask absorbing-state
   collapse; only volumes tell the truth.
3. **The `marketplace_all_responded` validator flipped to FAIL in 30/30 seeds —
   but only sees 43% of the damage** (it counts dropped *buys*; dropped
   *responses* stall buyers invisibly).
4. **Price formation didn't move (pre-registered null, H2):** accepted-price
   dispersion on identical products stayed at σ ≈ 22.0 in both conditions.
   Packet loss can't destroy price information that was never transmitted —
   quantitative evidence that this marketplace has no price discovery at all.

## What I changed, and why this knob

Baseline = the unmodified [`scenarios/marketplace.yaml`](../../../../scenarios/marketplace.yaml).
Variant = [`scenarios/marketplace_drop05.yaml`](../../../../scenarios/marketplace_drop05.yaml),
identical except `failures.message_drop: 0.05` (plus its own name/trace path).

I read `nest_core/scenarios_builtin/marketplace.py` before choosing. Each buyer
runs up to 10 rounds of *send buy → wait for response → advance*; there is no
retry and no timeout, so one lost message anywhere in a ~20-leg chain kills that
buyer for the rest of the run. `message_drop` is the supported setting that
targets exactly that weak joint. (Side finding from the same read:
`task.config.catalog_size` is a decoy — no code reads it; only `rounds` is
wired up.)

## Hypotheses (written down before running)

- **H1 (robustness).** Per round, a buyer survives with p = 0.95² = 0.9025;
  completing 10 rounds has probability 0.9025¹⁰ ≈ 0.36 → **~64% of buyers
  stall**; expected buys/buyer = Σₖ 0.9025ᵏ ≈ 6.6 → **~330 buys** (from 500)
  and **~1,250 messages** (from 2,000). `delivery_rate` ≈ 0.95 and `deal_rate`
  ≈ flat (direction ambiguous: stalls also relieve product contention).
  `marketplace_all_responded` FAILs, counting only the dropped buys (~16).
- **H2 (price formation, null).** Same-product accepted prices already span
  ~10–100 (σ ≈ 23) in the baseline because offers are private uniform draws and
  no price information crosses between bilateral pairs. Dropping messages
  removes *participants*, not *information*, so dispersion should be unchanged
  (overlapping CIs).

## Results — 30 paired seeds, mean ± 95% CI

Both conditions ran on the same 30 seeds (42, 1–29). Full per-run data in
[`results.json`](results.json); table produced by [`experiment.py`](experiment.py).

| metric | baseline | drop05 | paired diff |
|---|---|---|---|
| buys | 500.00 ± 0.00 | 323.93 ± 10.73 | −176.07 ± 10.73 |
| solds | 265.07 ± 2.97 | 184.07 ± 6.02 | −81.00 ± 6.87 |
| rejects | 234.93 ± 2.97 | 123.20 ± 6.00 | −111.73 ± 5.37 |
| unanswered | 0.00 | 16.67 ± 1.14 | +16.67 ± 1.14 |
| messages | 2000.00 ± 0.00 | 1229.67 ± 45.83 | −770.33 ± 45.83 |
| dropped | 0.00 | 32.73 ± 1.71 | +32.73 ± 1.71 |
| stalled buyers (of 50) | 0.00 | 32.73 ± 1.71 | +32.73 ± 1.71 |
| mean rounds completed (of 10) | 10.00 | 5.82 ± 0.25 | −4.18 ± 0.25 |
| deal_rate | 0.53 ± 0.01 | 0.57 ± 0.01 | **+0.04 ± 0.01** |
| delivery_rate | 1.00 | 0.95 ± 0.00 | −0.05 ± 0.00 |
| price_mean (products 1–9) | 65.17 ± 0.49 | 64.93 ± 0.75 | −0.24 ± 0.51 |
| price_sd (products 1–9) | 21.97 ± 0.24 | 21.99 ± 0.38 | +0.02 ± 0.30 |

Validators: all three PASS in 30/30 baseline seeds; `marketplace_all_responded`
**FAILs in 30/30** drop seeds (seed 42: "15 unanswered buy requests"), the
other two still pass. H1 confirmed on every count; H2's null holds (both price
CIs straddle zero).

## What surprised me, and how I investigated it

- **`deal_rate` went *up* under failure** (+0.04, CI excludes 0), and sales
  fell −31% instead of the predicted −38%. Investigation: I joined each
  `reject:` in the seed-42 traces to its originating `buy:` offer to classify
  causes. Price-too-low rejects stayed flat (21.8% → 20.1% per buy) while
  already-sold (contention) rejects fell 25.0% → 17.8%: stalled buyers stop
  competing for the same per-seller product labels, so survivors succeed more
  often. A per-transaction success metric can *improve* while the market dies.
- **`dropped == stalled_buyers` exactly, in every run** (identical columns
  above; verifiable per run in `results.json`). Explanation: with no retry,
  every dropped message kills exactly one buyer chain, and a dead buyer
  generates no further traffic to drop. The drop counter *is* a death counter.
- **The validator undercounts.** Seed-42 forensics: 35 stalled buyers = 15
  whose *buy* was dropped (exactly the validator's "15 unanswered") + 20 whose
  awaited *response* was dropped — invisible to `all_responded`, which checks
  send events only. It detects 15/35 = 43% of stalls.

## Limits

Tier-1 state machines on the zero-latency in-memory transport (virtual time
stays 0; "same round" is the simultaneity notion), single process, one
scenario. Findings characterize this reference mechanism, not any real market;
validators here are regression signals, not proofs — this experiment is a
worked example of the gap between the two.

## Reproduce

```bash
uv sync
# full experiment (2 conditions x 30 seeds, ~90 s) — prints the table above
uv run python docs/hackathon/submissions/marketplace-message-drop/experiment.py

# or a single standard run of the variant
uv run nest run scenarios/marketplace_drop05.yaml
```

Runs are deterministic: your seed-42 traces should hash to
`54c0870fbf7c2700…` (baseline) and `29015428ffaaa4cb…` (drop05) — full sha256
in `results.json`; the same two traces ship here as
`trace_seed42_*.jsonl.gz` (gzipped with `mtime=0`).

## Tools and help

Built with **Claude Code** (Anthropic): it explored the codebase with me,
drafted `experiment.py` and the analyses, and ran the simulations under my
direction. The experimental choices — the marketplace scenario, the
`message_drop` knob, the pre-registered chain-survival math, the paired-seed
CI design, and the price-dispersion (law-of-one-price) angle — came out of an
iterative dialogue where I questioned the mechanism design and Claude verified
each answer against the code and traces. I ran the experiment and inspected
the outputs myself. No other tutorials, templates, or human help.

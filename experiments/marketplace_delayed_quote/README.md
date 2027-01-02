# Marketplace Delayed-Quote Experiment

## Overview
- **Base scenario:** `marketplace` (`src/nandatown/sim/scenarios/marketplace.yaml`)
- **NANDA Town commit:** `cd58d75` (`cd58d758b902d5091d131b85603f1787ad692a11`, evaluator `lab-0.2.6`)
- **Experiment file:** `experiments/marketplace_delayed_quote/marketplace_delayed_quote.yaml`

## Single Setting Changed
- **Baseline:** `faults: [{action: duplicate, kind: delivery, nth: 1}]`
- **Changed:** Added one delay rule to `faults`: `{action: delay, kind: quote_response, nth: 2, delay: 3.0}` (delays `seller-b`'s Round-1 quote response `m-4` by 3.0 logical seconds).
- **Held fixed:** `seed: 42`, all agents and economic parameters (`seller-a`, `seller-b`, `buyer-1`), `duplicate delivery`, `redact_fields: [budget_cents]`, `max_time: 60`, all default protocol layers, and `validator: marketplace`.

## Hypothesis (Before Running)
Because `buyer-1` waits `quotes_wait = 1.0` logical seconds before closing quotes, delaying `seller-b`'s Round-1 quote (`1995` cents) by `3.0` seconds should cause `buyer-1` to miss `seller-b` in Round 1, negotiate with the more expensive `seller-a` (`2100` ask / `1800` floor → `1890` agreed vs. `1795` with `seller-b`), and write `preferred_seller = seller-a` to memory. We predicted that in Round 2, `buyer-1` would stay locked into `seller-a`, paying `3780 + 3780 = 7560` cents total (`+380` cents / `+5.3%` over baseline's `7180` cents) and passing all 8/8 stages with `seller-a` at reputation `2`.

## Before vs. After Results

| Metric / Stage | Baseline (`marketplace`) | Changed (`delay: 3.0s`) |
| --- | --- | --- |
| Verdict | **PASSED** (8/8 stages) | **FAILED** (7/8 stages; `reputation` failed) |
| Round 1 seller & price | `seller-b`, `1795` × 2 = `3590` cents | `seller-a`, `1890` × 2 = `3780` cents |
| Round 2 seller & price | `seller-b`, `1795` × 2 = `3590` cents | `seller-b`, `1795` × 2 = `3590` cents |
| Total buyer spend | `7180` cents (2 rounds × 2 widgets) | `7370` cents (`+190` cents / `+2.65%`) |
| Final reputations | `seller-b`: `2`, `seller-a`: `0` | `seller-a`: `1`, `seller-b`: `1` |
| `memory_reuse` stage | Passed | Passed |
| `reputation` stage | Passed | **Failed** (`expected the winning seller to end with reputation 2 from two good receipts`) |

Key trace excerpt from the changed run (`sim-f638174745c2/events.jsonl`):
- `ev-19` / `ev-20` (`at: 0.6`): `seller-b` sends Round-1 `quote_response` `m-4` (`conversation: "c-2"`, `unit_cents: 1995`), delayed by `3.0s`.
- `ev-22` (`at: 1.5`): Round 1 closes with only `seller-a`'s quote; `buyer-1` trades with `seller-a` at `1890` (`ev-29`), settles `3780` cents (`ev-37`), rates `seller-a` `good` (`score: 1`, `ev-39`), and writes `preferred_seller` (`ev-40`).
- `ev-43` (`at: 2.9`): Round 2 begins; `buyer-1` queries **only** `seller-a` (`m-9`, `conversation: "c-5"`).
- `ev-47` (`at: 3.7`): Stale Round-1 message `m-4` from `seller-b` finally arrives — `0.2s` before Round 2's quote window closes at `t = 3.9`.
- `ev-48` (`at: 3.9`): `buyer-1` starts Round-2 negotiation `n-2` with `seller-b` even though it never queried `seller-b` in Round 2.

## Surprise & Follow-Up Investigation
**What surprised us:** Instead of staying locked into `seller-a` in Round 2, `buyer-1` unexpectedly switched back to `seller-b`, causing `reputation` to fail (`seller-a: 1, seller-b: 1` instead of one seller reaching `2`) while `memory_reuse` still reported **Passed**.

**Root cause in code:**
1. `Buyer.handle_quote_response` (`src/nandatown/sim/agents.py:114-115`) stores `self.quotes[msg["sender"]] = msg["body"]["unit_cents"]` without checking `conversation` ID, round number, or quote expiration. Thus a stale Round-1 quote (`m-4`) arriving during Round 2's `[2.9, 3.9)` window silently injected `seller-b` into Round 2's quote table.
2. `memory_reuse` in `src/nandatown/sim/validators.py:980-984` only checks `bool(memory_written) and len(quote_requests) == 3`, so it did not catch that Round 2 actually traded with a different seller than the one queried from memory.

**Follow-up check (`delay: 5.0s`):**
To test whether this switch was strictly caused by the stale quote landing inside Round 2's quote window, we ran a follow-up check with `delay: 5.0` (so `m-4` arrives at `t = 5.7`, after Round 2 finishes at `t = 4.3`). As predicted by our explanation:
- `buyer-1` stayed locked into `seller-a` for both rounds (`3780 + 3780 = 7560` cents total, `+380` cents / `+5.29%` over baseline);
- `seller-a` ended with reputation `2`;
- All 8/8 stages **PASSED** (`sim-4895d7825bf0`).

**Limitation:** This is a deterministic single-buyer, two-seller simulation with static prices and no quote TTL; real multi-agent marketplaces also face price changes between rounds and concurrent buyers.

## Included Evidence Bundles
- `evidence/baseline/` (`sim-c5e6ffcdc821`): Baseline `marketplace` run (PASSED, 8/8 stages).
- `evidence/delayed_3s/` (`sim-f638174745c2`): Changed scenario with `delay: 3.0` on `quote_response` `nth: 2` (FAILED, 7/8 stages; `reputation` failed).
- `evidence/followup_5s/` (`sim-4895d7825bf0`): Follow-up check with `delay: 5.0` (PASSED, 8/8 stages).

You can verify any bundle offline with:
```bash
nandatown verify experiments/marketplace_delayed_quote/evidence/delayed_3s
```

## How to Reproduce
```bash
# Baseline
nandatown run marketplace

# Changed scenario (3.0s delay on seller-b's round-1 quote)
nandatown run experiments/marketplace_delayed_quote/marketplace_delayed_quote.yaml
```

## Tools & Help Used
- Used an AI coding assistant to explore the repository structure, inspect `src/nandatown/sim/agents.py` and `validators.py`, run the baseline/experiment/follow-up commands, and draft this README.
- I chose the `marketplace` scenario and the 3.0s quote-delay condition, reviewed the hypothesis before running, and personally inspected the baseline and changed-run reports and `events.jsonl` traces (including verifying `ev-43`, `ev-47`, and `ev-48`).

# Experiment: `message_drop` 0.0 → 0.05 on the `marketplace` scenario

## Part A — Explore

Ran the built-in scenario as-is: `nest run marketplace` (50 buyers, 50
sellers, seed 42, 10,000 ticks, `message_drop: 0.0`).

Baseline results:

| metric | value |
|---|---|
| deal_rate | 0.532 |
| rejection_rate | 0.468 |
| delivery_rate | 1.000 |
| success_rate | 1.000 |
| message_count | 2000 (1000 sends / 1000 receives) |
| correlation IDs (negotiation attempts) | 1000 |
| mean_rounds_to_deal | 1.023 |
| validators | 3/3 PASS — `marketplace_no_double_sell`, `marketplace_all_responded`, `marketplace_price_agreement` |

## Part B — Experiment

**Setting changed:** `failures.message_drop: 0.0 → 0.05` (only change from
the built-in scenario — see `marketplace.yaml` in this folder).

**Why this setting:** it's the most direct way to test whether the
marketplace protocol (`contract_net` coordination + `alternating_offers`
negotiation) degrades gracefully on an unreliable transport — the exact
"does it actually work" question Nanda Town is built to test.

**Hypothesis (written before running):** with 5% of messages dropped,
`deal_rate` would drop and `mean_rounds_to_deal` would rise, since some
offers/counter-offers would effectively need to be retried. The three
marketplace validators would still PASS, since 5% is a small drop rate and
the protocol was assumed to have some tolerance for it.

**Result:**

| metric | baseline (0.0) | drop = 0.05 | Δ |
|---|---|---|---|
| deal_rate | 0.532 | 0.572 | **up**, not down |
| rejection_rate | 0.468 | 0.378 | down |
| delivery_rate | 1.000 | 0.941 | down |
| success_rate | 1.000 | 0.941 | down |
| message_count | 2000 | 1151 | −42% |
| correlation IDs | 1000 | 593 | **−41%** |
| mean_rounds_to_deal | 1.023 | 1.012 | ≈ unchanged |
| validators | 3/3 PASS | 2/3 PASS | `marketplace_all_responded` **FAILS** — 15 unanswered buy requests |

The hypothesis was wrong on two counts: `deal_rate` went up instead of
down, and a validator I expected to survive a 5% drop rate failed outright.

**Investigation:** the number that explains both surprises is the
correlation-ID count. `nest inspect` on the two traces shows:

- baseline: 1000 sends / 1000 receives / **1000 correlation IDs** — every
  negotiation that started, finished.
- drop=0.05: 593 sends / 558 receives / 35 `dropped` events, and only
  **593 correlation IDs** were ever created.

A 5% per-message drop rate should not, on its own, remove 41% of
negotiation *attempts* — it should just make individual exchanges lossier.
That gap is the signal that `contract_net` + `alternating_offers` have no
retry or timeout on a dropped message: once a buyer's opening offer (or a
seller's reply) is lost, that negotiation thread never resumes, and the
buyer doesn't start a replacement one within the tick budget. So the real
effect of `message_drop: 0.05` isn't "5% of exchanges get slower" — it's
"a disproportionate chunk of negotiation attempts is silently abandoned."
`deal_rate` rises only because it's computed over the smaller, survivorship
-biased set of negotiations that *did* complete, not because the protocol
got better at making deals. `marketplace_all_responded` is the one metric
that surfaces the actual damage: 15 buy requests were sent and — correctly
per the validator — never answered.

**Takeaway:** `message_drop` is a much sharper failure mode here than its
name suggests, because the negotiation layer adds no delivery guarantees on
top of a lossy transport. A protocol built on `contract_net`/
`alternating_offers` for a lossy network would need its own retry/ack
logic; Nanda Town's reference plugins don't provide one, which is
consistent with the README's own note that "reference plugins are
deliberately simplified" — and it's exactly the kind of gap this tool is
meant to expose.

## AI and other tools used

Claude Code (Anthropic) was used throughout: to set up the local
environment (`uv`, Python 3.12, `uv sync`), run `nest run` / `nest report` /
`nest inspect` for both configurations, propose candidate settings and
hypotheses to experiment with (`message_drop`, `byzantine_agents`,
`rounds` — `message_drop: 0.05` is the one used here), and help interpret
the `nest inspect` output that traces the surprising results back to the
missing retry/timeout logic in the coordination/negotiation layers.

## Files in this folder

- `marketplace.yaml` — scenario config, `failures.message_drop: 0.05` is
  the only change from the built-in `marketplace` scenario
- `report-baseline.html` — `nest report` output for the unmodified scenario
- `report-drop5.html` — `nest report` output for `message_drop: 0.05`

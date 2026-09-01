# Experiment: Byzantine Agents in the Marketplace Scenario

## Choice

I started from the built-in `marketplace` scenario (50 buyers, 50 sellers,
seed 42, 10,000 ticks) and changed exactly one setting in `failures`:

- `failures.message_drop: 0.0` → `failures.byzantine_agents: 0.10`

I picked `byzantine_agents` instead of the more obvious `message_drop`
(the example already shown in the quickstart docs) because it asks a more
interesting question: when some agents send garbled/corrupted messages
instead of dropping them outright, does the protocol degrade gracefully,
or does it break in a way the validators can't fully catch?

## Hypothesis

Before running, I predicted that `deal_rate` would drop, since some
negotiations would involve a corrupted agent and presumably fail more
often. I was specifically curious whether corrupted messages would be
cleanly rejected (causing `marketplace_all_responded` to fail) or whether
some garbled data would slip through and still register as valid-looking
deals (which would threaten `marketplace_no_double_sell` or
`marketplace_price_agreement`).

## Evidence

| Metric | Baseline (0% byzantine) | Byzantine (10%) |
|---|---|---|
| deal_rate | 0.532 | 0.608 |
| message_count | 2000 | 1086 |
| correlation IDs (attempted transactions) | 1000 | 543 |
| rejection_rate | 0.468 | 0.381 |
| unique_pairs | 467 | 257 |

Validators:
- `marketplace_no_double_sell`: PASS (both runs)
- `marketplace_price_agreement`: PASS (both runs)
- `marketplace_all_responded`: PASS at baseline → **FAIL** with byzantine
  agents (3 unanswered buy requests)

## Investigation

My hypothesis was only partly right. `deal_rate` didn't drop — it rose
(0.532 → 0.608). But the more interesting effect was hiding underneath:
the total number of attempted transactions collapsed by nearly half
(1000 → 543 correlation IDs), even though only 10% of agents were
byzantine. Send/receive events stayed balanced (543/543), so nothing
was lost in transit — `delivery_rate` stayed at 1.0. The drop is in how
many negotiations even got attempted or completed a full round-trip.

This points to a disproportionate "contagion" effect: a single byzantine
agent doesn't just corrupt its own transactions, it appears to derail
negotiations more broadly, possibly using up round budgets on dead-end
exchanges or causing counterparties to abandon threads early rather than
retry. Because fewer, cleaner negotiations were left in the sample, the
success rate among the survivors went up even as overall market activity
shrank — a classic case of a metric improving for the wrong reason.

The validator failure is the more concrete finding: `marketplace_all_responded`
failed with 3 unanswered requests. This matches the project's own caveat
that validators are "regression signals, not formal proofs of protocol
correctness" — the protocol has no explicit mechanism guaranteeing every
request gets *some* response (even a rejection) when the sender or
receiver is corrupted, and this run exposed that gap.

## Use of AI

I used Claude to help install the required environment (Python 3.12 via
Homebrew, a virtual environment, and `nest-core`), to explain the
scenario schema and available `failures` settings from
`writing-a-scenario.md`, and to help pick `byzantine_agents` as a more
differentiated experiment than the quickstart's `message_drop` example.
Claude also helped interpret the trace output (correlation IDs vs.
message counts) to explain why deal_rate rose despite fewer completed
transactions. All commands were run and verified by me on my own machine.

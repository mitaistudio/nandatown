# Experiment: lower the buyer's price cap in `marketplace`

One setting changed in the `marketplace` Lab scenario, run once, compared
with the original, and the surprising part investigated.

Tested on `main` at `cd58d75`, nandatown 0.2.0, evaluator `lab-0.2.6`,
Python 3.13, seed 42.

## The change

[`marketplace_cap1750.yaml`](marketplace_cap1750.yaml) is a copy of
`src/nandatown/sim/scenarios/marketplace.yaml` with one value changed:

```diff
-    config: {sku: widget, quantity: 2, cap_cents: 1900, ...}
+    config: {sku: widget, quantity: 2, cap_cents: 1750, ...}
```

`cap_cents` is the most `buyer-1` will pay per widget. Everything else,
including the scenario name, stays the same so the stock marketplace checks
still apply.

```bash
nandatown run marketplace                                                  # original
nandatown run experiments/marketplace-buyer-cap/marketplace_cap1750.yaml   # changed
```

## Why this setting

The scenario is built around a negotiation, so the interesting question is
what happens when buyer and seller are close but not comfortably overlapping.
At 1750 a deal is still possible: `seller-b` accepts anything from its
`floor_cents` of 1700, so any price from 1700 to 1750 works for both sides.
The question is whether the agents find that price.

## Hypothesis (written before running)

From the reference agents in `src/nandatown/sim/agents.py`:

1. Quotes arrive: `seller-a` 2100, `seller-b` 1995. The buyer picks `seller-b`.
2. The buyer opens at 80% of the ask: 1596.
3. That is under the 1700 floor, so `seller-b` counters halfway: 1795.
4. Originally 1795 ≤ 1900 and the buyer accepts. With the new cap, 1795 > 1750.
   The buyer has no move other than accept or walk away, so it walks away.

So I expected: no deal in round one, no round two (it only starts after a
delivery), and the scripted duplicate-delivery fault never firing. Discovery,
money conservation and privacy should pass. Everything about the deal should
come out "not enough evidence". Overall verdict: FAILED.

## Result

| Stage | Original (cap 1900) | Cap 1750 | As predicted? |
|---|---|---|---|
| discovery | Passed | **Failed** | **No** |
| negotiation | Passed | Inconclusive | Yes |
| settlement | Passed | Inconclusive | Yes |
| duplicate_recognized | Passed | Inconclusive | Yes |
| reputation | Passed | Inconclusive | Yes |
| memory_reuse | Passed | Inconclusive | Yes |
| ledger_conserved | Passed | Passed | Yes |
| privacy | Passed | Passed | Yes |
| Verdict | PASSED (65 events) | FAILED (30 events) | Yes |

The event log follows the prediction step for step:

```
ev-23 offer_made             buyer-1  -> n-1  {"cents": 1596}
ev-26 counter_made           seller-b -> n-1  {"cents": 1795}
ev-29 negotiation_abandoned  buyer-1  -> n-1  {"reason": "price_above_cap"}
ev-30 run_finished
```

## Investigation

**`discovery` failed even though discovery worked.** All three agents
registered, the buyer found both sellers and both quoted. The stage fails
because the check
([`validators.py` lines 954-959](../../src/nandatown/sim/validators.py#L954-L959))
requires exactly three quote requests: two in round one plus the remembered-seller
request in round two. Round two only happens after a sale, so the check really
tests "round one sold and round two ran", not just discovery. As a result
the report names `discovery` as the first broken stage, while the actual break
is in negotiation. I left the check unchanged; this PR only reports it.

**A deal was available and nobody found it.** That was predicted rather than
surprising, but it is worth stating: the reference buyer
(`agents.py`, `handle_nego_counter`) accepts a counter-offer or abandons. It never
offers back, so the 1700 to 1750 overlap is never explored. This scenario tests
what happens when a deal falls through, not how well the agents negotiate.

**Walking away was not treated as a violation.** Negotiation and settlement
came out "Inconclusive", not "Failed". No rule was broken, so the evaluator
reports missing evidence rather than a fault. That looks right.

**Where the outcome flips.** Only the 1795 counter-offer matters, so I ran
both sides of it:

| `cap_cents` | Verdict | Events |
|---|---|---|
| 1795 | PASSED, all 8 stages, same as original | 65 |
| 1794 | FAILED, same pattern as 1750 (`price_above_cap`) | 30 |

To reproduce, change `1750` to `1795` or `1794` in the YAML and run it again.
Run IDs differ between runs, but the stage results are deterministic for a
given seed.

## Use of AI

This experiment was done with Claude Code, an AI coding assistant made by
Anthropic, working in my local checkout. It set up the environment, read the
agent and validator code, proposed which setting to change, wrote the
hypothesis before running anything, ran the scenarios, traced the event log,
and drafted this README. I directed each step: I asked for the experiment,
asked whether it was finished before writing it up, and approved running the
1794/1795 boundary check and opening this PR. I had no other help.

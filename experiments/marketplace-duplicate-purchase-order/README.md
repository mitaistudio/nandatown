# Marketplace: a duplicated purchase order ships twice, and every check still passes

**One change:** in the `marketplace` scenario, the duplicated message moves from the
seller's `delivery` to the buyer's `purchase_order` (`faults[0].kind: delivery → purchase_order`).

**Result:** the verdict is still PASSED on all 8 stages. But seller-b answers the same
2-widget order with two separate deliveries: 6 widgets shipped and 4 paid for.
In this town the duplicate guard protects the buyer's money, not the seller's goods,
and the checks only look at money.

NANDA Town commit: `cd58d758b902d5091d131b85603f1787ad692a11` (mitaistudio/nandatown `main`), Python 3.13, seed 42.

## Files

| File | What it is |
|---|---|
| `PREDICTION.md` | why I chose this setting and what I expected, committed **before** the changed run (commit `1136768`) |
| `scenario.yaml` | `marketplace.yaml` with only the fault `kind` changed |
| `evidence/baseline-*`, `evidence/changed-*` | `report.md` and `events.jsonl` from both runs (event `ev-N` is on line N) |
| `followup/` | the follow-up check: two scenarios, and its prediction committed before running (`6c12212`) |
| `evidence/followup_*` | reports and traces from the follow-up |

## Part A: the scenario I ran

`marketplace`: two sellers and one buyer find each other through the index, haggle, pay
through escrow, and trade for two rounds. The built-in fault duplicates the first
`delivery` message, and the buyer must recognize it and pay only once. In both
rounds the buyer buys 2 widgets from seller-b at 1795 cents each.

## Part B: why this setting, and what I expected

The NANDA Town README treats duplicate delivery as expected and says each participant
must make its effects apply once. The built-in fault tests only one message, the
delivery, which the buyer receives.
In `src/nandatown/sim/agents.py`, the buyer ignores a second delivery for an order it
has already paid (line 159), but the seller's `handle_purchase_order` (lines 75–85)
has no such check. It takes stock and sends a delivery every time the order arrives.

Prediction (full text in `PREDICTION.md`): the seller ships the first order twice, the
buyer pays once, and the run still PASSES because no check counts deliveries or reads
stock.

## What happened

| | Baseline (`delivery` duplicated) | Changed (`purchase_order` duplicated) |
|---|---|---|
| Verdict | PASSED, 8/8 stages | PASSED, 8/8 stages |
| `delivery` messages sent for `order-buyer-1-1` | 1 (m-8, delivered twice) | **2** (m-8 and m-9) |
| Widgets shipped / paid for (both rounds) | 4 / 4 | **6 / 4** |
| Buyer paid | 7180 cents | 7180 cents |
| Events recorded | 65 | 67 |

From `evidence/changed-events.jsonl`, seller-b sends two different messages for the same order:

```
ev-34  seller-b  message_sent  m-8  delivery  {"order_id":"order-buyer-1-1","quantity":2}
ev-36  seller-b  message_sent  m-9  delivery  {"order_id":"order-buyer-1-1","quantity":2}
ev-44  buyer-1   duplicate_recognized  order-buyer-1-1
```

The prediction held: the second delivery happened, and nothing in the report shows it.

## What surprised me, and how I checked it

**1. `duplicate_recognized` passed for the wrong reason.** In the baseline, the duplicated
message and the recognized message are the same one (m-8). In the changed run, the
duplicated message is the purchase order m-7, received by seller-b, and seller-b did
**not** recognize it. The buyer recognized m-9, which is a new, real second shipment.
The check (`src/nandatown/sim/validators.py`, lines 964–970) only asks that *some*
message was duplicated, *some* agent logged `duplicate_recognized`, and two orders were
released. It does not check that they are the same message or the same agent. Its
evidence `[ev-32, ev-44]` pairs a seller-side fault with a buyer-side recognition.

**2. Is the extra delivery a real loss or just an extra message?** The trace has no
stock events, so I ran a follow-up with seller-b's stock set to 4, exactly enough for
two honest orders. I ran it on both the original and the changed scenario, so the
fault kind was the only difference between the two runs.

| | Control, stock 4 | Changed, stock 4 |
|---|---|---|
| Verdict | PASSED | **FAILED** |
| Round 2 | delivered | `order_rejected: out of stock` (ev-60) |
| Buyer | pays twice | ignores the rejection (`message_unhandled`, ev-62); 3590 cents stay in escrow |
| Failing stages | none | `duplicate_recognized` and `reputation` failed, `settlement` inconclusive |

So the double shipment really used up stock. It only shows up in the report once it
breaks a later order. A smaller surprise: `settlement` says *Inconclusive, missing escrow
release evidence*, even though the trace shows why the money is stuck (an explicit
rejection the buyer did not handle).

**Conclusion:** in the reference agents, the duplicate guard sits on the money side
only. A reasonable fix, which I did not build: the seller remembers processed
`order_id`s and re-sends the same delivery. The validator should also tie
`duplicate_recognized` to the agent that received the duplicate.

**Limitations:** the scenario is scripted and deterministic, so this is one
observation of the reference agents, not of real agents. Stock is never logged, so
the loss is shown indirectly (two delivery messages plus the stock-4 follow-up).
"Shipping" here is a message, not a physical effect.

## Reproduce

```bash
nandatown run marketplace
nandatown run experiments/marketplace-duplicate-purchase-order/scenario.yaml
nandatown run experiments/marketplace-duplicate-purchase-order/followup/control_stock4.yaml
nandatown run experiments/marketplace-duplicate-purchase-order/followup/changed_stock4.yaml
```

All four bundles passed `nandatown verify` (hashes match and the evaluator reproduces the result).

## Use of AI and other help

I used **Claude Code** (Claude Opus 5.5). It read the NANDA Town README and source,
proposed four candidate experiments, and recommended this one; I went with that
recommendation. It also wrote the scenario files and the prediction, ran the commands,
and drafted this README. I read the baseline and changed reports and traces myself and
checked the key claim against the output: `evidence/changed-events.jsonl` has two `delivery` sends
for `order-buyer-1-1` (ev-34, ev-36) and one escrow release (ev-38).
Other help: the NANDA Town README only. No human help.

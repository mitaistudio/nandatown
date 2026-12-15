# Marketplace: the remembered seller runs out of stock

**Question.** What happens to a buying agent's money when a deal fails *after* the money is committed?

**One change.** In the built-in `marketplace` scenario, seller-b's `stock` goes from `10` to `3`. Everything else is identical: seed 42, both sellers' prices and floors, the buyer's cap (1900), quantity (2), rounds (2), balances, and the duplicate-delivery fault. I renamed the scenario to `marketplace_seller_stockout`, so I pinned `validator: marketplace` (the validator is otherwise looked up by scenario name).

NANDA Town commit: `cd58d758b902d5091d131b85603f1787ad692a11` (mitaistudio/nandatown `main`), evaluator `lab-0.2.6`.

## Prediction (written before running, see `PREDICTION.txt`)

From `sim/agents.py`: the buyer holds the money in escrow *before* it sends the order (`_purchase`, line 151), the seller replies `order_rejected` when stock is short (line 78), and the buyer has no `handle_order_rejected`, so the message is only logged as `message_unhandled` (line 38).

- Round 1 is unchanged: price 1795 with seller-b, 2 widgets, stock 3 → 1.
- Round 2: the buyer goes back only to the remembered seller-b, agrees 1795, holds 3590, and is rejected. Nothing refunds the hold.
- Expected: settlement, duplicate_recognized and reputation do not pass; **ledger_conserved still passes**, because money in escrow still counts as conserved. Verdict FAILED.

## What happened

| | Baseline (stock 10) | Changed (stock 3) |
|---|---|---|
| Verdict | **PASSED** (8/8) | **FAILED** (5/8 passed) |
| Events | 65 | 61 |
| Widgets delivered | 4 | 2 |
| Buyer balance at the end | 2820 | 2820 |
| Seller-b balance | 7180 | 3590 |
| Money still held in escrow | 0 | **3590** |
| settlement | Passed | Inconclusive: "missing escrow release evidence for one of two transactions" |
| duplicate_recognized | Passed | Failed |
| reputation | Passed | Failed: "expected the winning seller to end with reputation 2" |
| ledger_conserved | Passed | **Passed**: "10000 cents conserved across every movement" |

The trace for round 2 (`evidence/key_events.txt`):

```
ev-43  message_sent  quote_request → seller-b only          (memory: seller-a is not asked)
ev-54  offer_accepted        n-2              1795
ev-55  escrow_held           order-buyer-1-2  3590 from buyer-1
ev-58  message_sent  order_rejected → buyer-1 "out of stock"
ev-60  message_unhandled     order_rejected
ev-61  run_finished
```

There is no `escrow_released` or `escrow_refunded` event for `order-buyer-1-2`. At the end the ledger shows that hold still in state `held`.

The buyer committed money for 4 widgets and received 2. The other 3590 is in no one's hands: the buyer no longer has it, and the seller never gets it.

## What surprised me, and how I checked it

**1. The report blames the wrong stage.** The headline says `First broken stage: duplicate_recognized`, but the duplicated delivery was handled correctly (ev-42 `duplicate_recognized`). My explanation: that stage also requires exactly two escrow releases (`sim/validators.py:968`, `len(released) == 2`), so it fails because of the stockout, not because of duplicate handling.

To test it, I swept seller-b's stock (`evidence/stock_sweep.txt`):

| seller-b stock | verdict | stages not passed | held at the end |
|---|---|---|---|
| 1 | failed | round 1 is rejected, so nothing downstream happens | 3590 |
| 2 | failed | settlement, duplicate_recognized, reputation | 3590 |
| 3 | failed | settlement, duplicate_recognized, reputation | 3590 |
| 4 | passed | none | 0 |
| 10 | passed | none | 0 |

With seeds 1, 7 and 99 at stock 3, the result is the same as seed 42.

So the boundary is exactly 2 rounds × 2 widgets. The duplicate stage flips together with the stockout, so the headline points at a layer that worked.

**2. No stage names the stranded money.** `ledger_conserved` adds balances and escrow together (`sim/validators.py:146`), so 3590 stuck in escrow counts as "conserved". Settlement only reports missing evidence. A reader who trusts the ledger check would conclude the money is fine.

**3. Memory makes it worse.** In round 2 the buyer asks only the remembered seller (ev-43). Seller-a still had 10 widgets and could have filled the order.

## Conclusion and limitation

When a deal fails after payment is committed, the reference buyer leaves the money stuck in escrow. The town's checks do not report "money stranded" directly: the ledger passes, and the headline blames duplicate handling.

A check that would catch it: at `run_finished`, no escrow should still be `held`.

**Limitation.** This is Town's scripted reference buyer. A real agent might handle `order_rejected` and refund. The result shows that the harness does not check for stranded escrow, not that every agent strands it.

## How I used AI

I used Claude Code (Claude Opus) as an assistant, under my direction. It walked me through the code and compared the settings I could change, including the ones other applicants had already used. I dropped a first idea (the buyer's balance) and chose seller-b's `stock`. At my request it drafted the prediction from `agents.py`, which I reviewed and saved before any run. It ran the scenarios and the stock sweep on my instruction and drafted this README, which I reviewed and edited.

I checked myself, in `events.jsonl`, that ev-55 holds 3590 for `order-buyer-1-2`, that ev-58 rejects it, and that no release or refund event follows. No code was changed.

## Reproduce

```bash
nandatown run marketplace --out runs/mine                                                   # PASSED
nandatown run experiments/solal-marketplace-seller-stockout/scenario.yaml --out runs/mine   # FAILED
grep -E "order_rejected|message_unhandled|escrow_held" runs/mine/<run-id>/events.jsonl
```

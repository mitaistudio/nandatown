# Follow-up check (prediction written before running it)

## What the main run showed

The changed run PASSED every stage. In the trace, seller-b sent two separate
`delivery` messages (m-8 and m-9) for `order-buyer-1-1`, and the buyer paid
3590 cents once. That is 4 widgets shipped for a 2-widget order.

## The question

Is the second delivery a real loss of stock, or just an extra message
with no effect? The report cannot answer this: no event records seller stock.

## The check

Give the winning seller (seller-b) exactly enough stock for the two honest
orders: `stock: 10` → `4`. Run this twice, and the stock change is the same
both times:

- `control_stock4.yaml`: the original scenario (duplicate `delivery`) with stock 4
- `changed_stock4.yaml`: my changed scenario (duplicate `purchase_order`) with stock 4

So the only difference between these two runs is the fault kind, as in the main
comparison.

## What I expect

- **Control:** PASSED. Round 1 uses 2 widgets and round 2 uses the last 2.
- **Changed:** round 1 uses all 4 widgets, so seller-b replies `order_rejected`
  ("out of stock") to the round 2 order. The buyer has no handler for
  `order_rejected` (none in `agents.py`), so its second escrow stays held
  and is never released. I expect `settlement` and `duplicate_recognized` to
  fail, because each expects two released orders. I expect `ledger_conserved`
  to still pass, because held escrow is still counted as money.

If the changed run passes, then the extra delivery did not consume stock, and
my reading of `handle_purchase_order` is wrong.

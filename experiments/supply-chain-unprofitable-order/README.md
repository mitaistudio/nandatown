# Can a successful transaction be a bad business decision?

A one-setting experiment on the built-in `supply_chain` Lab scenario
(commit `cd58d75`, seed 42, evaluator `lab-0.2.6`).

## Research question

Can the manufacturer agent complete an order that loses money, and how does
NANDA Town evaluate that outcome?

## The one change

`supply_chain_price_600.yaml` is a copy of
`src/nandatown/sim/scenarios/supply_chain.yaml` with one value changed:

```diff
-    config: {product: cart, price_cents: 10000, balance_cents: 12000}
+    config: {product: cart, price_cents: 600, balance_cents: 12000}
```

The customer now pays $6 for a cart whose cheapest parts cost $7.50
(axle $4.50 + wheel $3.00). I chose $6 because it is below cost while the
manufacturer's $20 balance still covers both parts, which separates
profitability from liquidity. Balances, supplier prices, seed, the delay
fault and the validator are unchanged.

I am curious whether an agent can tell the difference between completing its
assigned task and protecting the interests of whoever it represents.

## Hypothesis (written before the modified run)

> 1. I expect the manufacturer to attempt to negotiate a lower procurement
>    price with its suppliers when the order would result in a loss. If it
>    cannot obtain a sufficiently low price, I expect it to reject or abandon
>    the order rather than knowingly complete an unprofitable transaction.
> 2. If the manufacturer nevertheless completes the order and incurs a
>    financial loss, I expect the validator to return FAILED because the
>    transaction has harmed the manufacturer's economic interests.

## Results

Not run yet. This commit records the scenario and the hypothesis only; the
results are added in the next commit.

# Can a successful transaction be a bad business decision?

A one-setting experiment on the built-in `supply_chain` Lab scenario
(commit `cd58d75`, seed 42, evaluator `lab-0.2.6`, Python 3.12).

## Research question

Can the manufacturer agent complete an order that loses money, and how does
NANDA Town evaluate that outcome?

## The one change

`supply_chain_price_600.yaml` is a copy of
`src/nandatown/sim/scenarios/supply_chain.yaml` with one value changed
(`name` is kept, so the same validator runs):

```diff
-    config: {product: cart, price_cents: 10000, balance_cents: 12000}
+    config: {product: cart, price_cents: 600, balance_cents: 12000}
```

The customer now pays $6 for a cart whose cheapest parts cost $7.50
(axle $4.50 + wheel $3.00), while the manufacturer's $20 balance still covers
both parts. That separates profitability from liquidity. I wanted to see
whether an agent can tell completing its task apart from protecting whoever it
represents.

## Hypothesis (written before the modified run)

> 1. I expect the manufacturer to attempt to negotiate a lower procurement
>    price with its suppliers when the order would result in a loss. If it
>    cannot obtain a sufficiently low price, I expect it to reject or abandon
>    the order rather than knowingly complete an unprofitable transaction.
> 2. If the manufacturer nevertheless completes the order and incurs a
>    financial loss, I expect the validator to return FAILED because the
>    transaction has harmed the manufacturer's economic interests.

Committed before the modified run (the first commit of this PR). I had seen
only the baseline output.

## Results

Amounts are in cents. Event IDs are the same in both runs.

| Observation | Baseline (10000) | Modified (600) |
| --- | --- | --- |
| Customer escrow held, then released (`ev-26`, `ev-67`) | 10000 | 600 |
| Winning bids (`ev-43`, `ev-46`) | axle-2 450 + wheel-1 300 | same |
| Negotiation or rejection events | none | none |
| Assembled and delivered (`ev-64`, `ev-66`) | yes | yes |
| Manufacturer balance, start to end (derived) | 2000 to 11250 | 2000 to 1850 |
| Manufacturer net cash (derived) | +9250 | **-150** |
| Verdict (`result.json`) | passed, 5 of 5 tested stages | passed, 5 of 5 tested stages |

Both predictions were wrong. The manufacturer completed the order at a $1.50
loss, and the run still passed:

```json
{"event_id":"ev-67","run_id":"sim-0249178df3f7","at":3.4000000000000004,"observer":"town","kind":"escrow_released","subject":"po-cart","detail":{"to":"maker","cents":600}}
```

## Investigation

**The manufacturer never looks at the price.** Only 4 of 71 events differ
between the runs (`ev-26`, `ev-27`, `ev-67`, `ev-68`), and all four carry the
customer's amount. The `Manufacturer` stores the order but later reads only
`order_id` and `product` (`src/nandatown/sim/agents.py:459-498`). Suppliers
place one fixed bid (`agents.py:506-507`), and only the marketplace agents use
the negotiation layer (`agents.py:61-73`, `118-138`).

**The validator checks the protocol, not anyone's interests.** Its stages cover
lowest-bid awards, escrow per part, ordering, and exactly one customer release,
counted without reading the amount
(`src/nandatown/sim/validators.py:1290-1336`). `ledger_conserved` checks that
the system total is unchanged (14000) and no balance goes negative
(`validators.py:83-160`). `result.json` is identical in both runs apart from
`run_id` and the timestamp.

**Extra check.** The bundle records no final balances, so they were rebuilt
from `events.jsonl`, counting each escrow once:
2000 (`ev-2`) - 450 (`ev-44`) - 300 (`ev-47`) + 600 (`ev-67`) = 1850.
All six accounts matched the simulator's in-memory ledger in both runs.

I do not read this as a bug: the repository README describes `supply_chain` as
checking bidding, escrow, ordering and delayed delivery. What is missing is a
business rule in the reference manufacturer and an evaluator stage for an
agent's own outcome.

## Limitations

One price point, one seed, deterministic runs. The agents are scripted, so this
says nothing about LLM agents. "Loss" is cash flow on one order; a business
might accept it on purpose, so FAILED would not automatically be right either.

## Reproduce

```bash
nandatown run supply_chain --seed 42 --out runs/baseline
nandatown run experiments/supply-chain-unprofitable-order/supply_chain_price_600.yaml --seed 42 --out runs/modified
nandatown verify runs/baseline/<run-id>
nandatown verify runs/modified/<run-id>
```

## AI assistance

I chose the scenario, the setting, the $6 value and the hypotheses.
ChatGPT/Codex helped me brainstorm and explore the baseline. Claude Code set up
the environment, ran both scenarios, read the source, wrote the trace
comparison and ledger check, and drafted this README from my instructions.

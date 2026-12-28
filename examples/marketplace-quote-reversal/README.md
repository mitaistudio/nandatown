# Can a lower quote make the buyer pay more?

The buyer picks a seller before negotiating. I wanted to see what happens when the cheapest opening quote and the cheapest final deal come from different sellers.

Only seller A's `ask_cents` changes, from 2100 to 1994. That puts A one cent below B's opening quote. The seed (42), price floors, quantities, buyer policy and delivery fault stay fixed. I expected the buyer to switch to A and pay more because A would never accept B's previous deal.

| Run | Opening quotes (A / B) | Seller chosen | Paid per unit | Total for four units |
| --- | --- | --- | --- | --- |
| Built-in | $21.00 / $19.95 | B | $17.95 | $71.80 |
| Lower quote | $19.94 / $19.95 | A | $18.00 | $72.00 |

In the changed run, the buyer offered 1,595 cents. The midpoint with A's quote rounds down to 1,794 cents, but A's floor raised its counteroffer to 1,800. The buyer accepted. On the next order it asked only A for a quote (`events.jsonl`, ev-43).

Both runs passed. To check for double billing, I compared the two escrow releases (ev-36 and ev-60) with the duplicate delivery (ev-34). The buyer recognized the duplicate (ev-42). Each order settled once, for 3,590 cents in the baseline and 3,600 in the variant.

The first purchase already cost more. Memory carried that choice forward. These runs cannot tell us whether asking both sellers again would change the outcome with fixed prices.

## Reproduce

From the repository root with NANDA Town installed, run

```sh
nandatown run marketplace --out runs/baseline
nandatown run examples/marketplace-quote-reversal/marketplace.yaml --out runs/variant
```

Tested at `cd58d758b902d5091d131b85603f1787ad692a11`. Run `nandatown verify` on each output bundle and compare ev-17, ev-19, ev-23, ev-26 and ev-29 for the first negotiation.

## AI assistance

I asked how the way agents combine individual contributions affects the group's result. Codex suggested this marketplace test and the one-cent undercut. I chose that experiment before the changed run. Codex ran the simulator, checked the traces and helped write this example.

# Who wins when two eligible bids tie?

In the built-in Auction scenario, Bidder X offers 700 cents before Bidder Y offers 900. Raising only Bidder X’s valuation to 900 creates a tie. The pre-run prediction was that Bidder X would win because it bid first and the seller would still collect 900 cents.

| Seed 42 trace | Original | Equal bids |
| --- | --- | --- |
| First behavioral difference, ev-25 | Bidder X sends 700 | Bidder X sends 900 |
| Accepted bids, ev-27 and ev-30 | Bidder X 700, then Bidder Y 900 | Bidder X 900, then Bidder Y 900 |
| Award, ev-31 | Bidder Y at 900 | Bidder X at 900 |
| Payment, ev-37 | Bidder Y pays 900 | Bidder X pays 900 |
| Delivery, ev-47 | item goes to Bidder Y | item goes to Bidder X |

The seller collected the same amount, but a different bidder received the item. The 950-cent bid arrived after closing in both runs (ev-52).

The primary comparison alone leaves two explanations open. For a separate diagnostic, delay Bidder X’s tied bid until after Bidder Y’s. At 1.9, Bidder Y bid 900. At 2.2, Bidder X bid 900. At 3.5, Bidder X still won. At the pinned revision, lines 53–55 of src/nandatown/layers/coordination.py sort by amount and then bidder name. The original prediction got the winner right for the wrong reason. This finding applies to the scripted auction at this revision.

## Reproduce

From the repository root at cd58d758b902d5091d131b85603f1787ad692a11 with the two files from this contribution present, install the package in a Python 3.11+ virtual environment. Run these commands in a fresh output directory.

```sh
python -m pip install .
nandatown run auction --seed 42 --out runs/baseline
nandatown run examples/auction-tie-review/auction-tie.yaml --seed 42 --out runs/tie
sed 's/valuation_cents: 900, bid_delay: 1.0/valuation_cents: 900, bid_delay: 1.5/' examples/auction-tie-review/auction-tie.yaml > runs/order-check.yaml
nandatown run runs/order-check.yaml --seed 42 --out runs/order-check
for bundle in runs/baseline/sim-* runs/tie/sim-* runs/order-check/sim-*; do nandatown verify "$bundle"; done
```

Open `events.jsonl` in each bundle. The event IDs above match the line numbers in the saved traces.

**AI assistance.** I asked OpenAI Codex to be my thinking partner, critique my thinking and ideas, and help me develop the experiment.

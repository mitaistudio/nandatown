# Who owns this sale? Two auctioneers, one print

**Finding:** With two auctioneers selling the same print, the town refused the duplicate bids but allowed the duplicate payment. When I made both sales legitimate, the run received a worse verdict.

## What I changed

I copied the built-in `auction` scenario and went from one auctioneer to two. `auctioneer-2` is identical to `auctioneer` except for its name, so both sell `print-001`. Seed 42, bidders, bids, closing time, and all layers stayed the same.

**Why:** In consulting, I saw a lot of confusion over who owned particular items, especially in procurement. I wanted to know whether anything checks ownership when agents do the buying and selling.

## What I predicted

I wrote my predictions before each run: [prediction.txt](prediction.txt) and [prediction-followup.txt](prediction-followup.txt).

I expected `print-001` to sell twice, `bidder-y` to pay $18.00, and every check to pass. I was right about the first two and wrong about the third.

## Results

| | Baseline | Same item | Different items (follow-up) |
|---|---|---|---|
| Auctioneers | 1 | 2 | 2 |
| Items for sale | `print-001` | `print-001`, offered twice | `print-001`, `print-002` |
| `bidder-y` pays | $9.00 | $18.00 | $18.00 |
| Bids refused as duplicates | 0 | 2 | 0 |
| Sensible outcome? | Yes | No, one print paid for twice | Yes, two prints and two payments |
| **Verdict** | **PASSED** | **INCOMPLETE** | **FAILED** |
| Run | `sim-7df06195d1d1` | `sim-e337012426bd` | `sim-a3d52a0478b4` |

Key events in the same-item run:

- `ev-41`, `ev-47`: the second set of bids is refused as "duplicate bid"
- `ev-48`, `ev-53`: the print is awarded twice, and both awards are recorded under `auctioneer-2`
- `ev-59`, `ev-68`: `bidder-y` pays $9.00 to each auctioneer

## What I investigated

**Did the shared item name cause the problem?** I gave `auctioneer-2` a different item, `print-002`. The duplicate-bid refusals disappeared, so the shared name caused those. `bidder-y` still paid $18.00, but now for two items.

**Why did the sensible run fail?** The checks assume a single auction. The bidding check expects exactly two on-time bids, and two auctions produce four. The settlement check requires exactly one auctioneer, so it was inconclusive in both two-auctioneer runs.

**Why does `auctioneer-2` own both awards?** Both auctions use the ID `auction-print-001`. The second announcement replaces the first in `src/nandatown/layers/coordination.py`, line 25.

## Limitations

- One seed, with scripted bidders that never question a second invitation.
- The scenario has no stock or ownership field. Treating `print-001` as one unique item is my assumption.
- The follow-up changes a second value, the item name, on top of the added auctioneer.

## Reproduce

Base commit: `cd58d75`

```
nandatown run auction
nandatown run examples/two-auctioneers/auction.yaml
nandatown run examples/two-auctioneers/auction-followup.yaml
```

Full reports: [baseline](report-baseline.txt), [same item](report-same-item.txt), [different items](report-different-items.txt).

## AI and other help

I used Claude to understand the repository, suggest experiment ideas, and draft this README. It tested the setups before I ran them, told me it had, and withheld the results until I had made each prediction. I chose the experiment, wrote the predictions, ran all three versions, and reviewed the output.

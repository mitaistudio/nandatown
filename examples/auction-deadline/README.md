# How the auction deadline changes the winner

This experiment uses the built-in auction at [course commit cd58d75](https://github.com/mitaistudio/nandatown/commit/cd58d758b902d5091d131b85603f1787ad692a11).
The [variant](auction.yaml) changes only the auctioneer's close window from
3.0 to 7.0 simulated seconds. The seed (42), agents, bid values, bid delays,
balances, protocol layers, and all other scenario settings are fixed.

## Prediction

Zac chose to test the auction deadline. Codex selected the 7.0-second value
and [recorded the hypothesis](https://github.com/zacbaylis/nandatown/commit/32c2b0ada874a655664a7c742ffa0128208705fc)
before either run. After receiving the auction announcement, the highest
bidder waits 6.0 simulated seconds before sending its 950-cent bid. A wider
window should let it arrive in time. The prediction was that bidder-late would
replace bidder-y (900 cents) as the winner, with one payment and one delivery
to the winner per run. The stock bidding check was expected to flag the
extended case because it expects exactly two accepted bids and a rejection.

## Results

| Window | Bids accepted | Winner | Settled payment to auctioneer | Item delivered to | Town verdict |
| --- | ---: | --- | --- | --- | --- |
| 3.0 simulated seconds | 2 of 3 | bidder-y | One, 900 cents | bidder-y | Passed |
| 7.0 simulated seconds | 3 of 3 | bidder-late | One, 950 cents | bidder-late | Failed at bidding |

The [baseline events](baseline-events.jsonl#L4-L9) and
[extended events](extended-events.jsonl#L4-L9) are verbatim excerpts from the
original bundles. Matching the send and delivery by message ID shows that the
950-cent bid arrived at 6.7 simulated seconds in both runs, rounded to one
decimal. Both auctions opened at 0.5, so `close_after` moved the cutoff
from 3.5 to 7.5. Baseline event `ev-52` records the rejection with reason
`task closed`. Extended events `ev-33` and `ev-34` record the accepted
bid and the 950-cent award. The excerpts also show payment and delivery for
each winner (baseline `ev-37` and `ev-47`, extended `ev-40` and `ev-50`).

The [bidding check](https://github.com/mitaistudio/nandatown/blob/cd58d758b902d5091d131b85603f1787ad692a11/src/nandatown/sim/validators.py#L1072-L1077)
checks the built-in example's expected bid count and rejection. Its predicate
explains the failed verdict even though award, settlement, and delivery all
passed. One seeded run per condition with scripted bids and fixed simulated
latency gives no estimate of real-time bidding reliability.

## Reproduce

From the PR checkout with NANDA Town installed (`python -m pip install -e .` in
a Python 3.11+ virtual environment), run:

```sh
(
  set -eu
  scratch=$(mktemp -d)
  export NANDATOWN_HOME="$scratch/home"
  nandatown run auction --seed 42 --out "$scratch/baseline"
  status=0
  nandatown run examples/auction-deadline/auction.yaml --seed 42 --out "$scratch/extended" || status=$?
  # The expected Failed verdict exits 1 and still writes an evidence bundle.
  test "$status" -eq 1
  nandatown verify "$scratch"/baseline/sim-*
  nandatown verify "$scratch"/extended/sim-*
)
```

Both original bundles verified on Python 3.13.15 with evaluator
`lab-0.2.6`. Verification checks the bundle hashes and reproduces the recorded
verdict. The stage results are in `result.json` and the full trace is in
`events.jsonl`.

## Help used

Codex set up the fork, prepared the variant, ran and checked both simulations,
and drafted this README with reference to NANDA Town's docs and source.
Claude reviewed the evidence and suggested making the cutoff calculation
and rounding explicit.

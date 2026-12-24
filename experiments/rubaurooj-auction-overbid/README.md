# Auction: what happens when the winner bids more than it has?

**Author:** Ruba (rubaurooj) · **Scenario:** `auction` (Lab) · **Commit:** `cd58d758b902d5091d131b85603f1787ad692a11`

## The change

One setting in `auction_overbid.yaml` differs from `src/nandatown/sim/scenarios/auction.yaml`:

```diff
-    config: {valuation_cents: 900, bid_delay: 1.2, balance_cents: 2000}
+    config: {valuation_cents: 2500, bid_delay: 1.2, balance_cents: 2000}
```

bidder-y's bid goes from 900 to 2500 cents, more than its 2000-cent balance. Everything else is unchanged: seed 42, default layers, the other bidders, balances, and the 3.0s close time.

**Why:** it asks a counterparty-risk question. What happens when the winning agent commits to money it doesn't have?

## Hypothesis (recorded before running)

See `PREDICTION.txt`. I expected the bid to be checked against the bidder's balance and capped at 2000. bidder-y would then still beat bidder-x's 700 (the late bid is void) and win.

## Result

| | Baseline (bid 900) | Changed (bid 2500) |
|---|---|---|
| Bid accepted | yes, 900 (ev-30) | yes, 2500, with no balance check (ev-30) |
| Award | bidder-y at 900 (ev-31) | bidder-y at 2500 (ev-31) |
| Payment | `payment_settled` 900 (ev-37) | `payment_rejected`, "insufficient funds" (ev-37) |
| Run | PASSED, 6 of 7 stages passed (privacy not tested), 53 events | aborted with `PaymentError: bidder-y lacks 2500` after 37 events |
| Evidence bundle | written | **none written**, so there is no report and no verdict |

The hypothesis was partly right: bidder-y still won. It was wrong about the balance check, because none exists at bidding time. The ledger refused the payment correctly, but the run then crashed instead of reporting a failure.

## Investigation

**Boundary check:** I reran with bids of 2000 and 2001. A bid of 2000 PASSED; 2001 crashed with the same error (`evidence/boundary_check.txt`). The cause is specifically bidding above the balance.

**Code path:**
- `src/nandatown/sim/agents.py:290`: the bidder sends its valuation as the bid without checking its balance.
- `src/nandatown/layers/coordination.py:30-40`: `bid()` rejects only bids that are late or duplicated.
- `src/nandatown/layers/payments.py:53-54`: the ledger emits `payment_rejected`, then raises `PaymentError`.
- `src/nandatown/sim/agents.py:294`: `handle_auction_won` does not catch the error.
- `src/nandatown/sim/runner.py:81`: `engine.run()` raises, so the bundle (`write_bundle`, line 113) is never written.

**Conclusion:** no money moved illegally, because the money layer worked. But an unpaid winner turns a failed auction into a run with no evidence at all, and the item is never offered to the runner-up.

**Limitations:**
- This is one seed with scripted reference agents.
- I ran it in a sandbox that could not install `httpx`. A placeholder module, kept outside the repo, stood in for it. Town uses httpx only to scrub URLs in reports, and no Lab code path here parses URLs.

## Files

- `auction_overbid.yaml`: the changed scenario.
- `PREDICTION.txt`: the hypothesis, recorded before the run.
- `inspect_trace.py`: replays a scenario and prints its key events even when the run crashes, because `nandatown run` saves nothing in that case.
- `evidence/`: the baseline report, the changed-run output, both traces, and the boundary check.

To reproduce:
```
nandatown run auction
nandatown run experiments/rubaurooj-auction-overbid/auction_overbid.yaml
python experiments/rubaurooj-auction-overbid/inspect_trace.py experiments/rubaurooj-auction-overbid/auction_overbid.yaml
```

## Use of AI and other help

I used Claude (Anthropic) for most of the execution. It cloned the repo, ran the baseline, changed, and boundary runs, read the source, wrote `inspect_trace.py`, suggested experiment options, and drafted this README.

I chose the scenario and the setting from those options, wrote my prediction before the run, and reviewed the traces and this write-up. I personally checked ev-30 (bid of 2500) and ev-37 (`payment_rejected`) in `evidence/changed_trace.txt`.

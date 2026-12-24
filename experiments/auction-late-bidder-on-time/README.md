# Auction experiment: what happens if the "late" bidder isn't late?

Scenario: `auction` (seed 42), on mitaistudio/nandatown commit `cd58d75`.

## What I changed

I changed one line: `bidder-late`'s `bid_delay` from **6.0 to 2.0**. That's the only difference from
`src/nandatown/sim/scenarios/auction.yaml` (my copy is `auction_late_bidder_on_time.yaml`).
Seed, `close_after: 3.0`, valuations, balances, layers and the scenario name all stay the same.

When I ran the baseline, I noticed the "late bid rejected" check only passes because one bidder is
*scripted* to show up late. So I wanted to know: if that bidder (who also has the highest valuation)
comes in on time, does the auction still work, and what does the checker say?

My prediction, written before the second run (see `PREDICTION.md`):
- bidder-late bids around t=2.7 (2.0 delay + the ~0.7s I saw in the baseline), before the 3.0 close
- bidder-late wins and pays 950; money is still conserved
- the `bidding` stage probably won't pass cleanly, maybe "insufficient evidence", since nobody is late anymore

## What happened

| | Baseline (`sim-4d4dde7d0c14`) | Changed (`sim-84134fbf12f8`) |
|---|---|---|
| Bids | x 700 @1.7, y 900 @1.9 | x 700 @1.7, y 900 @1.9, late 950 @2.7 |
| Rejected | late 950 @6.7, "task closed" | nothing |
| Winner / paid | bidder-y, 900 | bidder-late, 950 |
| Stages passed | 6 of 6 (privacy not tested) | 5 of 6, `bidding` failed |
| Verdict | PASSED | FAILED |

From `evidence/changed-events.jsonl`, line 34:

```
"kind":"task_awarded" ... "winner":"bidder-late","cents":950,"rule":"highest","bids":{"bidder-late":950,"bidder-x":700,"bidder-y":900}
```

So the auction did the right thing. The highest on-time bid won, there was one payment, and all 6000 cents
were still there. But the run is marked FAILED.

## Why it failed (what surprised me)

I expected "insufficient evidence", not a hard fail, so I looked at the validator
(`src/nandatown/sim/validators.py`, around lines 1072-1077):

```python
stages.append(_check(
    "bidding", len(bids) == 2 and bool(rejected), ...
    "expected two on-time bids and the late bid rejected"))
```

It checks for exactly 2 bids and at least 1 rejection. That's the shape of this specific scenario, not the
actual rule (bids before close count, bids after close get rejected). So three valid on-time bids = fail.
I ran `nandatown verify` on both bundles and both verified, so the run itself is fine. It's the check.

Another thing I messed up at first: in my first try I also renamed the scenario. That run came back
INCOMPLETE with "no validator registered", because validators are matched by scenario `name`. So I had
accidentally changed two things. I put the name back so `bid_delay` is the only change.

**Limitations:** this is one seed and one deterministic run with scripted bidders. I didn't try writing a
timing-based check (comparing each bid's time to the close time), but that seems like the fix.

## How to reproduce

```
nandatown run auction --seed 42
nandatown run experiments/auction-late-bidder-on-time/auction_late_bidder_on_time.yaml --seed 42
nandatown verify runs/<run id>
```

`evidence/` has the report and events file from both runs.

## AI use

I used Claude (Anthropic, in Cowork). It installed Town, ran both scenarios, found the validator code, and
helped draft the prediction and this README. I picked this experiment from a couple of options, OK'd the
prediction before the changed run, and checked the events and reports myself.

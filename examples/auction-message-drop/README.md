# What happens to the auction scenario when messages start dropping?

Roshan Patel, MIT MFin (AI Studio)

## Part A: the scenario

I ran the built-in auction scenario (`nest run auction`): one auctioneer,
19 bidders, 5 rounds, seed 42. Each round the auctioneer announces an item
to every bidder, each bidder sends back a bid, and the auctioneer tells
everyone who won. The baseline run is clean. There are 610 trace events,
all 5 items sell, and the mean winning price is 136.4. Running it twice
produces byte-identical traces, so the run is fully deterministic.

## Part B: the experiment

I changed one setting in the `failures` block and nothing else:

```diff
 failures:
-  message_drop: 0.0
+  message_drop: 0.25
```

I picked this setting because it comes with a clear economic prediction.
When announcements get dropped, some bidders never hear about the item.
When bids get dropped, the auctioneer never sees them. Either way each item
faces less competition, and less competition should mean lower clearing
prices.

What I wrote down before running it:

1. Receives should be about 75% of sends.
2. Effective bidders per item should fall from 19 to about 10.7, since an
   announcement and its bid both have to survive (19 x 0.75 x 0.75).
3. Mean winning price drops below 136.4 and some winners change.
4. A winner might occasionally not find out they won, if the win
   notification itself gets dropped.
5. Runs stay deterministic, since failure injection uses its own RNG.

## Result

| | baseline | drop = 0.25 |
|---|---|---|
| sends | 285 | 28 |
| receives | 285 | 16 |
| dropped | 0 | 12 |
| auctions completed | 5/5 | 0/5 |
| mean winning price | 136.4 | no winners |

My hypothesis was wrong. The auction froze in round 1 and never sold a
single item, so predictions 2 and 3 never came into play. The protocol
fails on liveness before it can fail on efficiency. Prediction 5 held, and
two runs at the same seed produced identical files.

## Investigation

The cause is in `packages/nest-core/nest_core/scenarios_builtin/auction.py`.
The auctioneer only closes a round once it has bids from all 19 bidders:

```python
if len(self._bids) >= self._num_bidders:
```

There is no timeout and no retry. Lose one announcement or one bid and the
round can never close, so the whole run hangs until the tick budget runs
out. At a 25% drop rate, the odds that a round gets all 38 of its messages
through are 0.75^38, about 1 in 50,000.

One number in the first run bothered me. Twelve of 28 messages dropped is a
43% realized rate, close enough to 1 - 0.75^2 that I suspected the drop was
being applied twice, once on send and once on delivery. Reading the
simulator source ruled that out. `_should_drop` runs a single time per
delivery, and getting 12 or more drops out of 28 at p = 0.25 has
probability around 3%, so this was an unlucky seed. The sweep below, with
about 1,400 sends, converged to the configured rates.

To see how little loss it takes to break the auction, I swept drop rates
with 10 seeds each (`sweep.py`):

| message_drop | seeds finishing all 5 rounds | realized drop rate |
|---|---|---|
| 0.005 | 4/10 | 0.007 |
| 0.01 | 3/10 | 0.009 |
| 0.02 | 0/10 | 0.022 |
| 0.05 | 0/10 | 0.052 |
| 0.25 | 0/10 | 0.297 |

This matches theory. A full run needs roughly 190 messages to survive in
sequence (5 rounds x 38), so the completion probability is about
(1-p)^190: 39% at half a percent loss, 2% at two percent loss.

In short, this auction protocol is all or nothing under message loss, and
even 0.5% loss kills most runs. The fix would be a bid deadline at the
auctioneer, closing each round with whatever bids have arrived. With that
in place, message loss would thin out competition and soften prices, which
is the gradual degradation I originally predicted.

## Reproducing

```bash
uv sync --all-extras
uv run nest run auction
uv run nest run examples/auction-message-drop/auction_drop25.yaml
python3 examples/auction-message-drop/sweep.py
```

## Help used

I worked on this with an AI coding assistant, which helped run the
simulations, read through the simulator source, and edit this writeup. The
scenario choice, the hypothesis, and the conclusions are my own.

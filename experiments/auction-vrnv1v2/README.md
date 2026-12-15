# Auction experiment: A bid at the deadline

## Baseline

I ran the built-in `auction` scenario with seed `42` at commit cd58d758b902d5091d131b85603f1787ad692a11.
Three bidders competed for a print. The auction closed at 3.5 simulated seconds,
and `bidder-y` won and paid $9.00 (`ev-31` and `ev-37`). `bidder-late` offered
$9.50, the highest bid, but it arrived at 6.7 seconds and was rejected because
the auction had already closed (`ev-52`).

## What I changed and why

I changed `bidder-late`’s `bid_delay` from `6.0` to `2.8` seconds. I kept the
seed, the auction’s closing timer, and all other settings fixed.

In the baseline, bidders heard about the auction at 0.6 seconds, and their bids
took another 0.1 seconds to reach the auctioneer after they sent them. With
the new delay, I expect the $9.50 bid to arrive at about 3.5 seconds, right
when the auction closes. I wanted to see which the simulator handles first:
the incoming bid or the close.

## Hypothesis before the modified run

I expect the auction to close first because the closing timer was set before
the $9.50 bid was sent. If the simulator handles events with the same timestamp
in the order they were scheduled, it should reject the $9.50 bid as closed.
That would leave `bidder-y` as the winner and the only bidder charged, at $9.00.

I expect the winner, payment, and late-bid checks to stay the same. The change
I expect to see in the log is when the $9.50 bid gets rejected: near 3.5 seconds
instead of 6.7 seconds.
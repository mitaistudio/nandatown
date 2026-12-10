# How the auction deadline changes the winner

## Prediction recorded before either run

Zac chose the built-in auction. With Codex's help, the experiment changes the
auctioneer's close window from 3.0 to 7.0 simulated time units. The course
revision, seed (42), participants, bid values, bid delays, balances, layers,
and all other scenario settings stay fixed.

The third bidder has the highest configured bid (950 cents) and waits 6.0 time
units before sending it. I expect its bid to arrive after the original cutoff
and before the extended cutoff. The winner should change from bidder-y
(900 cents) to bidder-late (950 cents), with one settlement at the winning
price and delivery to the winner in each run. I expect the stock bidding
check to flag the extended run because it expects two accepted bids and a
rejection.

# Auction tie experiment

This pull request adds two scenarios that test what happens when two bids in an auction are equal.

## What I changed

Both files are copies of the auction (auction.yaml). Each changes one setting.

1. auction_tie.yaml
   bidder-x's valuation_cents goes from 700 to 900, so bidder-x and bidder-y both bid 900 cents.

2. auction_tie_earlier_bid_y.yaml
   Same as the tie file, plus bidder-y's bid_delay goes from 1.2 to 0.8, so bidder-y's bid now arrives before bidder-x's.

## How to run it

```
nandatown run examples/auction_tie.yaml
nandatown run examples/auction_tie_earlier_bid_y.yaml
```

Note: the report still says "Scenario: auction" because both files keep the original name inside.

## What I predicted

I predicted that bidder-x would win the tie, because its bid arrives first and its name comes first alphabetically. I wrote this down before running it.

## What happened

Original auction run (bids of 700 and 900), the award code in events.jsonl (ev-31) is:

```
{"winner":"bidder-y","cents":900,"rule":"highest","bids":{"bidder-x":700,"bidder-y":900}}
```

Tie run (bids of 900 and 900), here bidder-x won instead:

```
{"winner":"bidder-x","cents":900,"rule":"highest","bids":{"bidder-x":900,"bidder-y":900}}
```

Earlier-bid run (bidder-y's bid arrives first, at 1.5s vs 1.7s): bidder-x still won, paying 900.

All three runs passed 6 of the 7 checks (privacy is not tested). Total money stayed at 6000 cents and the late bid was rejected each time.

## What I learned

When bids tie, bid timing is not a factor in deciding the winner. The code sorts by amount then by bidder name (src/nandatown/layers/coordination.py, lines 52 to 55), so the name that comes first alphabetically wins. My prediction that bidder-x would win was right, but one of my reasons was wrong. I assumed the earlier bid would win, and that it would take priority over the alphabetical order of the bidders' names.

## Limits

I tested one kind of tie between two bidders, with one seed. I did not test with other names or more bidders.

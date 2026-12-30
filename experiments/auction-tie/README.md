# Auction Experiment: How Does NandaTown Resolve Tied Bids?

## Experiment Setup

- Scenario: auction
- NandaTown commit: cd58d758b902d5091d131b85603f1787ad692a11
- Seed: 42

## Research Question

When two bidders submit identical winning bids at different
times, how does NandaTown determine the winner and ensure
that only the winning bidder pays?

## Proposed Change

Change bidder-x's valuation_cents from 700 to 900.
All other configuration settings are held constant.

## Original Hypothesis

I predict that bidder-x will win the auction because it
submits its bid earlier than bidder-y.

I also expect bidder-x to make exactly one payment of
900 cents to the auctioneer, while the losing bidders
will incur no charges.

## Results

## Investigation

## Limitations

## AI Tools and Assistance

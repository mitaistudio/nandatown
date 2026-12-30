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
### Baseline Results

- Run ID: sim-970a4b2f383b
- Seed: 42
- Verdict: PASSED
- Duration: 6.7 logical seconds
- Events recorded: 53
- Applicable validation stages passed: 6/6

| Event ID | Time (s) | Observation |
|---|---:|---|
| ev-27 | 1.7 | bidder-x submitted 700 cents |
| ev-30 | 1.9 | bidder-y submitted 900 cents |
| ev-31 | 3.5 | bidder-y won at 900 cents |
| ev-37 | 3.6 | bidder-y paid the auctioneer 900 cents |
| ev-47 | 3.8 | Item delivered to bidder-y |
| ev-52 | 6.7 | Late bid of 950 cents rejected |

Although bidder-x submitted its bid 0.2 logical seconds
earlier than bidder-y, bidder-y won because it submitted
the highest eligible bid.

I compared the award and settlement records and confirmed
that the recorded winner matched the payer and that the
payment amount matched the awarded amount.
## Investigation

## Limitations

## AI Tools and Assistance

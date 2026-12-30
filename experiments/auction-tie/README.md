# Auction Experiment: How Does NandaTown Resolve Tied Bids?

## Experiment Setup

- Scenario: auction
- NandaTown commit: cd58d758b902d5091d131b85603f1787ad692a11
- Seed: 42

## Research Question

When two bidders submit identical winning bids at different times, how does NandaTown determine the winner and ensure that only the winning bidder pays?

## Proposed Change

Change bidder-x's valuation_cents from 700 to 900 and held all other configuration settings constant.

## Original Hypothesis

I predict that bidder-x will win the auction because it submits its bid earlier than bidder-y.

I also expect bidder-x to make exactly one payment of 900 cents to the auctioneer, while the losing bidders will incur no charges.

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

In the baseline scneario, bidder-y won because it submitted the highest eligible bid.

I compared the award and settlement records and confirmed that the recorded winner matched the payer and that the payment amount matched the awarded amount.

### Tied Bid Results

- Run ID: sim-189b4b59fb52
- Seed: 42
- Changed setting: bidder-x's valuation_cents increased from 700 to 900

| Event ID | Time (s) | Observation |
|---|---:|---|
| ev-27 | 1.7 | bidder-x submitted 900 cents |
| ev-30 | 1.9 | bidder-y submitted 900 cents |
| ev-31 | 3.5 | bidder-x won at 900 cents |
| ev-37 | 3.6 | bidder-x paid the auctioneer 900 cents |
| ev-47 | 3.8 | Item delivered to bidder-x |
| ev-52 | 6.7 | Late bid of 950 cents rejected |

Both eligible bidders offered 900 cents. 

The auctioneer awarded the item to bidder-x (ev-31). Bidder-x paid the auctioneer 900 cents (ev-37) and received the item (ev-47).

## Investigation

I predicted the winner and payer correctly. What surprised me was why `bidder-x` won. It bid first **and** its name sorts first. Both explanations can be supported by the trace alone.

When the auction closes, NandaTown calls the `award` method of the `ContractNet` class in `src/nandatown/layers/coordination.py`. The method ranks eligible bids from highest to lowest and uses the bidder’s name to break a tie.

```python
reverse = task["rule"] == "highest"
winner, cents = sorted(task["bids"].items(),
                       key=lambda kv: (-kv[1] if reverse else kv[1],
                                       kv[0]))[0]
```

Here, `kv[1]` is the bid amount and `kv[0]` is the bidder’s name. The negative amount puts higher bids first. Both bids were 900 cents, so Python compared the names to break the tie. Since `bidder-x` sorts alphabetically before `bidder-y`, `[0]` selected `bidder-x` as the winner.

A further check was to switch the `bid_delay` feature between `bidder-x` and `bidder-y` so that `bidder-y`'s bid comes before `bidder-x`'s bid. The winner is still `bidder-x`. This shows the difference in bidding time didn't play a role in deciding who won the bid.

## Limitations

- **Deterministic vs. fair tie-breaking:** Breaking ties alphabetically by agent name (`kv[0]`) ensures deterministic replays in Lab mode, but it is arbitrary and easily gamed in a real multi-agent market (e.g., naming an agent `aaa-bidder` to win every tie). This experiment did not test alternative tie-breaking rules such as earliest-timestamp priority or seeded random selection.

- **Untested failure modes:** Changing a single supported YAML parameter only varies inputs for scripted agents that strictly follow the auction protocol. It does not test more complex failure modes. For example, whether the ledger or auctioneer safely rejects or refunds a payment if a losing tied bidder (`bidder-y`) mistakenly pays before `bidder-x` (which could happen with a buggy or hallucinating LLM agent). Testing that requires custom agent code or a payment-fault plugin rather than a single configuration change.

## AI Tools and Assistance



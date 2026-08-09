# Auction Rounds Experiment

**Author:** ISAI SUAREZ BUENDIA

## Choice

I used NANDA Town's built-in Tier 1 auction scenario. It simulates one auctioneer and 19 scripted bidders. Each round introduces a new item, all bidders submit a bid, and the auctioneer selects the highest bidder.

I changed exactly one behavioral setting in `task.config`:

```yaml
rounds: 5
```

became:

```yaml
rounds: 10
```

I chose this setting because increasing the number of rounds creates more opportunities to participate and win while the bidders continue to operate under limited budgets.

## Hypothesis

Before running the experiment, I expected ten rounds to produce ten completed auctions instead of five and approximately twice as many messages. I expected delivery to remain at 100% because message loss remained at zero.

I also expected later winning bids to reflect two opposing forces: the base price increases in later rounds, but bidders who have already won have less remaining budget.

## Method

I ran the original built-in auction as the baseline:

```bash
nest run auction
nest inspect traces/auction.jsonl
nest report traces/auction.jsonl -o auction-baseline-report.html
```

I then copied the scenario, changed `task.config.rounds` from 5 to 10, and ran the modified version:

```bash
nest run examples/auction-rounds-experiment/auction-10-rounds.yaml
nest inspect traces/auction_10_rounds_experiment.jsonl
nest report traces/auction_10_rounds_experiment.jsonl -o auction-10-rounds-report.html
```

All other behavioral settings remained constant, including the 20 agents, seed 42, agent rules, plugins, failure settings, and duration limit.

## Evidence

| Measurement                | 5-round baseline | 10-round experiment |
| -------------------------- | ---------------: | ------------------: |
| Completed auctions         |                5 |                  10 |
| Total events               |              610 |               1,180 |
| Message events             |              570 |               1,140 |
| Delivery rate              |             100% |                100% |
| Dropped messages           |                0 |                   0 |
| Average winning bid        |            136.4 |               154.0 |
| Unique communication pairs |               19 |                  19 |

The first five winning outcomes were identical in both runs. This is consistent with the scenario's deterministic seed.

The five additional winning bids were 154, 166, 170, 184, and 184, giving them an average of 171.6. All ten rounds had different winners.

The auction-specific validators passed in both runs:

```text
PASS auction_winner_highest
PASS auction_single_winner
PASS auction_all_notified
```

The validators checked five auctions in the baseline and ten in the experiment.

## Investigation of a surprising result

Both metric reports displayed `deal_rate: 0.0000`, which initially appeared to indicate that no auctions had completed.

I investigated this result by running the auction-specific validators and inspecting the raw `won:` events in both traces. These showed that five auctions completed in the baseline and ten completed in the experiment.

The generic deal-rate metric therefore does not appear to treat the auction's `won:` messages as marketplace deals. For this scenario, the auction-specific validators and trace outcomes are more appropriate evidence than `deal_rate`. This demonstrates that a calculated metric can still be misleading when it does not match the protocol being studied.

## Conclusion

The hypothesis was mostly supported. Doubling the number of rounds doubled the completed auctions and message events while delivery remained at 100%. The first five outcomes remained unchanged, while the later rounds generally produced higher winning bids.

The experiment also showed the importance of selecting metrics that match the scenario. A reported deal rate of zero did not mean the auctions failed; the protocol-specific evidence showed that every auction completed correctly.

## Use of AI and other help

I used ChatGPT as an interactive tutor during this assignment. It explained Terminal commands, virtual environments, YAML, NANDA Town traces, metrics, and validators. It helped me formulate the hypothesis, suggested commands for extracting auction outcomes, checked calculations, generated an HTML summary, and helped edit this README.

I selected the auction experiment, ran the commands on my own Mac, edited the scenario, supplied the observed outputs, investigated the results, and made the final decisions about what to include. ChatGPT did not submit the pull request or make changes to the course repository on my behalf.


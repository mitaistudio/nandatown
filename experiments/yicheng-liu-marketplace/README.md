# Marketplace Message-Drop Experiment

## Choice

I chose the built-in `marketplace` scenario, which simulates interactions between buyer and seller agents. I was interested in how communication reliability affects coordination between agents, so I changed exactly one setting:

`failures.message_drop: 0.0 → 0.05`

This gives each outbound message a 5% probability of being dropped.

## Hypothesis

Before running the modified scenario, I expected the delivery rate to decrease because some messages would fail to reach their recipients. I also expected the deal rate to decline because successful marketplace transactions depend on communication between buyers and sellers.

I was particularly interested in whether a 5% message-drop rate would cause a roughly proportional decrease in successful deals or whether small communication failures would have larger downstream effects on coordination.

## Evidence

I first ran the original `marketplace` scenario as a baseline and then ran the modified scenario with a 5% message-drop probability.

| Metric              | Baseline | 5% Message Drop |
| ------------------- | -------: | --------------: |
| Deal rate           |   53.20% |          57.24% |
| Delivery rate       |  100.00% |          94.10% |
| Dropped messages    |        0 |              35 |
| Message count       |    2,000 |           1,151 |
| Rejection rate      |   46.80% |          37.83% |
| Mean rounds to deal |   1.0226 |          1.0115 |
| Unique pairs        |      467 |             286 |

As expected, delivery rate decreased from 100% to 94.1%, and 35 messages were dropped.

However, contrary to my hypothesis, the deal rate increased from 53.2% to 57.24%.

## Investigation

The increase in deal rate was the most surprising result. At the same time, the total message count decreased from 2,000 to 1,151, the number of unique interacting pairs decreased from 467 to 286, and the rejection rate decreased from 46.8% to 37.83%.

One possible explanation is that dropped messages changed which interactions progressed through the marketplace. Some interactions may have ended before reaching the normal negotiation or rejection process, leaving a smaller and potentially more selective set of completed interactions.

I therefore would not interpret this single run as evidence that communication failures improve marketplace performance. As a next step, I would inspect where dropped messages occur in the interaction sequence and repeat the experiment across multiple seeds to determine whether the higher deal rate is consistent or specific to this run.
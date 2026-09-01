# Marketplace Experiment: Reducing Rounds from 10 to 1

## Choice
I used the built-in `marketplace` scenario.

## Change
I changed exactly one setting in `task.config`:

`rounds: 10` → `rounds: 1`

All other settings, including the seed, were kept unchanged.

## Hypothesis
In the baseline run, `mean_rounds_to_deal` was 1.0226, even though the scenario allowed up to 10 rounds. This suggested that most successful trades were completed very early.

I therefore expected that reducing the number of rounds from 10 to 1 would have little effect on the deal rate.

## Evidence

### Baseline: rounds = 10
- Deal rate: 53.2%
- Mean rounds to deal: 1.0226
- Message count: 2000
- Unique pairs: 467
- Delivery rate: 100%

### Experiment: rounds = 1
- Deal rate: 54.0%
- Mean rounds to deal: 1.0000
- Message count: 200
- Unique pairs: 50
- Delivery rate: 100%

## Investigation
The deal rate remained almost unchanged, increasing slightly from 53.2% to 54.0%, while the message count decreased by 90%.

I investigated how `deal_rate` is calculated in `nest_core.metrics`. It is the number of successful `sold:` messages divided by the number of `buy:` requests.

This means the slight increase does not show that one round performs better than ten rounds. It only shows that the success rate of buy requests in the first round happened to be slightly higher than the aggregate success rate across ten rounds.

The more interesting result is that reducing the number of rounds dramatically reduced communication while leaving the success rate per buy request almost unchanged.

## Use of AI / Other Help
I used ChatGPT to help me understand the NEST command-line workflow, interpret the YAML configuration, and investigate the meaning of the reported metrics. I used the experiment results and NEST source code to evaluate the hypothesis and interpret the evidence.

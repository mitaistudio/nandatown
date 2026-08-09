# Reputation Experiment

## Change

I modified the reputation scenario to increase the proportion of malicious agents. Because the original scenario uses explicit role counts, I updated both `task.config.malicious_fraction` and the agent role counts so the experiment reflected the intended population.

## Hypothesis

I expected that increasing the number of malicious agents would reduce communication and produce a less connected interaction network.

## Results

Compared to the baseline (16 honest / 4 malicious):

- Messages: 620 → 600 → 400
- Unique interacting pairs: 101 → 100 → 86

As the proportion of malicious agents increased, the system exchanged fewer messages and the interaction network became less connected.

## Investigation

Initially, changing only `malicious_fraction` produced identical results. I inspected the scenario implementation and found that the computed malicious population was overridden by the explicit role counts in the YAML. After updating those role counts to match the intended experiment, the simulation behaved as expected.

## AI Usage

I used ChatGPT to help understand the NANDA framework, inspect the scenario implementation, interpret my simulation results, and improve the clarity of my write-up.
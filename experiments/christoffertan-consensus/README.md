# Can retrying too quickly create unnecessary messages?

## Motivation and hypothesis

While inspecting the baseline consensus trace, I noticed that a proposal took 0.2 logical seconds to receive an acknowledgement, yet the proposer waited 1.5 seconds before retrying.

I wanted to see what would happen if the retry interval were shorter than the network round-trip time.

Before running the experiment, I expected faster agreement at the cost of additional messages. I expected the proposer to retry requests while their acknowledgements were still in transit.

## Experimental setup

- Scenario: `consensus`
- Commit: `cd58d758b902d5091d131b85603f1787ad692a11`
- Changed setting: `retry_after` from `1.5` to `0.15`
- All other settings remained unchanged, including seed 42,
  three acceptors, and two dropped acknowledgements.

## Reproduction

From the repository root after installation:

```bash
nandatown run consensus
nandatown run experiments/christoffertan-consensus/consensus-fast-retry.yaml
```

## Results

| Metric | Baseline | Modified |
|---|---:|---:|
| Retry interval (s) | 1.50 | 0.15 |
| Retry rounds | 1 | 2 |
| Prepare messages | 5 | 8 |
| Acknowledgements sent | 5 | 8 |
| Commit messages | 3 | 3 |
| Total messages sent | 13 | 19 |
| Time to full agreement (s) | 1.80 | 0.45 |
| Simulation duration (s) | 3.50 | 1.00 |
| Verdict | PASSED | PASSED |

Time to full agreement is measured from the first prepare
message to the last acceptor's `value_committed` event.
Message counts include all `message_sent` events.

Both runs successfully committed `v42` across all three
acceptors. Reducing the retry interval decreased agreement
time by 75% while increasing message volume by 46.2%.

## Investigation

I noticed that two acknowledgements arrived after all three
acceptors had already committed. I traced the messages in
`events.jsonl` to understand why.

| Modified run event | Time (s) | Observation |
|---|---:|---|
| ev-25 | 0.60 | Acceptor 2 sends acknowledgement m-5 |
| ev-29 | 0.65 | Proposer retries all three acceptors |
| ev-33 | 0.70 | Original acknowledgement m-5 arrives |
| ev-40 | 0.80 | Proposer retries Acceptors 1 and 3 |
| ev-44 | 0.85 | Quorum reached |
| ev-62 | 0.95 | Final acceptor commits |
| ev-63, ev-64 | 1.00 | Two additional acknowledgements arrive |

The proposer retried before earlier responses could arrive. These premature retries accounted for three additional prepare messages and three additional acknowledgements.

I also found that simulation duration overstated the time
needed to reach agreement. In the baseline, all acceptors
committed by 2.3 seconds, while the simulation ended at 3.5 seconds.

## Limitation

The simulation uses fixed network latency and does not model congestion from additional traffic. The same improvement may not hold in a larger system with variable network delays.

## AI assistance

I used ChatGPT to understand the consensus implementation,
suggest a retry interval to investigate, interpret the event traces, and help draft this README. I ran both experiments, inspected the outputs, and verified the timing of retries and acknowledgements against the recorded events.
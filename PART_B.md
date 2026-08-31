# Part B — Byzantine Agent Marketplace Experiment

## Question

How does a marketplace perform when a significant fraction of its agents behave in a Byzantine manner?

## Experimental Choice

I changed exactly one supported setting from the original marketplace scenario:

`failures.byzantine_agents: 0.30`

This means that 30% of the 100 agents are placed into Byzantine mode. I chose this setting because it tests a different type of failure from the message-drop experiment in Part A. Instead of messages being lost in transit, Byzantine agents remain in the system but send garbled payloads.

All other scenario settings were kept unchanged, including the seed (`42`), number of agents (`100`), marketplace configuration, and `message_drop` (`0.0`).

## Hypothesis

I expected the 30% Byzantine-agent condition to reduce marketplace performance, particularly the deal rate and success rate, because a substantial portion of the agents would provide corrupted information during interactions.

## Evidence

| Metric              | Original | 30% Byzantine |  Change |
| ------------------- | -------: | ------------: | ------: |
| Deal rate           |   0.5320 |        0.6240 | +0.0920 |
| Delivery rate       |   1.0000 |        1.0000 |  0.0000 |
| Success rate        |   1.0000 |        1.0000 |  0.0000 |
| Message count       |     2000 |           474 |   -1526 |
| Rejection rate      |   0.4680 |        0.2720 | -0.1960 |
| Unique pairs        |      467 |           118 |    -349 |
| Mean rounds to deal |   1.0226 |        1.0000 | -0.0226 |

## Investigation

The result was surprising. Contrary to my hypothesis, the deal rate increased from 0.5320 to 0.6240 when 30% of agents were Byzantine.

However, the higher deal rate occurred alongside a large reduction in communication. Total messages decreased from 2,000 to 474, and unique communicating pairs decreased from 467 to 118. This means the higher deal rate should not be interpreted simply as an improvement in marketplace performance. The population and pattern of interactions changed substantially.

The delivery rate also remained at 1.0000. This is consistent with the distinction between message dropping and Byzantine behavior: a Byzantine message can still be successfully delivered even if its payload is garbled. Thus, delivery does not necessarily imply that the information contained in a message is correct.

The experiment therefore suggests that Byzantine behavior affected the structure and amount of interaction in the marketplace, rather than simply causing a straightforward decrease in successful transactions. Further trace-level analysis would be needed to determine exactly why the number of interactions fell so substantially.

## AI Assistance

I used ChatGPT to understand the NEST CLI commands and scenario schema, formulate the experimental hypothesis, and interpret the resulting metrics. I ran the experiment myself and used the resulting NANDA Town output as the evidence reported here.

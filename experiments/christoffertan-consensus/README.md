# Can retrying too quickly create unnecessary messages?

## Motivation

While inspecting the baseline consensus trace, I noticed that sending a proposal and receiving its acknowledgement took 0.2 logical seconds. However, the proposer waited 1.5 seconds before retrying missing responses. I was curious about what would happen if the retry interval were shorter than the time needed to receive a response.

## Hypothesis

I expect that reducing retry_after from 1.5 to 0.15 seconds will allow the agents to reach agreement faster, but at the cost of sending more messages. The proposer may retry requests while their original acknowledgements are still in transit. I expect all three acceptors to eventually commit the same value.

## Experimental setup

- Scenario: consensus
- Commit: cd58d758b902d5091d131b85603f1787ad692a11
- Changed setting: retry_after (1.5 → 0.15)
- All other scenario settings remain unchanged.
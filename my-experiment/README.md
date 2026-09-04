# NANDA Town Experiment — marketplace / message_drop

**Scenario:** marketplace (50 buyers, 50 sellers)

## Setting changed
`failures.message_drop`: 0.0 → 0.15 (15% of messages dropped in transit)

## Hypothesis (before running)
I expected completed sales to drop by more than 15%, because each deal
requires multiple messages (request, quote, accept, confirm) to go through.
If each message independently has a 15% chance of being lost, the chance
that a whole multi-message deal survives is lower than 85%.

## Before / after
- Baseline: 266 completed sales, all 500 buy requests answered, all
  validators passed (no double-sells, all responded, price agreement).
- With 15% message drop: only 87 completed sales, 32 requests never
  answered, and the `marketplace_all_responded` validator failed.
- Sales dropped by about 67%, far more than the 15% drop rate itself.

## What surprised me and how I investigated
I expected a bigger-than-15% drop, but not this large. I looked directly
at the raw trace for a negotiation where a message was dropped
(correlation ID corr-1: buyer-0 sent to seller-49, message dropped).
There was no follow-up message afterward on that thread — the system does
not retry a dropped message. So any single lost message anywhere in a
multi-step negotiation kills that deal permanently, which is why the
overall effect compounds well past the raw 15% drop rate.

## Tools and help used
Used Claude (Anthropic) to help install nest-core, walk through running
the scenario, and write a short Python snippet to inspect the raw trace
for retry behavior. I chose the setting, wrote the hypothesis, and ran
and interpreted all the actual results myself.

## Next service/agent idea
A retry-with-backoff wrapper for the coordination layer that re-sends a
dropped message a few times before giving up, so scenario authors can
tell apart raw network unreliability from protocol-level resilience.

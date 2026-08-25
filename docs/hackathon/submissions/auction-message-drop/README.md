# Auction message-drop robustness

## Summary

I explored the built-in `auction` scenario in NANDA Town and ran a one-variable experiment on message reliability.

- Scenario: `auction`
- Baseline setting: `failures.message_drop = 0.0`
- Experimental setting: `failures.message_drop = 0.01`

I initially explored changing `task.config.rounds`, but after inspecting the built-in auction implementation I found that `rounds` mostly scales how many auction cycles run. In this scenario, the auctioneer selects the highest bidder once all bids for a round arrive, so increasing `rounds` changes workload more than robustness. I therefore chose `message_drop` for the final experiment because it tests whether the protocol can tolerate missing messages.

## Hypothesis

Before running the experiment, I expected even a small nonzero drop rate to have an outsized effect. The reason is that the auctioneer appears to wait for all bidder responses before it can declare a winner and start the next round. If a single auction announcement or bidder reply is lost, the whole round may fail to close.

## Evidence

### Baseline (`message_drop = 0.0`)

- Total messages: `570`
- Delivery rate: `1.0`
- Winners observed in trace: `5`
- Losers observed in trace: `90`

The baseline run completed all 5 rounds. Reading the trace directly showed one `won:` message per round and `lost:` notifications to the remaining bidders.

### Experimental run (`message_drop = 0.01`)

- Total messages: `73`
- Sends: `37`
- Receives: `36`
- Dropped messages: `1`
- Delivery rate / `success_rate`: `0.9730`
- Winners observed in trace: `0`
- Losers observed in trace: `0`

The key finding was that a single dropped message caused a much larger failure than the nominal 1% drop rate suggests. I checked the raw trace and found that the dropped message was the round-1 auction announcement sent from `auctioneer-0` to `bidder-17`. Because `bidder-17` never received that announcement, it never submitted a bid. The auctioneer then received only 18 bids instead of 19, never selected a winner, never sent any `won:` or `lost:` notifications, and never advanced to round 2.

## Investigation Notes

Two parts of the investigation were important:

1. I explored `rounds` first. Increasing `rounds` from 5 to 10 and then 20 increased message volume and the number of completed auction cycles, but it did not test robustness. That helped me narrow the experiment to a more meaningful knob.
2. I verified the outcome in the trace instead of relying only on the generic metrics. In this codebase, `success_rate` is actually a legacy alias for message delivery rate, not protocol success. That is why the dropped-message run showed `success_rate = 0.9730` even though no auction round completed. I confirmed the real outcome by checking the raw `won:` and `lost:` messages in the trace and by reading the built-in auction implementation.

## What I Learned

This auction protocol is brittle to missing messages. It behaves like a barrier synchronization step: every round depends on all bidder responses arriving. Because of that, one lost announcement can stall the entire protocol rather than causing a proportional degradation.

## Tools Used

- Terminal
- Python virtual environment
- NANDA Town quickstart and scenario-writing documentation
- `nest run`
- `nest inspect`
- `nest report`
- `nest scenarios show`
- `nest scenarios cp`
- AI assistance to interpret outputs, reason about the protocol, and refine the experiment

## Next Service I Would Build

I would build a scenario-aware analysis agent for NANDA Town. It would map each built-in scenario to the right outcome metrics and invariants, then warn when generic metrics are misleading. In this exercise, the most important auction outcome was whether a round actually completed with a winner, but the default report mainly surfaced generic message statistics. A helper that connects trace evidence, scenario logic, and scenario-specific metrics would make NANDA Town easier to use for research, debugging, and onboarding.

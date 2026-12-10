# Supply chain under 5% message loss

Submission for the MIT AI Studio NANDA Town assessment (Fall 2026), Fabian Sedlmayr.

## What I changed

Built-in scenario `supply_chain`, one setting: `failures.message_drop` from `0.0` to `0.05`. Everything else, including `seed: 42`, is unchanged.

## Why this setting

The supply chain is the one built-in scenario where a single item has to survive several hops in sequence (supplier, manufacturer, distributor, retailer). Message loss is the simplest failure that should compound across hops, so it seemed the most direct test of whether the chain has any protection against an imperfect network.

## Hypothesis, written before the run

With 15 items and roughly 60 messages in the baseline, a 5% drop rate should lose about three messages. I expected each lost message to remove one item from the chain, so about 12 of 15 items delivered, `supply_chain_no_lost` failing and `supply_chain_pipeline` still passing.

## Baseline (message_drop 0.0)

- 60 messages sent, 60 received, 0 dropped
- Every agent: sent 15, received 15
- Validators: `supply_chain_pipeline` PASS, `supply_chain_no_lost` PASS (15/15 delivered)

## After the change (message_drop 0.05)

- 52 messages sent, 47 received, 5 dropped
- supplier sent 15 / received 10, manufacturer 14 / 14, distributor 13 / 13, retailer 10 / 10
- Validators: `supply_chain_pipeline` PASS, `supply_chain_no_lost` FAIL: 5 of 15 materials not delivered (round 1: 1 of 3, round 3: 1 of 3, round 4: 1 of 3, round 5: 2 of 3)

## What surprised me

Two things.

The loss was larger than the hypothesis. Five drops instead of three, and 5 items lost instead of 3, so 5% message loss became a 33% delivery failure. The per-agent counts explain the mechanism: a dropped message removes the item and every downstream hop with it, which is why only 52 messages were sent instead of 60. There is no acknowledgement or retry anywhere in the chain. The counts also show the drops were uneven: one on supplier→manufacturer, one on manufacturer→distributor, three on distributor→retailer. With 52 messages, an observed rate of 9.6% against a configured 5% is within small-sample noise for a single seed, and I did not run a multi-seed sweep. PR #16 in this repository looks at the same setting at 0.15 across many seeds.

The pipeline validator stayed green. It checks that all four hops appear in the trace, not that every item completes them, so it cannot tell a healthy chain from one that loses a third of its goods. The two validators measure different things and only `no_lost` catches this failure.

## Reproduce

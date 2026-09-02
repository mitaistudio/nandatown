# NANDA Town Experiment — Supply Chain Message Reliability

## Scenario

I ran the built-in `supply_chain` scenario: a 4-stage chain
(supplier → manufacturer → distributor → retailer), 5 rounds,
3 items ordered per round by default.

## Setting changed & hypothesis

I changed `failures.message_drop` from `0.0` to `0.05`, leaving
`items_per_round` at its default of `3`.

**Hypothesis:** because each stage's message depends on receiving the
previous stage's message, a 5% random drop rate would not simply remove
5% of messages — it would cascade, silencing any downstream messages
that depended on a dropped one. I expected `success_rate` to fall by
more than the raw 5% drop rate.

## Result: before vs. after

| Run | items_per_round | drop rate | message_count | dropped_count | success_rate |
|---|---|---|---|---|---|
| Baseline | 3 | 0.0 | 120 | 0 | 1.0000 |
| **Drop only (primary experiment)** | 3 | 0.05 | 99 | 5 | 0.9038 |

The direct drop rate (5 / 120 ≈ 4.2%) roughly matched the configured
5%, confirming the setting worked as intended. But total message
volume fell by 21 (120 → 99) — over **4x** the 5 messages directly
recorded as dropped.

## Investigating the surprise

I didn't expect the ~4x gap between directly-dropped messages and
total message loss. To check whether this was an artifact of scale, I
isolated the variable by re-running the same 5% drop rate at double
the batch size (`items_per_round: 6`):

| Run | items_per_round | drop rate | message_count | dropped_count | success_rate |
|---|---|---|---|---|---|
| Batch only | 6 | 0.0 | 240 | 0 | 1.0000 |
| Batch + drop | 6 | 0.05 | 207 | 7 | 0.9346 |

At items=6, the cascade ratio was ~4.7x (33 lost vs. 7 directly
dropped) — consistent with the ~4.2x seen at items=3. This ruled out
batch size as the driver and points to the chain's sequential
dependency structure: a single dropped message silences whatever
downstream message was waiting on it, so failures propagate rather
than staying local — a small-scale analog of a real supply-chain
disruption rippling downstream.

## Tools and help used

I used Claude (Anthropic's AI assistant) to set up my local
environment (Homebrew, Python 3.12, a virtual environment),
troubleshoot a Python-version install error, interpret the `nest`
CLI output and metrics, and structure the experiment (isolating one
variable at a time across baseline / drop-only / batch-only / combined
runs). I ran every command and read every result myself.

## What I'd build next

A stage-level capacity/queue plugin, so each agent can only process a
limited number of items per tick. I'd want to test whether a fixed
drop rate produces a stronger cascade under sustained capacity
pressure than in this uncapped simulation, and whether a drop closer
to the supplier is more costly than one near the retailer, since more
downstream stages depend on it.

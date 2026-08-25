# Supply chain: a 25% Byzantine fraction never costs 25%

**Scenario:** `supply_chain` · **Setting changed:** `failures.byzantine_agents`, `0.0` -> `0.25`

That is the only behavioural change. `diff` against the built-in also shows
`name` and `output.trace`, which differ purely so this run does not overwrite the
baseline trace; every other field, including `seed`, is untouched.

## Why I picked this setting

The `supply_chain` scenario is the only built-in with a *serial* topology: one
supplier, one manufacturer, one distributor, one retailer, four agents in a line
(`packages/nest-core/nest_core/scenarios_builtin/supply_chain.py`). Every other
built-in scenario is a mesh with many interchangeable peers.

`message_drop` is the setting the quickstart suggests, and on a chain its effect
is easy to predict: losses compound as `(1-p)^hops`. `byzantine_agents` looked
less obvious to me, because corruption is not the same as loss. A dropped
message never arrives. A corrupted one arrives and is silently discarded by the
receiver, which parses on a prefix (`material:`, `product:`, `shipment:`) and
returns early on anything else. I wanted to know whether the harness surfaces
that difference.

I picked `0.25` because on four agents the arithmetic gives exactly one flipped
agent, with no rounding to argue about. Step 3 below shows that reasoning was
only half right.

## Hypothesis

Corrupting 25% of a mesh should cost roughly 25% of throughput, because the
remaining peers route around the bad ones. Corrupting 25% of a four-stage chain
should cost **everything**, because a chain has no redundancy: whichever stage is
flipped, every stage downstream of it stops parsing. My prediction was 15 of 15
items delivered in the baseline, 0 of 15 after the change, and both validators
reporting that failure.

I was right that the damage is never proportional. I was wrong about the
validators, and wrong that there is only one way for this to fail.

## What happened

Baseline, seed 42:

```
PASS supply_chain_pipeline - all hops present
PASS supply_chain_no_lost  - 15/15 materials delivered
```

`byzantine_agents: 0.25`, same seed 42:

```
PASS supply_chain_pipeline - all hops present
PASS supply_chain_no_lost  - 15/15 materials delivered
```

Identical. Same 60 sends, same 60 receives, same clean bill of health. My first
read was that the setting had done nothing at all.

It had. Reading the raw payloads out of the two traces shows exactly where:

| hop | baseline payload seen by receiver | with `byzantine_agents: 0.25` |
|---|---|---|
| supplier -> manufacturer | `material:` x15 | `material:` x15 |
| manufacturer -> distributor | `product:` x15 | `product:` x15 |
| distributor -> retailer | `shipment:` x15 | `shipment:` x15 |
| retailer -> supplier | `delivered:` x15 | **garbled bytes x15** |

At seed 42 the simulator flipped `retailer-0`, the last stage. All fifteen
acknowledgements reached the supplier as noise, and the run still passed both
validators.

Full output: [`evidence/validators.txt`](evidence/validators.txt),
[`evidence/baseline-seed42.jsonl`](evidence/baseline-seed42.jsonl),
[`evidence/byzantine-seed42-retailer.jsonl`](evidence/byzantine-seed42-retailer.jsonl).

## What surprised me, and how I chased it

**A passing run is not evidence that nothing broke.** That is the finding, and
it took three steps to pin down.

**1. Was one seed lying to me?** I swept 20 seeds
([`sweep.py`](sweep.py), output in [`evidence/seed-sweep.txt`](evidence/seed-sweep.txt)).
The script does not reimplement the simulator's selection logic; it infers the
flipped agent from the trace, as the sender of any `receive` whose payload lost
its protocol prefix.

```
total collapse (0 delivered):            16/20
silent corruption (validators all pass):  4/20
seeds with any intact acknowledgement:    0/20
```

Zero out of twenty. Not one parseable acknowledgement reached the supplier in
any seed, and there is no partial degradation anywhere: the damage never lands
near 25%. What the seed decides is *which* of two failure modes you get.

- **16 of 20 (supplier, manufacturer or distributor flipped).** The chain is
  severed at that stage. Nothing downstream ever parses, 0 items are delivered,
  and the validator correctly fails.
- **4 of 20 (retailer flipped).** The goods do flow. All 15 shipments reach the
  retailer intact, because corruption only affects what the *flipped agent
  sends*. What breaks is the acknowledgement loop back to the supplier: 15
  garbled acks, 0 parseable. The supplier, the agent that started the whole run,
  ends it with no confirmation that anything shipped. The validator reports
  `15/15 materials delivered`.

The second mode is the one worth stopping on. A reviewer reading that run's
output sees a green board and a system that lost its entire feedback channel.

**2. Why does the validator miss it?** `validate_supply_chain_no_lost`
(`packages/nest-core/nest_core/validators.py:775`) counts `delivered:` **send**
events. Corruption is applied at delivery time, in `sim/simulator.py:385`, after
the send record is already written to the trace. So a Byzantine *final* hop is structurally
invisible to it: the send it counts happened, and the garbage it produced is
never examined. `validate_supply_chain_pipeline` (line 720) filters to sends too, and passes at
seed 3 for a second reason: it iterates over deliveries, and there are none, so
the loop is vacuous. Neither validator is wrong about what it measures. Both
measure sends when the question is about receipts.

`SupplierAgent` compounds this: it has no `on_message` handler at all, so
fifteen corrupted acknowledgements produce no error, no log line, nothing.

**3. Is the chain really the variable, or is 0.25 just a lot?** I ran the same
fraction on `marketplace`, 100 agents in a buyer/seller mesh, same seed
([`evidence/cross-check.txt`](evidence/cross-check.txt)):

```
baseline                 PASS no_double_sell - checked 247 sales
                         PASS all_responded  - all 500 requests answered

byzantine_agents: 0.25   PASS no_double_sell - checked 91 sales
                         FAIL all_responded  - 11 unanswered buy requests
```

The mesh loses about two thirds of its sales and keeps trading; 489 of 500
requests still get an answer. The chain has no such middle ground: it either
stops dead or loses its whole feedback channel. Same knob, same value, same
seed. Topology decides the blast radius.

One more thing fell out of step 3. `sim/simulator.py:252` computes
`n_byzantine = max(1, int(len(all_ids) * fraction))`. On four agents,
`int(4 * 0.01) == 0`, so the floor kicks in and one agent is still flipped.
I confirmed it: `byzantine_agents: 0.01` on this scenario also delivers 0 of 15.
Any nonzero fraction here means 25%, which is worth knowing before someone reads
a sweep from 0.01 to 0.25 as a dose-response curve.

## What I take away

For a serial multi-agent pipeline, the useful question is not "what fraction of
agents is compromised" but "is any agent compromised, and where in the line".
Position decides the failure mode: upstream severs the pipeline loudly,
downstream breaks the feedback loop silently. Neither is proportional to 25%.

And a validator that counts sends will certify a system whose receivers got
nothing but noise. If I were building on this, I would add a check on the
*receive* side of the trace, asserting that every payload delivered to an agent
still parses as the protocol that agent expects. That one property would have
failed all 20 seeds, in both modes, without needing to know which agent was
flipped.

## Reproduce

Published wheel (`nest-core` 0.1.4) and this repo's `main` currently differ, so I
ran everything on both. The traces are byte-identical and every number below
holds either way.

```bash
pip install "nest-core[plugins]"

nest run supply_chain                                    # baseline
nest run ./supply_chain_byzantine.yaml                   # seed 42, silent failure
nest run ./supply_chain_byzantine.yaml --seed 3          # seed 3, loud failure

python sweep.py                                          # the 20-seed table
```

## Tools and help used

Claude Code (Opus 5), run from the terminal, and I leaned on it heavily. I gave
it the exercise brief and used it to read the `nest-core` source, weigh the
built-in scenarios and settle on `supply_chain`, choose `byzantine_agents` over
the `message_drop` the quickstart suggests, form the hypothesis, write
`sweep.py`, run the `marketplace` cross-check, and draft this README. The
judgement calls in that list came out of the model rather than out of me, and I
would rather say so than imply otherwise.

Where I added something was direction and verification. I would not submit
something I could not defend, so I worked through the raw traces by hand until I
could explain why 15 of the 128 lines were corrupted and the other 113 were not.
Then, before opening this PR, I had every scenario re-run against this repo's
source instead of the installed wheel, and every claim in the draft re-checked
against the code.

Those checks surfaced five problems. The source line numbers pointed at the
published `nest-core` wheel rather than this repo, which have drifted apart
without a version bump. A "nothing else touched" claim that a `diff` disproves.
Two separate overstatements of how total the failure is, including a line
claiming 100% failure in all 20 seeds, which is wrong for the four seeds where
the goods do reach the retailer. And one comparison block formatted so a `FAIL`
annotation sat on a line beginning `PASS`. All five are corrected above. The
re-runs against repo source produce byte-identical traces, which is why the line
numbers now cite repo paths.

Docs used: `docs/quickstart.md`, `docs/writing-a-scenario.md`, and the
`validators.py` and `sim/simulator.py` sources. No human help.

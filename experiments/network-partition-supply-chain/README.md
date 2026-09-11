# Experiment: `failures.network_partition` on the `supply_chain` scenario

## Setup

```bash
nest run supply_chain                                                # baseline, no failures
nest run experiments/network-partition-supply-chain/scenario.yaml    # network_partition
```

`scenario.yaml` is `nest scenarios cp supply_chain` with exactly one
field changed: a `failures.network_partition.groups` block added,
splitting the 4-agent chain into two groups that cannot exchange
messages:

```yaml
failures:
  network_partition:
    groups:
      - ["supplier-0", "manufacturer-0"]
      - ["distributor-0", "retailer-0"]
```

Everything else — seed 42, 4 agents (one per role), all 12 layers,
`task.config` — is untouched.

## Choice and hypothesis

`supply_chain` is a strict 4-hop chain (supplier → manufacturer →
distributor → retailer) with no alternate routing — every unit must
pass through all 4 hops in order. I chose `network_partition` (instead
of the probabilistic `message_drop` I'd already tried on `marketplace`
in an earlier PR) because a hard topological cut on a linear chain
seemed likely to be far more damaging than a probabilistic loss:
placing the wall between hop 2 and hop 3 should completely sever the
back half of the chain. I expected `success_rate` to collapse sharply
and the "no lost materials" validator to fail outright, since there is
no way around the cut.

## What happened

| metric | baseline | with partition |
|---|---|---|
| success_rate | 1.0000 | 0.5000 |
| delivery_rate | 1.0000 | 0.5000 |
| dropped_count | 0 | 15 |
| message_count | 120 | 45 |
| `supply_chain_no_lost` | PASS (15/15 delivered) | **FAIL** (15 sent, 0 delivered) |
| `supply_chain_pipeline` | PASS | PASS |

Full metrics/validator output: [results.txt](results.txt).

The collapse was even sharper than predicted: `distributor-0` and
`retailer-0` don't just fail to receive goods — they send and receive
**nothing at all** (0/0), because the cut sits right after
`manufacturer-0`, so the entire second half of the chain never
activates.

## Investigation

The surprise was that `supply_chain_pipeline` still reports **PASS**
even though the chain totally collapsed. Reading its implementation
(`packages/nest-core/nest_core/validators.py:720`) shows why: it only
checks that *delivered* items have a valid material→product→shipment
history. With zero deliveries, that check has nothing to iterate over,
so it passes vacuously. Only `supply_chain_no_lost` — which compares
total sent vs. delivered counts — actually catches the collapse. A
validator named "pipeline" cannot, on its own, tell "everything worked"
apart from "nothing happened at all."

As a bonus check, I re-ran the same partition on the Tier-2 (LLM-backed)
version of this scenario (`agents.brain: shell`,
`agents.llm_provider: openai`) to see whether an LLM-driven agent would
react any differently to the same cut. Both the partitioned run and a
no-failure control run produced identical output — **0 messages sent by
any agent, in either case** — so the partition wasn't the cause. Tracing
`nest_shell/agent.py`, `ShellAgent.on_start` only ever sends anything
when `self._role == "buyer"`, but `shell_supply_chain_factory` creates
agents with roles `supplier`/`manufacturer`/`distributor`/`retailer` —
none of which match, so no supply-chain agent ever kicks off, regardless
of scenario config. The test suite confirms this is unfinished, not
misconfigured on my end: `shell_marketplace_factory`,
`shell_auction_factory`, and `shell_voting_factory` all have passing
tests, while `shell_supply_chain_factory` (along with the consensus and
reputation shell factories) has none, despite having role-specific
prompts already written. Full trace of this investigation is in
[results.txt](results.txt).

## Takeaway

A hard network partition on a linear chain is a much cleaner failure
mode than a probabilistic drop: it doesn't degrade gracefully, it
severs the chain at an exact point and everything downstream goes
silent. But the more useful finding is procedural — `supply_chain_pipeline`
can't detect a total outage because it only reasons about the items
that *did* arrive, and the system has no equivalent of "this shipment
never confirmed, do something about it" (like an escrow-style payment
that would flag or refund a stuck transaction instead of silently
losing 15 materials).

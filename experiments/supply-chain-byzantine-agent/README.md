# When identical evaluation signals hide corrupted acknowledgements

## Choice and hypothesis

The [scenario guide](../../docs/writing-a-scenario.md) documents
`byzantine_agents` as an optional failure setting, which has a default value of `0.0`: no Byzantine participants. I changed only that
setting:

```diff
 failures:
   message_drop: 0.0
+  byzantine_agents: 0.25
```

With four agents, `0.25` selects one Byzantine participant. I chose this over
`message_drop` because existing counters can see an absent message; I was
curious whether a message that arrives corrupted could look successful.

Before running, I expected unreadable outbound messages to stop the chain
because it has no retry or recovery, unless the final acknowledgement was the
corrupted stage. Seed `42`, roles, rounds, workload, and all other settings were
unchanged.

## Reproduce

```bash
.venv/bin/nest run supply_chain \
  -o traces/supply-chain-baseline.jsonl

.venv/bin/nest run \
  experiments/supply-chain-byzantine-agent/scenario.yaml \
  -o traces/supply-chain-byzantine-025.jsonl
```

## Evidence

This was a controlled comparison: both runs used seed `42`, and
`byzantine_agents` was the only changed setting. I first evaluated the runs
using the signals already configured by the scenario.

### First pass: the existing evaluation reports no difference

| Existing evaluation signal | Baseline | Byzantine `0.25` |
|---|---:|---:|
| `success_rate` (`delivery_rate`) | 1.0 | 1.0 |
| `message_count` | 120 | 120 |
| `agent_count` | 4 | 4 |
| `supply_chain_pipeline` | PASS | PASS |
| `supply_chain_no_lost` | PASS: 15/15 | PASS: 15/15 |

On every existing signal, the treatment appeared to have no effect. If I had
stopped there, the conclusion would have been that the Byzantine participant
changed nothing.

### Second pass: receiver-side evidence reverses that interpretation

My hypothesis concerned unreadable messages, so event counts alone were not
enough. I paired each send and receive by correlation ID and checked the
payload received at the destination. Seed `42` had selected `retailer-0`: all
15 shipments reached it, but all 15 acknowledgements were corrupted before
`supplier-0` received them.

| Trace-derived evidence | Baseline | Byzantine `0.25` |
|---|---:|---:|
| Valid `delivered:` receives | 15 | **0** |
| Corrupted receives | 0 | **15** |
| Payload integrity | 60/60 (100%) | **45/60 (75%)** |
| Valid acknowledgement rate | 15/15 (100%) | **0/15 (0%)** |

Of 128 events, 113 were identical. The other 15 were retailer-to-supplier
receives whose `msg` fields were corrupted. The experiment does not show that
the shipments failed to reach the retailer; it shows that 100% transport-level
delivery concealed a complete failure of the final acknowledgement channel.

## Surprise, investigation, and conclusion

The surprise was that every configured metric stayed unchanged and both
validators passed, although the supplier received zero usable acknowledgements.
The evidence existed in the trace, but the automated evaluation did not surface
it. I paired events by correlation ID and inspected the code: `delivery_rate`
counts receive events without validating payloads, the validators inspect
pre-corruption sends, and `SupplierAgent` does not process acknowledgements.
Unlike message loss, this Byzantine setting exposed *false success*. I concluded
that transport delivery, semantic validity, and business completion are separate
properties; delivery should require a valid receiver-side acknowledgement.

## What I would try next

This result made me want an evaluation that asks not only, "Did a message
arrive?" but also, "Could the receiver trust and use it?" I would add
`payload_integrity_rate` to compare paired send/receive payloads and
`valid_acknowledgement_rate` to measure usable completion evidence. I would
update the validator to inspect receiver-side events and require a verified
acknowledgement before declaring delivery.

## AI and other help

I used OpenAI Codex to map the repository, plan the experiment, compare traces,
inspect evaluation code, and edit this README. I personally reran both scenarios, inspected their summaries, metrics, validators, and correlation-ID trace
evidence.

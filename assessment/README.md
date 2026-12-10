# Supply-chain message-drop experiment

This is a small NANDA Town experiment for the MIT AI Studio application.
I chose the built-in `supply_chain` scenario because a product must travel
through three distinct handoffs (supplier → manufacturer → distributor →
retailer). This makes reliability failures visible in both the trace and the
scenario validators.

## Question and hypothesis

I changed **exactly one supported setting** from the built-in scenario:

```diff
 failures:
-  message_drop: 0.00
+  message_drop: 0.05
```

All other settings, including `seed: 42`, agent roles, five rounds, and three
items per round, are unchanged. I expected a 5% message-drop rate to reduce
end-to-end deliveries and cause the no-loss validator to fail, because this
reference workflow does not retry dropped material or shipment messages.

## How to reproduce

From the repository root (with the documented runtime installed):

```bash
nest run scenarios/supply_chain.yaml -o assessment/traces/baseline.jsonl
nest run assessment/supply-chain-message-drop-5pct.yaml \
  -o assessment/traces/message-drop-5pct.jsonl
nest inspect assessment/traces/baseline.jsonl
nest inspect assessment/traces/message-drop-5pct.jsonl
python -c "from pathlib import Path; from nest_core.validators import validate_trace; [print(('PASS' if r.passed else 'FAIL'), r.name, '-', r.detail) for r in validate_trace(Path('assessment/traces/message-drop-5pct.jsonl'), 'supply_chain')]"
```

The repeated 5% run produced a byte-identical trace, as expected for this
fixed-seed Tier 1 simulation.

## Results

| Measurement | Baseline (0%) | Variant (5%) |
| --- | ---: | ---: |
| Total trace events | 128 | 112 |
| Sends / receives | 60 / 60 | 52 / 47 |
| Dropped messages | 0 | 5 |
| Delivered materials | 15 / 15 | 10 / 15 |
| `supply_chain_pipeline` | PASS | PASS |
| `supply_chain_no_lost` | PASS | FAIL |

The variant validator reports: `5 of 15 materials not delivered (round 1: 1
of 3; round 3: 1 of 3; round 4: 1 of 3; round 5: 2 of 3)`.

## Investigation

The result that initially looked surprising was the passing
`supply_chain_pipeline` validator alongside failed delivery completeness. I
inspected the JSONL trace and the validator behavior. The trace contains five
`dropped` events (`corr-14`, `corr-18`, `corr-35`, `corr-38`, `corr-41`),
including one raw-material message and four downstream product/shipment
messages. The pipeline check only establishes that every type of hop appears
somewhere in the run; it does not require every item to complete every hop.
The separate no-loss check catches the five missing deliveries. Re-running the
same variant produced the same SHA-256 trace hash, ruling out a transient run.

## Tools and help used

I used Codex (GPT-5) to navigate the unfamiliar repository, identify a small
one-setting experiment, set up commands, and help interpret the trace and
validator output. I used the NANDA Town README/quickstart, `nest doctor`,
`nest run`, `nest inspect`, the JSONL traces, and `nest_core.validators`.
I personally ran the commands and reviewed the resulting output.

## Next idea

I would build a reliability-aware supply-chain agent that adds idempotent
message IDs, acknowledgements, and bounded retries. NANDA Town would let me
measure whether that recovers deliveries under increasing drop rates without
double-processing a shipment.

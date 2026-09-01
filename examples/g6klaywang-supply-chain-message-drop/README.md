# Supply-chain message-drop experiment

## Choice

I copied the built-in `supply_chain` scenario and changed exactly one setting:
`failures.message_drop`, from `0.0` to `0.20`. I chose 20% because a smaller
drop rate might produce little visible contrast in a run containing only 15
materials.

## Hypothesis

Each material needs four successful transmissions: supplier to manufacturer,
manufacturer to distributor, distributor to retailer, and a delivery
confirmation back to the supplier. I therefore expected an approximate
end-to-end success probability of `0.8^4 = 40.96%`, or about 6 of 15 completed
deliveries. I also expected fewer message events and a failure from the
`supply_chain_no_lost` validator.

## Evidence

| Result | Baseline | 20% message drop |
| --- | ---: | ---: |
| Total events | 128 | 66 |
| Send events | 60 | 29 |
| Receive events | 60 | 17 |
| Dropped events | 0 | 12 |
| Reported delivery rate | 100% | 58.62% |
| Materials delivered | 15/15 | 3/15 |
| `supply_chain_pipeline` | PASS | PASS |
| `supply_chain_no_lost` | PASS | FAIL |

The no-loss validator reported `12 of 15 materials not delivered`, including
all three materials in rounds 3, 4, and 5. The pipeline validator still passed
because at least one message traversed every hop. The reported 58.62% delivery
rate is message-level (`17 receives / 29 sends`), while end-to-end material
completion was 20% (`3 / 15`).

## Investigation

Only 3 materials completed instead of the roughly 6 predicted. I grouped the
trace's `dropped`, `send`, and `receive` events by hop and found that 9 of the
first 15 supplier-to-manufacturer transmissions were dropped. Those early
losses prevented downstream messages from being created.

I then inspected the simulator implementation and confirmed that it makes one
seeded random draw per queued delivery using a separate failure RNG. Recreating
that RNG for seed 42 produced nine values below `0.20` among the first 15
draws. This is an unusual but deterministic sequence, not a configuration
error. A 20% setting is a probability per attempt, not a guarantee that exactly
20% of a small run will be dropped.

## Reproduce

```bash
# Baseline
uv run nest run supply_chain -o ./traces/supply-chain-baseline.jsonl

# Modified scenario
uv run nest run ./examples/g6klaywang-supply-chain-message-drop/scenario.yaml \
  -o ./traces/supply-chain-message-drop-020.jsonl
uv run nest inspect ./traces/supply-chain-message-drop-020.jsonl

# Validate the modified trace
uv run python -c "from pathlib import Path; from nest_core.validators import validate_trace; [print(('PASS' if r.passed else 'FAIL'), r.name, '-', r.detail) for r in validate_trace(Path('traces/supply-chain-message-drop-020.jsonl'), 'supply_chain')]"
```

## AI and other help

I used the NANDA Town quickstart and scenario-writing documentation, the NEST
CLI, validators, and trace inspection commands. OpenAI Codex helped choose the
test setting, execute the experiment, inspect the simulator's failure logic,
reproduce the seeded RNG sequence, and draft this README. I reviewed the
commands, outputs, calculations, and final write-up.

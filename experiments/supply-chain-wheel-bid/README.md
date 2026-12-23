# Supply chain experiment

I changed the `wheel-1` bid from 300 to 400 cents to see whether the manufacturer would switch suppliers while still completing the order. I expected `wheel-2` to win at 350 cents and receive the wheel payment and reputation update. I kept seed 42, the other bids, and the one-second part delivery delay fixed.

## Results

| Evidence | Baseline | Changed run |
| --- | --- | --- |
| Wheel award (`ev-46`) | `wheel-1`, 300 cents | `wheel-2`, 350 cents |
| Wheel escrow payment (`ev-56`) | 300 cents to `wheel-1` | 350 cents to `wheel-2` |
| Wheel reputation (`ev-58`) | +1 for `wheel-1` | +1 for `wheel-2` |
| Assembly and customer settlement (`ev-64`, `ev-68`) | Assembled at 3.3 seconds, settled at 3.4 | Assembled at 3.3 seconds, settled at 3.4 |

These are simulated times and amounts. Both runs passed all stages they exercised. The axle arrived after the wheel and before assembly, and the customer paid once in each run. The manufacturer’s wheel cost increased by 50 cents.

## Reproduce

I used NANDA Town commit `cd58d758b902d5091d131b85603f1787ad692a11` with the [baseline YAML](../../src/nandatown/sim/scenarios/supply_chain.yaml) and the [variant YAML](../../src/nandatown/sim/scenarios/supply_chain_wheel1_400.yaml). With NANDA Town installed, run these commands from the repository root.

```sh
nandatown run src/nandatown/sim/scenarios/supply_chain.yaml --seed 42 --out ./runs/baseline
nandatown run src/nandatown/sim/scenarios/supply_chain_wheel1_400.yaml --seed 42 --out ./runs/changed
```

For each run, pass the evidence bundle path printed by the CLI to `nandatown replay`. Search the replays for the event IDs in the table.

## Surprise and further check

The late supplier was rated as highly as the punctual one. The scenario delays the axle by one second (`ev-51`, `ev-59`), but `axle-2` still received the same +1 "good" (`ev-63`) as the on-time wheel supplier (`ev-58`).

One second might have been too short to count, so I reran the changed scenario with a 30-second delay ([check_delay30.yaml](check_delay30.yaml)). This is a separate check, not part of the one-setting comparison above.

| Evidence | Changed run, 1-second delay | Check, 30-second delay |
| --- | --- | --- |
| Axle delivered and paid (`ev-59`, `ev-61`) | 2.8 seconds | 31.8 seconds |
| Axle supplier reputation (`ev-63`) | +1 "good" | +1 "good" |
| Customer settlement (`ev-68`) | 3.4 seconds | 32.4 seconds |
| Verdict | Passed | Passed |

`handle_part_delivery` in `src/nandatown/sim/agents.py` rates every delivered part "good", and bids carry a price but no delivery date. In this scenario, reputation shows that a supplier delivered, not that it delivered on time.

```sh
nandatown run experiments/supply-chain-wheel-bid/check_delay30.yaml --seed 42 --out ./runs/check
```

## Limits

These are scripted agents, one seed and one order per run, so I did not see whether reputation affects later awards. My first attempt changed the scenario's internal name, so the evaluator could not find the validator and reported an incomplete run. Restoring `name: supply_chain` fixed this, and a file diff showed that the variant changed only the wheel bid.

## AI assistance

I chose the supply-chain scenario and the bid change and inspected the baseline and changed outputs. I used Codex and Claude Code while working through the setup and experiment. Claude Code pointed out the late supplier's rating and ran the 30-second check. Codex and Claude Code helped compare the traces and draft this README. The simulation ran locally without a model or token use.

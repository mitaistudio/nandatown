# What happens when a part is lost instead of late?

**Scenario:** `supply_chain`, seed 42
**NANDA Town commit:** `cd58d758b902d5091d131b85603f1787ad692a11`

## My choice

I changed one setting in `src/nandatown/sim/scenarios/supply_chain.yaml`:

| Setting | Baseline | Changed |
|---|---|---|
| `faults[0].action` | `delay` | `drop` |

The first part delivery (the axle) is now lost instead of arriving one second late. Everything else stayed the same, including the seed, agents, prices and the fault's target. The `delay: 1.0` line is still in the file, but `drop` ignores it.

I chose this because the baseline only shows that the supply chain survives a late part. In real shipping, parts also go missing.

## My hypothesis

I wrote this before running the change: procurement will still pass, but the cart will never be assembled or delivered, so the customer's payment will stay stuck in escrow.

## Evidence

| | Baseline | Changed |
|---|---|---|
| Overall verdict | Passed | **Failed** |
| `procurement` | Passed | Passed |
| `milestones` | Passed | **Failed** |
| `assembly_order` | Passed | **Inconclusive** |
| `customer_settled` | Passed | **Inconclusive** |
| `ledger_conserved` | Passed | Passed |
| `privacy` | Not tested | Not tested |
| Cart delivered | Yes, at 3.4 simulated seconds | No |
| Run ended | 3.4 simulated seconds | 1.8 simulated seconds |

The loss is on line 51 of the changed run's `events.jsonl` (`run_id` and `at` left out here):

```json
{"event_id":"ev-51","observer":"town","kind":"message_dropped","subject":"m-8","detail":{"to":"maker","kind":"part_delivery","fault":"drop"}}
```

When the changed run ended, 10,450 of the 14,000 cents in the simulation (about 75%) were still in escrow: 10,000 for the cart and 450 for the axle. I calculated this from the `escrow_held` and `escrow_released` events, because the run does not record final balances.

The hypothesis held.

## Investigation

**What surprised me:** `ledger_conserved` still passed with most of the money stuck.

**Possible explanation:** the check counts escrowed money as safe, whether or not it can ever be released.

**Further check:** a separate diagnostic run dropped the second part delivery (the wheel) instead of the first. The stuck amount changed to 10,300 cents, and `ledger_conserved` still passed with the same 14,000 total. That run is not part of this scenario change.

The code agrees. Line 146 of `src/nandatown/sim/validators.py` adds escrow to the agents' balances before comparing the total with the starting money:

```python
total = sum(balances.values()) + sum(escrow.values())
```

**Conclusion:** `ledger_conserved` shows that no money disappeared. It does not show that the money reached the right people.

**Limitation:** these agents follow fixed scripts that don't say what to do when a part goes missing. An agent that could reorder or request a refund might not have left the money stuck, so this result may not apply to other agents.

## Use of AI and other help

I used an AI assistant, the NANDA Town README and source code, and the built-in scenario.

- **What I did:** chose the scenario, decided to test a lost shipment, committed to my prediction before the change was run, chose which result to investigate, and reproduced the baseline and changed runs on my own machine.
- **What the AI assistant did:** explained the settings and code, helped brainstorm possible changes, ran the simulations first, suggested the further check, and helped draft this write-up.
- **What I checked myself:** that 10,450 cents remained in escrow, by matching the escrow events in `events.jsonl`.

## Reproduce it

From the repository root, with NANDA Town installed:

```bash
nandatown run src/nandatown/sim/scenarios/supply_chain.yaml
```

On this branch, that runs the changed version. For the baseline, set `action` back to `delay`. Run IDs will differ, but the event order and verdicts should match.

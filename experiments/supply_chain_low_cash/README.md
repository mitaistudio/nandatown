# supply_chain_low_cash: a manufacturer without enough working capital

## Setting and hypothesis (written before running the change)

**Setting:** `maker.balance_cents` 2000 → 700. Everything else held fixed (same agents, bids, delay fault, seed 42).

**Why:** working capital. The maker pays suppliers upfront from its own balance before the customer pays. 700 is just below the total cost of the winning bids (450 + 300 = 750): enough for one part, not both.

**Prediction:** the run finishes with a report, but the `milestones` stage fails: the axle is paid (it is paid first, as in the baseline, ev-44 before ev-47), but the wheel can't be. `procurement` and `ledger_conserved` still pass, since neither depends on the maker's balance. The customer never receives the cart, and the 10,000 held in escrow is returned to them.

## Results

Scenario: built-in `supply_chain`, NANDA Town commit `cd58d758b902d5091d131b85603f1787ad692a11`, seed 42. The only difference from `src/nandatown/sim/scenarios/supply_chain.yaml` is the maker's `balance_cents`.

| Run | Maker balance | Outcome |
|---|---|---|
| Baseline | 2000 | PASSED: all 5 stages (procurement, milestones, assembly_order, customer_settled, ledger_conserved) |
| **Change** | **700** | **Crash, no evidence bundle written**: `PaymentError: maker lacks 300` |
| Check | 449 | Crash at the first part: `PaymentError: maker lacks 450` |
| Check | 750 | PASSED: same 5 stages, 71 events, cart delivered at t=3.4 |

**Baseline (2000).** The maker awarded the axle to axle-2 at 450 (ev-43) and the wheel to wheel-1 at 300 (ev-46), held 450 then 300 in escrow (ev-44, ev-47), and delivered the cart at t=3.4.

**Change (700).** The axle (450) was held first; the wheel (300) could not be, and the run aborted:

```
nandatown.layers.payments.PaymentError: maker lacks 300
```

I was right about which part fails, but wrong about the outcome: I expected a report with a failed `milestones` stage, and instead no stage was evaluated and no bundle was written.

**Why.** `Manufacturer.award_task` (`src/nandatown/sim/agents.py:478`) calls `escrow_hold`. `payments.hold` (`src/nandatown/layers/payments.py:64-68`) emits a `payment_rejected` event ("insufficient funds") and then raises `PaymentError`. Nothing catches it, so the run aborts and the rejection event is lost with it. The customer's 10,000 is left in escrow.

**Further checks.** At 449, the run crashes at the first part instead (`maker lacks 450`). At 750, exactly the sum of the two winning bids, it passes every stage. So the maker only needs to cover the winning bids, not every supplier's bid, and any shortfall below 750 aborts the run wherever it happens.

**A second surprise.** I first renamed the scenario (`name: supply_chain_low_cash`). The 750 check then came back INCOMPLETE: `no validator registered for 'supply_chain_check_750'`. Validators are looked up by scenario name (`@validator("supply_chain")`, `src/nandatown/sim/validators.py:1290`), so renaming a scenario silently disables its stage checks. I restored the original name and reran.

## What I learned

Town records delays and duplicate messages as evidence, but a cash shortfall, a common business failure, becomes a crash with no evidence. The maker has no fallback: it cannot cancel, refund the customer or ask for a deposit. Agents that commit money before they are paid need a way to know, before awarding, whether they can fund the order.

## Limitations

One seed (42) and scripted agents. I only varied the maker's balance; the customer's payment timing (escrow released only on delivery) is fixed by the agent code.

## Reproduce

```
python3 -m venv .venv && source .venv/bin/activate && pip install -e .
nandatown run supply_chain --seed 42                                        # baseline
nandatown run experiments/supply_chain_low_cash/supply_chain_low_cash.yaml  # change (700)
nandatown run experiments/supply_chain_low_cash/checks/check_cash_449.yaml  # check (449)
nandatown run experiments/supply_chain_low_cash/checks/check_cash_750.yaml  # check (750)
```

All three scenario files keep `name: supply_chain`, so Town applies the scenario's validator.

## Files

```
supply_chain_low_cash.yaml              the change: maker balance 2000 -> 700
evidence/
  baseline_cash_2000_report.md          baseline report (PASSED)
  experiment_cash_700_output.txt        terminal output of the change (crash, no report)
checks/
  check_cash_449.yaml                   check scenario: balance 449
  check_cash_449_output.txt             terminal output (crash, no report)
  check_cash_750.yaml                   check scenario: balance 750
  check_cash_750_report.md              check report (PASSED)
```

In the two `_output.txt` files, my local path to the repository is replaced by `<repo>`. The 750 report's `Rerun` line points to the copy I ran locally, which is identical to `checks/check_cash_750.yaml`.

## Use of AI and other help

Claude Code (desktop app) helped install Town, read the scenario, agent and payment code, run the scenarios and trace the error. I chose the scenario and the setting, wrote the prediction before running the change, and chose the 449 and 750 checks.

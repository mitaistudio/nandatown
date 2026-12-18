# supply_chain: the axle breaks in transit (delay → drop)

**Scenario:** built-in `supply_chain` (seed 42), NANDA Town commit `cd58d758b902d5091d131b85603f1787ad692a11`.

**One change:** the scenario's only fault, `action: delay` → **`action: drop`** on the first `part_delivery`,
which is the axle from axle-2. Everything else is held fixed, including the scenario name, so the built-in
`supply_chain` validator still runs. The leftover `delay: 1.0` line is ignored by `drop`, and the scenario's
`description` line still mentions a delayed part delivery. I kept both so that exactly one line differs.

```
nandatown run supply_chain                                           # baseline
nandatown run experiments/supply-chain-broken-axle/scenario.yaml     # changed
```

## Why this change

The baseline shows the chain survives a part that arrives **late**. I wanted to know whether it survives a part
that **never arrives usable**, as when a part is damaged in transit. The scenario has no notion of a defective
part, so a dropped delivery is the closest supported setting. Reading the agents first, I saw that no role
retries, times out, or re-sources a part.

## Hypothesis (recorded before running, see `HYPOTHESIS.md`)

> INCOMPLETE. The axle never arrives, so the product is never assembled, and the customer's money stays stuck in escrow.

## Result

| | baseline `sim-f5ecf5abd609` | changed `sim-592594d92e48` |
|---|---|---|
| Verdict | PASSED | **FAILED** (first broken stage: `milestones`) |
| Axle delivery `m-8` | delayed 1 s (line 51) | **dropped** (line 51) |
| Wheel paid to wheel-1 (300 ¢) | yes | yes (line 55) |
| Product assembled / delivered | yes, 3.3 / 3.4 s | **no** |
| Still in escrow at the end | nothing | **customer 10000 ¢ (`po-cart`) + maker 450 ¢ (`supply-axle`)** |
| Run ended at (logical s) | 3.4 | **1.8**, with no error and no timeout |
| Events | 71 | 59 |

Stages in the changed run: procurement **Passed**, milestones **Failed**, assembly_order **Inconclusive**,
customer_settled **Inconclusive**, ledger_conserved **Passed** (money stuck in escrow still counts as conserved),
privacy **Not tested**.

```
{"event_id":"ev-51","run_id":"sim-592594d92e48","at":1.7000000000000002,"observer":"town","kind":"message_dropped","subject":"m-8","detail":{"to":"maker","kind":"part_delivery","fault":"drop"}}
```
(`changed-events.jsonl`, line 51. Line 50 shows that `m-8` was sent by axle-2, so it is the axle.)

**What the prediction got right and wrong.** No assembly and the money stuck in escrow were both correct.
The verdict was wrong: FAILED, not INCOMPLETE. I did not predict that the wheel line would finish normally,
or that the maker's 450 ¢ axle escrow would also stay held.

## Surprise and the check I ran

**Why FAILED?** The `_check` helper, which every `supply_chain` stage uses, marks a stage Inconclusive only when it has *no* evidence (`src/nandatown/sim/validators.py:47`).
`milestones` did have evidence, the wheel release on line 55, so it failed. One failed stage makes the run FAILED.
The two stages that never happened (assembly, customer payment) are Inconclusive.

But `milestones` also requires a `message_delayed` event to exist (`validators.py:1312`: `milestone_ok and bool(delayed)`).
*Check:* I removed the fault entirely and ran the scenario (`check-nofault-scenario.yaml`, `check-nofault-report.md`).
Every part was paid, the cart was delivered, and the customer paid once, yet `milestones` still **failed**.
So the check is tied to the original delay fault. In my run, FAILED has two causes at once: the axle was never
paid, and no delay event exists. Either cause alone fails `milestones`, so removing the delay requirement would
not change this run's verdict. The direct evidence of the broken axle is the money held in escrow and the
missing assembly, not the verdict alone.

## Limitations

- One seed, and one dropped message. A real damaged part would arrive and fail inspection. Here it simply never arrives.
- The run "finishes" when nothing is left to do. A chain that is stuck looks like a short, quiet run.
- `ledger_conserved` passing does not mean anyone was paid or refunded. Held escrow counts as conserved.

## Next idea (not built)

A delivery-guarantee / re-sourcing service for the manufacturer. If a part is not delivered (or fails inspection)
within a deadline, it refunds that part's escrow and re-awards the task to the next-lowest bidder (axle-1 at 500 ¢).
Test: rerun this exact scenario and expect the cart to be delivered, no escrow left held, and one extra `task_awarded` for `supply-axle`.

## Tools and help

I chose the scenario and the question (what happens when a part breaks), and I accepted modelling "broken" as
`drop` once I learned the scenario has no defect setting. The prediction is my own. Claude Code (Claude Opus 5.5)
explained the scenario code, suggested `delay → drop` as the closest supported setting, ran the runs, found the
`milestones` delay requirement, ran the no-fault check, and drafted this README. I read lines 51, 55 and 59
of `changed-events.jsonl` myself.

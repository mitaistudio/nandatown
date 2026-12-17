# capped_influence: does the anti-slander cap also erase a loyal customer?

**Scenario:** `capped_influence` (Lab, seed 42), NANDA Town commit
`cd58d758b902d5091d131b85603f1787ad692a11`, evaluator `lab-0.2.6`.

## Why this setting

`reputation.capped.v1` stops a slanderer who never trades from burying an
honest seller: each observer moves a score by at most 1, and an observer with
no settled payment moves nothing. A platform also wants the opposite signal:
a customer who keeps coming back. I wanted to know whether the same cap that
neutralises fake reviews also flattens real loyalty.

## The change (exactly one setting)

`buyer-1.config.rounds`: **1 -> 2** (the honest buyer buys, is satisfied, and
comes back once). Held fixed: seller, prices, buyer budget (10000 cents), the
slanderer's five bad receipts and timing, the trust layer, seed 42.

```diff
-    config: {sku: widget, quantity: 2, cap_cents: 1900, balance_cents: 10000, rounds: 1}
+    config: {sku: widget, quantity: 2, cap_cents: 1900, balance_cents: 10000, rounds: 2}
```

## Hypothesis (written before running, see `PREDICTION.md`)

The score will not change (stays 1): the cap stops the honest buyer from moving
the score by more than one point, which erases the weight of loyalty. I first
tried `rounds: 3`; it crashed before producing a score (see below), so the
tested value became 2. The prediction was not revised.

## Result

| | Baseline (`rounds: 1`) | Changed (`rounds: 2`) |
|---|---|---|
| Settled payments to seller-honest | 1 (3590 cents) | 2 (7180 cents) |
| Good receipts filed by buyer-1 | 1 | 2 |
| Good receipts that moved the score | 1 | **1** |
| Slanderer's bad receipts that moved the score | 0 of 5 | 0 of 5 |
| **Final score of seller-honest** | **1** | **1** |
| Verdict | PASSED | PASSED |

Prediction confirmed. The second good receipt is recorded but discarded
(`evidence/changed_rounds2_events.jsonl`, line 62):

```
ev-62 t=4.3 buyer-1 reputation_updated {"outcome": "good", "delta": 0, "score": 1,
      "observer_weight": 1, "observer_net": 1, "reason": "observer_cap_reached"}
```

The seller earned twice the revenue from a satisfied repeat customer and its
reputation did not move. The evaluator still reports PASSED: it checks that the
cap rule was applied, not whether the rule rewards what a marketplace wants.

## What surprised me: `rounds: 3` crashes the whole town and loses the evidence

With `rounds: 3` the buyer cannot afford a third purchase
(10000 - 2 x 3590 = 2820 < 3590). I expected a recorded `payment_rejected` and
a normal report. Instead `nandatown run` exits with code 1, prints
`PaymentError: buyer-1 lacks 3590`, and writes **no bundle**
(`evidence/followup_rounds3_crash.txt`).

Code path: `payments.py` lines 64-68 emit `payment_rejected` and then raise;
`Buyer._purchase` (`agents.py` line 151) does not catch it; the engine loop
(`engine.py` lines 115-118) does not catch it; `run_lab` (`runner.py` line 81)
only writes the bundle after `engine.run()` returns.

**Check.** Explanation tested: "the town did record the refusal, and the
evidence was lost only because the bundle is written after a clean run."
`check_crash_events.py` builds the same engine, catches the error and prints
memory: 80 events were held, including `ev-80 payment_rejected
{"cents": 3590, "reason": "insufficient funds"}`, both settled payments and the
same capped score of 1, but no `run_finished`. Explanation confirmed: the
evidence existed and was discarded.

## Limitations

- One seed, scripted agents, one scenario; the buyer is a deterministic script
  that does not check its balance before ordering.
- I did not test a fix (catching the error or writing a partial bundle).
- The score is integer and binary (good/bad); I did not test other trust plugins.

## Files

- `PREDICTION.md`: prediction with timestamp, and the amendment after the crash
- `scenario.yaml`: the tested change (`rounds: 2`)
- `followup_rounds3.yaml`: the crashing follow-up (`rounds: 3`)
- `check_crash_events.py`: the follow-up check
- `evidence/`: console output of all runs and the check, the full event traces
  of the baseline (`baseline_rounds1_events.jsonl`, run `sim-277f17c353a6`) and
  of the changed run (`changed_rounds2_events.jsonl`, run `sim-06a7dd3837eb`),
  and the commit used

Reproduce from the repository root:

```
nandatown run capped_influence --seed 42
nandatown run experiments/capped-influence-loyal-buyer/scenario.yaml --seed 42
nandatown run experiments/capped-influence-loyal-buyer/followup_rounds3.yaml --seed 42
python experiments/capped-influence-loyal-buyer/check_crash_events.py
```

## Tools and help

Claude Code (Claude Opus 5.5) read the Town source with me, ran the commands,
wrote `check_crash_events.py` and drafted this README. I chose the scenario,
the setting and the hypothesis, and wrote the prediction before any changed run.

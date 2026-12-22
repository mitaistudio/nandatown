# What happens when the maker cannot fund both parts? (`supply_chain`, maker balance 2000 → 700)

**TL;DR.** I cut the manufacturer's starting cash from 2000 to 700 cents, just below the 750 it owes its two winning suppliers (450 to axle-2 and 300 to wheel-1). As I predicted, the second escrow hold fails. What I did not predict: the failure is not recorded as a failed stage. `PaymentError: maker lacks 300` is never caught, the whole Lab run crashes, and **no evidence bundle, report or verdict is written.**

## Files

| File | What it is |
|---|---|
| `supply_chain_low_maker_cash.yaml` | Built-in `supply_chain` with one change: `maker.balance_cents` 2000 → 700 |
| `HYPOTHESIS.md` | My prediction, committed **before** the changed run (commit `b16084f`, 14:01 ET) |
| `changed_run_output.txt` | Full output of the changed run (local paths replaced with `<repo>`) |
| `investigation_grep.txt` | Every reference to `PaymentError` in `src/nandatown` |

**Reproduce:** nandatown commit `cd58d75`, Python 3.12.

```bash
nandatown run supply_chain                                  # baseline
nandatown run studio/sarahzou/supply_chain_low_maker_cash.yaml   # changed
```

## 1. Choice and hypothesis

**Setting:** `maker.balance_cents` **2000 → 700**. Held fixed: customer price (10000) and balance (12000), all four supplier prices, the `part_delivery` delay fault, and seed 42.

**Why:** real manufacturers often cannot pay every supplier up front. 700 covers either part (450 or 300) but not both (750).

**Prediction** (stage by stage in `HYPOTHESIS.md`): the second escrow hold fails and the run stalls before assembly, with the ledger still conserved at 12700.

## 2. Before and after

| | Baseline (`sim-6a06813e5c31`) | Changed |
|---|---|---|
| Overall | **PASSED**, 5 of 5 judged stages passed (privacy not tested) | **Crashed.** No verdict |
| Axle hold | 450 held from maker (ev-44) | Inferred from the traceback: succeeded (no events written) |
| Wheel hold | 300 held from maker (ev-47) | **Fails:** `maker lacks 300` |
| Ledger | 14000 cents conserved | Never evaluated |
| Evidence bundle | `runs/sim-6a06813e5c31/` (71 events) | **None written** (`ls -t runs` shows no new run) |

Key lines from `changed_run_output.txt`:

```
File "<repo>/src/nandatown/sim/agents.py", line 478, in award_task
    self.api.escrow_hold(cents, ref=task_id)
File "<repo>/src/nandatown/layers/payments.py", line 68, in hold
    raise PaymentError(f"{frm} lacks {cents}")
nandatown.layers.payments.PaymentError: maker lacks 300
```

The arithmetic checks out: 700 − 450 (axle hold) = 250 < 300 (wheel hold).

## 3. What surprised me and how I investigated

**Surprise:** I expected a report with failed stages. Instead the run produced nothing to judge. For a tool built to "leave with evidence of what actually happened", the missing bundle is the key result.

**Explanation tested:** nothing in the agent, engine or CLI handles this error. It is not that the maker tried a strategy that failed.

**Check:** `grep -rn "PaymentError" src/nandatown` (see `investigation_grep.txt`). The class is defined once and raised in six places in `payments.py`, and there is no `except PaymentError` anywhere. The traceback shows it travelling up from `payments.py:68` through `agents.py:478` and `engine.py:118` uncaught.

**Conclusion:** the payments layer behaves correctly: it refuses to overdraw, so no money is created or lost. The gap sits above it. The maker's award step calls `escrow_hold` directly (`agents.py:478`) and nothing handles the failure, so the engine never turns it into a recorded failed stage.

**Limitation:** grep would miss a broad `except Exception`. The traceback proves the error is uncaught on *this* path only. This is also one scripted scenario and one seed; a model-driven agent might check its balance first.

## 4. Tools and help

- **Claude (Anthropic)**, used through Claude in Chrome and the Claude desktop app. It turned the setup guide into a visual, step-by-step HTML checklist citing the original source for each step, helped me interpret each run's output, and drafted `HYPOTHESIS.md` and this README from my own ideas, predictions and results. Claude organised and worded them; it did not supply the ideas.
- **Typeless**, for dictation.
- **Docs:** the nandatown README and the built-in scenario YAML.

**What I decided, and how**

- **The setting:** maker cash 2000 → 700 cents, below the 750 its suppliers require (full rationale in `HYPOTHESIS.md`).
  - *By elimination:* I weighed several candidate changes and ruled out the ones with little to analyse or that would change the protocol rather than one setting.
  - *By business knowledge:* real manufacturers often cannot pay every supplier up front, and the scenario does not model margins, so changing the maker's cash was more meaningful than changing the customer's price.
- **The possible outcomes:** stall, rescue by timing, customer deposit, supplier credit, short-term loan, re-bid.
  - *By business knowledge:* these are the ways real firms bridge a cash gap.
- **The prediction (stall):**
  - *By reading the baseline trace:* the customer's 10000 is held at t=0.5 (ev-26) and only released to the maker at t=3.4 (ev-67), while the maker must hold both part payments at t=1.6 (ev-44, ev-47). So the second hold would fail before any rescue could arrive.

**What I checked myself**

- Ran every command and read the raw output: reports, event lines, traceback.
- Checked the baseline escrow events (ev-26 to ev-67) in the visualization and the raw `events.jsonl`.
- Confirmed the failure point against the numbers: 700 − 450 = 250 < 300.
- Confirmed no new run folder was created after the crash.
- Confirmed with `git log` / `git show` that the hypothesis was committed before the changed run.

## 5. What I would build next

**A working-capital-aware escrow and payment-terms service for agents, which always reports an outcome.** Whether the deal completes or not, the run should end with a report: a recorded result and, if it fails, the reason, never a crash.

- **User:** the maker agent, before it awards a bid.
- **Receives:** its balance, the winning bids, the status of the customer's escrow, and each supplier's track record (settled trades and on-time payments from past receipts).
- **Does:** proposes a payment plan (e.g. hold 425 + 275 now, pay each supplier the remaining 25 after customer settlement). **It only goes ahead if the supplier accepts**, using the maker's track record to decide. If declined: offer the terms to the next-lowest bidder, then request a customer deposit, then record a clean, attributed refusal.
- **Test:** rerun this exact 700-cent scenario twice. With suppliers that accept, it should complete with every supplier eventually paid in full and the ledger conserved. With suppliers that decline, it should end in a recorded failed stage, never a crash.

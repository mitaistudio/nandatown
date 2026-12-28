# Marketplace: a buyer who can only afford one round

**Scenario:** the built-in `marketplace` Lab scenario.
**One change:** the buyer's starting money (`balance_cents`) goes from 10,000 to
5,000. Nothing else changes.

## Why this setting

The buyer plans two rounds, and each costs 3,590 (2 widgets × 17.95). With
10,000 it can easily pay for both. With 5,000 it can pay for round one but has
only 1,410 left for round two.

This is a different kind of change from my other experiments, which changed
what a seller has (stock), what the buyer will pay (price cap), or the network
(a lost delivery). This one changes whether the buyer can actually afford what
it agrees to buy.

## Prediction

Written before the run: [`PREDICTION.md`](PREDICTION.md). In short:
- Round one works and round two fails at payment.
- Settlement, reputation, memory reuse and the money total fail.
- Privacy is not tested.
- Discovery, negotiation and duplicate recognition pass.
- The run FAILS.

## Run it

From the repository root:

```bash
nandatown run marketplace                                                          # original
nandatown run experiments/marketplace-buyer-low-balance/marketplace_low_balance.yaml # experiment
```

## Results

**The run crashed.** `nandatown run` stopped with a Python error and exit code
1:

```
nandatown.layers.payments.PaymentError: buyer-1 lacks 3590
```

It wrote no evidence bundle: no event log, no report and no verdict. None of
the eight checks was evaluated, so in the guess categories, every check is
"not tested". The original run finished normally and PASSED.

| Check | My guess | Actual | |
|---|---|---|---|
| Discovery | Pass | Not tested | ✗ |
| Negotiation | Pass | Not tested | ✗ |
| Settlement | Fail | Not tested | ✗ |
| Duplicate recognition | Pass | Not tested | ✗ |
| Reputation | Fail | Not tested | ✗ |
| Memory reuse | Fail | Not tested | ✗ |
| Money total | Fail | Not tested | ✗ |
| Privacy | Not tested | Not tested | ✓ |
| **Overall** | FAILED | **No result (crash)** | ✗ |

## Investigation

Code references are to commit `cd58d75`.

**What happened before the crash.** I replayed the run in Python with the same
scenario, caught the error, and looked at the 55 events recorded up to that
point:
- Round one went exactly as in the original. The buyer paid 3,590 through
  escrow, the duplicated delivery was recognized and paid for once, and
  seller-b got a good rating.
- In round two, the buyer went straight back to seller-b, the seller it
  remembered, and they agreed on 17.95 again (ev-54).
- The payments layer then refused the second escrow hold: `payment_rejected`,
  "insufficient funds" (ev-55), at 4.1 seconds. The run never reached
  `run_finished`.

**Why one refused payment kills the whole run.** The payments layer records the
rejection and then raises an error (`src/nandatown/layers/payments.py:64-68`).
Nothing catches that error:
- not the buyer (`src/nandatown/sim/agents.py:151`)
- not the simulation loop (`src/nandatown/sim/engine.py:118`)
- not the Lab runner (`src/nandatown/sim/runner.py:81`)
- not the `run` command (`src/nandatown/cli.py:85`, `cli.py:1163`)

So the whole program stops before any evidence is saved, and the
`payment_rejected` event, the one record that explains the failure, is lost
with it.

**Why the buyer got into this situation.** The buyer never checks its balance.
It only checks the price cap, so it negotiates and accepts a deal it cannot
pay for. Its `budget_cents` setting is never used by its logic; it is only a
field that gets hidden.

**What the evaluator would have said if the run had survived.** As a check on my
reasoning (not an official result), I ran the marketplace evaluator on the 55
events recorded before the crash:

| Check | My guess | On the events before the crash |
|---|---|---|
| Discovery | Pass | Passed ✓ |
| Negotiation | Pass | Passed ✓ |
| Settlement | Fail | Inconclusive ✗ |
| Duplicate recognition | Pass | **Failed** ✗ |
| Reputation | Fail | Failed ✓ |
| Memory reuse | Fail | **Passed** ✗ |
| Money total | Fail | **Passed** ✗ |
| Privacy | Not tested | Inconclusive ✓ (no evidence) |
| **Overall** | FAILED | FAILED ✓ |

Three of my wrong guesses are worth explaining:
- **Money total passed.** No money went missing. The payments layer checks the
  balance before taking any money, so the refused payment moved nothing: the
  buyer has 1,410 and seller-b has 3,590, which adds up to the starting 5,000.
- **Memory reuse passed.** The buyer did go back to the seller it remembered
  in round two. The check is about where the buyer looks, not whether the
  purchase completes.
- **Duplicate recognition failed** even though the duplicate in round one was
  handled correctly. The check expects two escrow releases in the whole run,
  and the second one never happened.

Privacy has no evidence because its check needs a finished run
(`run_finished`, `src/nandatown/sim/validators.py:180-184`). So my guess of
"not tested" was right, though not for the reason I expected.

## Follow-up check: the exact breaking point

Two rounds cost exactly 2 × 3,590 = 7,180, so I changed the same setting
(the buyer's `balance_cents`) to the values on either side of that line:

```bash
nandatown run experiments/marketplace-buyer-low-balance/followup/balance_7180.yaml
nandatown run experiments/marketplace-buyer-low-balance/followup/balance_7179.yaml
```

| Buyer's balance | Result |
|---|---|
| 7,180 | **PASSED**, all eight checks. The buyer ends with exactly 0 and seller-b with 7,180. |
| 7,179 | **Crash**: `PaymentError: buyer-1 lacks 3590`, no evidence written. |

One cent decides whether the run passes every check or produces no result at
all. Nothing in between fails gracefully: either the buyer can cover the second
escrow hold, or the whole run is lost. It also confirms the cause. The run
breaks only when the second escrow hold is larger than what the buyer has left,
not because of anything else about having less money.

## What I take from it

Halving the buyer's money doesn't just fail a check; it crashes the simulator.
A buyer that agrees to a price it can't pay produces an error that nothing
handles, and the run ends with no evidence at all. That's the most important
finding: a refused payment should be recorded and judged as a failure, not
take down the whole run along with the record that explains it.

## Use of AI

I use AI to make pushes and organize my writings. I used Claude (Anthropic's AI) as an agent and directed how it was used. To make a real prediction, I had Claude turn the evaluator's eight checks into a structured guessing form with fixed options (fail, not tested or pass for each check, plus an overall verdict). I filled it in myself, asked Claude not to add its own prediction, and pushed it before the run; Claude only expanded my reasons into the final wording. I also had Claude scan classmates' pull requests and changed my setting to avoid duplicating theirs. Claude installed NANDA Town, explained the code, suggested the setting, wrote the scenario file, ran and replayed the runs, drafted this README and the investigation, and pushed and opened the pull request at my direction.

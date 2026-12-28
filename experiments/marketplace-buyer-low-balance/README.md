# Marketplace: a buyer who can only afford one round

**Scenario:** the built-in `marketplace` Lab scenario, at commit `cd58d75`.
**Change:** the buyer's `balance_cents`, 10,000 → 5,000. Everything else is
held fixed: seed 42, sellers, prices, stock, the duplicate-delivery fault and
the evaluator.

## Why

Two rounds cost 7,180 (2 widgets × 17.95, twice), so the buyer can only pay
for one. I wanted to see what happens when an agent agrees to a deal it can't
afford.

## My prediction

Written and pushed before the run: [`PREDICTION.md`](PREDICTION.md).
- **Fail:** settlement, reputation, memory reuse, money total
- **Not tested:** privacy
- **Pass:** the others
- **Overall:** FAILED

## Run it

```bash
nandatown run marketplace                                                            # original
nandatown run experiments/marketplace-buyer-low-balance/marketplace_low_balance.yaml # change
```

## What happened

- **Original:** all eight checks passed. The buyer bought twice from seller-b
  at 17.95.
- **Change:** the run crashed and saved no results, so no check was scored:

```
nandatown.layers.payments.PaymentError: buyer-1 lacks 3590
```

Round one went as normal. In round two the buyer agreed on a price again, but
the payment was refused for insufficient funds. No money was lost: the buyer
has 1,410 and seller-b 3,590.

Only my privacy guess ("not tested") matched, since nothing was tested.

## Why it crashed

- The payments layer refuses the payment and raises an error
  (`src/nandatown/layers/payments.py:68`).
- Nothing catches that error, so the run stops and the evidence is lost.
- The buyer never checks its own balance, only its price cap.

To see where my guesses went wrong, I replayed the run up to the crash and ran
the evaluator on those events:
- Money total and memory reuse would have **passed**. The refused payment moved
  no money, and the buyer did go back to the seller it remembered.
- Duplicate recognition would have **failed**, because it expects two
  payments.

## Follow-up check

Does the crash come only from the second payment being bigger than what's left?
I changed the same setting to either side of 7,180:

```bash
nandatown run experiments/marketplace-buyer-low-balance/followup/balance_7180.yaml
nandatown run experiments/marketplace-buyer-low-balance/followup/balance_7179.yaml
```

| Buyer's balance | Result |
|---|---|
| 7,180 | PASSED, all eight checks |
| 7,179 | Crash, same error |

Yes: one cent decides it.

**Limitation:** because the crash saved no evidence, the check-by-check
comparison above comes from a replay, not from an official evaluator result.

## Use of AI

I use AI to make pushes and organize my writings. I used Claude (Anthropic's AI) as an agent and directed how it was used. To make a real prediction, I had Claude turn the evaluator's eight checks into a structured guessing form with fixed options (fail, not tested or pass for each check, plus an overall verdict). I filled it in myself, asked Claude not to add its own prediction, and pushed it before the run; Claude only expanded my reasons into the final wording. I also had Claude scan classmates' pull requests and changed my setting to avoid duplicating theirs. Claude installed NANDA Town, explained the code, suggested the setting, wrote the scenario file, ran and replayed the runs, drafted this README and the investigation, and pushed and opened the pull request at my direction.

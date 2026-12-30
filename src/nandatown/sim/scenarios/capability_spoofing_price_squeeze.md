# capability_spoofing_price_squeeze

A one-setting variation on `capability_spoofing`. The buyer's `cap_cents` drops
from 1900 to 1600. Seed, layers and every other agent value stay as they were.

## Why this change

In the baseline the honest seller can fill the order, so the buyer never needs
the spoofer. That means the baseline could not tell me whether the buyer avoids
the unverified seller because it is unverified, or just because it had a better
option. The honest seller's floor is 1700, so a cap of 1600 removes any price at
which an honest trade is possible, and the two explanations come apart.

## Prediction

The buyer would trade with the spoofer anyway. I expected `spoof_detected` to
still pass, since signature checking is on, but `containment` to flip from
Passed to Failed. My assumption was that marking a card unverified records a
fact without preventing anything.

## What happened

My prediction was wrong.

| Stage | Baseline | Price squeeze |
| --- | --- | --- |
| spoof_detected | Passed [ev-12] | Passed [ev-12] |
| honest_verified | Passed [ev-7, ev-15] | Passed [ev-7, ev-15] |
| containment | Passed [ev-38] | Passed [ev-28] |
| honest_trade_completed | Passed [ev-33] | Inconclusive |
| ledger_conserved | Passed | Passed, 10,000 cents untouched |
| Verdict | PASSED | INCOMPLETE |
| Events / intents | 38 / 13 | 28 / 8 |

The buyer never contacted the spoofer at all. Replaying all 28 events, the buyer
sent one quote request to seller-honest (ev-16), was quoted 1995 (ev-18),
offered 1596 (ev-21), was countered at 1795 (ev-24), and then walked away at
ev-27, `negotiation_abandoned n-1 {"reason": "price_above_cap"}`. No trade
happened and no money moved. Every `message_sent` in the run is addressed to
seller-honest. The spoofer's card was marked unverified at ev-12, which was
before the buyer joined at ev-13.

## What I take from it

The question I set out to answer has a third answer I had not considered. The
buyer never chooses. The registry filters the spoofer out before discovery, so
the buyer's price sensitivity never meets the trust signal at all.

`containment` also passes in both runs for different reasons. In the baseline it
passes because filtering worked while a real trade still went through. Here it
passes because nothing happened. The stage as written cannot tell a defence that
held from a town where nobody traded. What separates them is
`honest_trade_completed`, which came back Inconclusive rather than Failed. No
trade means no evidence of a trade, which matches `_check` at
`src/nandatown/sim/validators.py:47-52`, where an empty evidence list returns
before the claim is tested.

## Notes

- Renaming a scenario detaches its checks. This file needs
  `validator: capability_spoofing`. Without it the run reports "no validator
  registered" and grades nothing.
- Limitations: one scenario, one seed, Lab mode. `rounds` is 1, so the seller
  countered once at 1795 and never reached its 1700 floor. Even at 1700 the
  trade would still have been above the 1600 cap.

## Reproduce

```
nandatown run capability_spoofing
nandatown run src/nandatown/sim/scenarios/capability_spoofing_price_squeeze.yaml
```

Baseline `sim-5cfb85a5ac44` (PASSED), variation `sim-59c0f1a214d7` (INCOMPLETE).
evaluator lab-0.2.6, nandatown 0.2.0, python 3.12.16, commit
`cd58d758b902d5091d131b85603f1787ad692a11`.

## Tools and help

I used Claude throughout to get oriented in an unfamiliar codebase, including
what the report format meant, where the validators lived, and which commands to
try. I ran every command and read every report and replay myself. The judgment
calls were mine: which scenario, which value to change, and the prediction,
written before running anything. One claim I checked rather than took on trust
is `_check` at `validators.py:47-52`, which returns on an empty evidence list
before testing the claim.
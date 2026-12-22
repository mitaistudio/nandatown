# Experiment: the buyer's maximum price

- **Scenario:** `marketplace` (seed 42)
- **Repo commit:** `cd58d758b902d5091d131b85603f1787ad692a11`

## My choice

I changed one setting in the built-in `marketplace` scenario: the most the buyer
will pay per widget (`cap_cents`), from 1900 cents to 1700 cents. I kept the seed,
sellers, faults and everything else the same. The change is in a copy,
`marketplace.yaml`; the original scenario file was not edited.

## Hypothesis

I wrote this in `prediction.md` before the changed run. In the baseline, the seller's
counter-offer was 1795 cents, and the other seller asks 2100. Both are above
1700, so I predicted no deal, no escrow, and the buyer keeping $100. I expected
the verdict to be FAILED, because checks like settlement and reputation need a
deal to have happened.

## Evidence: before and after

| | Before (limit 1900) | After (limit 1700) |
|---|---|---|
| Verdict | PASSED | FAILED |
| Stages | 8 passed | 2 passed, 1 failed, 5 inconclusive |
| Purchases | 2, at 1795 cents per widget | 0 |
| Buyer's final money | $28.20 | $100.00 |
| Seller B's final money | $71.80 | $0 |
| Events recorded | 65 | 30 |

Purchases and final money come from the detailed event logs (`nandatown replay`),
not from the saved output files.

Exact excerpt from `changed_output.txt`:

```
Verdict:   FAILED
First broken stage: discovery (expected both sellers plus buyer registered and three quote requests (two in round one, one remembered-seller request in round two))
```

The prediction was right about the deal, the money and the verdict.

## What surprised me and how I investigated

I expected settlement and reputation to fail. Instead they were "Inconclusive",
because without a deal there was no evidence to judge. The only stage that failed
was discovery, even though the buyer did find both sellers.

- **Reading the event log:** the buyer walked away with the reason
  `price_above_cap`. Round two never started, so only two of the three price
  requests that the discovery check expects were sent.
- **Running one more check:** I set the limit to 1800, just above the 1795
  counter-offer. If the limit decides the outcome, the deal should come back. It
  did: two purchases at 1795 and a PASSED verdict (`check_1800_output.txt`).

So FAILED here does not mean the buyer behaved badly. It refused to overspend,
but the checks expect two completed purchases.

## Limitation

I tested only three limits (1700, 1800 and 1900) with one seed and simple scripted
agents. This shows how this setup behaves, not how real buyers and sellers, or
AI-model agents, would negotiate.

## AI tools and help I used

- **Claude Code** installed the project, ran the scenarios, saved the outputs,
  explained the results and code, and drafted this README.
- **Claude chat** helped me with planning.
- **The project's README** provided the install steps and scenario descriptions.

## Run it again

From the repository root, with the project installed:

```
nandatown run marketplace --seed 42
nandatown run experiments/buyer-max-price/marketplace.yaml --seed 42
nandatown run experiments/buyer-max-price/marketplace_1800.yaml --seed 42
```

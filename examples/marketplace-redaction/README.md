# Can a reviewer verify a purchase without seeing the buyer’s price limit?

The built-in `marketplace` scenario hides the buyer’s total budget but exposes the maximum price per unit. I chose to hide that limit too because it reveals how much the buyer is willing to pay. I wanted to see which claims a reviewer could still check from the transaction record.

## Prediction before the modified run

I changed only `redact_fields` from `[budget_cents]` to `[budget_cents, cap_cents]`. The buyer’s limit stays at 1,900 cents per unit. Both runs use seed 42, the same agents, two rounds of two units each and one duplicated delivery.

I expected two payments of 3,590 cents each in both runs because redaction happens after trading. I predicted `not_enough_evidence` for negotiation and settlement because the evaluator needs the buyer’s limit as an integer to verify the price.

## What happened

In both runs, buyer-1 paid seller-b 7,180 cents across two orders. Each offer was accepted at 1,795 cents per unit (`events.jsonl` lines 29 and 54). The buyer’s limit was visible in the baseline and replaced by `"[redacted]"` in the modified `profile.json` at line 48.

| Check | Baseline | Limit hidden |
| --- | --- | --- |
| Negotiation and settlement | Passed | `not_enough_evidence` |
| Duplicate recognition | Passed | Failed |
| Privacy and ledger conservation | Passed | Passed |
| Overall verdict | Passed | Failed |

## Why did the duplicate check fail?

I checked for a second payment on the first order. In both traces, the seller sent delivery message `m-8` for `order-buyer-1-1` (ev-33). It arrived twice (ev-35 and ev-41), and the buyer recognized the repeat (ev-42). Each order had exactly one escrow release and one payment (ev-36/37 and ev-60/61).

[The runner](../../src/nandatown/sim/runner.py#L84-L90) evaluates the redacted profile. When the limit is a string, [the transaction check](../../src/nandatown/sim/validators.py#L618-L626) returns an empty list before reading the releases. [The duplicate check](../../src/nandatown/sim/validators.py#L961-L970) requires two entries in that list. This explains the failure even though the trace shows both releases.

The agreed price still reveals a lower bound on the buyer’s limit under this buyer’s rules. This experiment covers one scripted buyer and seed.

## Reproduce

From the repository root at `cd58d758b902d5091d131b85603f1787ad692a11` with the [scenario](marketplace.yaml) present, use Python 3.11+ in a virtual environment. I used Python 3.14.7 and evaluator `lab-0.2.6`.

```sh
python -m pip install -e .
export NANDATOWN_HOME="$(mktemp -d)"
nandatown run marketplace --seed 42
nandatown run examples/marketplace-redaction/marketplace.yaml --seed 42
```

The second command reports a failed verdict and exits with status 1. Run `nandatown verify` on each printed bundle directory. Both bundles verified and reproduced their recorded verdicts.

## Assistance

I chose the scenario and redaction setting and reviewed the prediction before the second run. I used Codex to inspect the course repository, run the simulations, compare the traces, investigate the validator and draft this write-up. I personally checked both traces and verified that each order had exactly one payment of 3,590 cents even though the first delivery arrived twice.

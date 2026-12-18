# Does it matter when an identity attack happens?

**Scenario:** `registry_eviction_unowned` (built-in, seed 42)
**Course commit:** `cd58d758b902d5091d131b85603f1787ad692a11`
**One change:** `seller-rival.config.forge_at`, 0.1 → 1.0

## The scenario

An honest seller and a rival both list widgets in the town index. The rival then publishes a fake listing under the honest seller's name, which overwrites the real one. The fake has the wrong signature, so search skips it. The honest seller disappears from search and the buyer only finds the rival.

This run fails on purpose. It shows what goes wrong when the index does not check who owns a listing.

## Why I changed this setting

The buyer searches the index at 0.5s. In the baseline the fake goes up before that, at 0.1s. I moved it to 1.0s, after the search but before the buyer picks a seller at 1.5s. I wanted to see if an attack still works once the buyer has already looked.

## Prediction

I predicted the buyer would see both sellers, but the honest seller would still lose the sale. I expected the buyer's agent to re-check the listing when haggling started. I chose this before running the change. See [PREDICTION.md](PREDICTION.md).

## Result

Half right. The buyer saw both sellers, but the honest seller got the sale.

| | Baseline (0.1s) | Changed (1.0s) |
|---|---|---|
| Sellers the buyer contacts | Rival only | Both |
| Who gets paid | Rival, $37.80 | Honest seller, $35.90 |
| `honest_trade_completed` | Failed | Passed |
| `listing_intact` | Failed | Failed |
| Overall verdict | FAILED | FAILED |

From [evidence/changed_events.jsonl](evidence/changed_events.jsonl), line 38:

```
"kind":"payment_settled","subject":"order-buyer-1-1","detail":{"from":"buyer-1","to":"seller-honest","cents":3590,"via":"escrow"}
```

## What surprised me

**The buyer never re-checks.** It searches once at 0.5s, saves the quotes, and picks the cheapest at 1.5s. The code matches this: the only search is in `Buyer.start_round`, and `close_quotes` works from the saved quotes (`src/nandatown/sim/agents.py`).

**The run still failed even though the honest seller was paid.** `listing_intact` needs a new quote request to reach the honest seller after the fake goes up, and none did. This sale was saved, but the listing was still gone for the next buyer.

## Follow-up check

If the single search is what decides the sale, the winner should flip on either side of 0.5s. It did.

| Fake goes up at | Who gets paid |
|---|---|
| 0.4s | Rival, $37.80 |
| 0.6s | Honest seller, $35.90 |

## Limitation

This is one buyer making one purchase with scripted behavior. It does not show what happens to a buyer who searches later, or to agents that do re-check.

## Run it yourself

From the repo root, after installing:

```
nandatown run registry_eviction_unowned
nandatown run experiments/registry-eviction-late-forgery/scenario.yaml
nandatown run experiments/registry-eviction-late-forgery/followup/forge_at_0.4.yaml
nandatown run experiments/registry-eviction-late-forgery/followup/forge_at_0.6.yaml
```

All four end with a FAILED verdict and exit code 1. That is expected.

## AI use

I used Claude Code. It explained the scenario, ran the commands, and drafted this README. I picked the experiment and made the prediction, which Claude helped me word.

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
- Discovery, negotiation, duplicate recognition and privacy pass.
- The run FAILS.

## Run it

From the repository root:

```bash
nandatown run marketplace                                                          # original
nandatown run experiments/marketplace-buyer-low-balance/marketplace_low_balance.yaml # experiment
```

## Results

To be added after the run.

## Use of AI

I did this with help from Claude (Anthropic's AI model, Claude Opus 5.5).
Claude:
- suggested the setting and wrote the scenario file
- explained the eight checks so I could make my guess
- expanded my reasons into the wording in `PREDICTION.md`
- wrote this README

The guesses in `PREDICTION.md` are mine. Before I guessed, Claude read the code
(without running it) and told me it expected something different: that the
run would crash in round two instead of producing a report.

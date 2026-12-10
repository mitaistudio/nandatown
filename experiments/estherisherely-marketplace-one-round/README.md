# Marketplace: rounds 2 -> 1

**Scenario:** `marketplace` (seed 42), NANDA Town commit `cd58d758b902d5091d131b85603f1787ad692a11`, evaluator lab-0.2.6, Python 3.11.5.

## Change
`buyer-1.config.rounds`: **2 -> 1**. Everything else is held fixed (agents, prices, seed 42, duplicate-delivery fault, scenario `name: marketplace`).

## Hypothesis (written before running)
With only one round there is no second transaction to reuse memory or add a second receipt, so I expected `memory_reuse` and `reputation` to be skipped/Inconclusive rather than Failed, and all other stages to be unaffected.

## Result
| Stage | Baseline (`sim-12dc437832fc`) | rounds=1 (`sim-39a49ac21fb5`) |
|---|---|---|
| discovery | Passed | **Failed** |
| negotiation | Passed | Inconclusive |
| settlement | Passed | Inconclusive |
| duplicate_recognized | Passed | **Failed** |
| reputation | Passed | **Failed** |
| memory_reuse | Passed | **Failed** |
| ledger_conserved | Passed | Passed |
| privacy | Passed | Passed |

Events 65 -> 43, intents 24 -> 15. Ledger: 10000 cents conserved in both runs.

## What surprised me and how I checked
My hypothesis was wrong: the stages failed instead of being skipped, and `duplicate_recognized` also failed. I checked the trace: `ev-34` (`message_duplicated`, delivery to buyer-1) and `ev-42` (`duplicate_recognized` by buyer-1) are both present, so the agent behaved correctly. In `src/nandatown/sim/validators.py` (marketplace validator, ~lines 949-986) the checks hard-code a two-round run: `len(quote_requests) == 3`, `len(released) == 2`, and final reputation `score == 2`.

**Conclusion:** the failures mean "differs from the two-round script", not "the agents misbehaved". The evaluator has no "not applicable" outcome.

**Limitation:** the validator is bound by scenario name, so a renamed scenario gets "no validator registered". A fair one-round evaluation would need a validator that reads `rounds`. Only one seed was run.

## Reproduce

    nandatown run src/nandatown/sim/scenarios/marketplace.yaml --out runs
    nandatown run experiments/estherisherely-marketplace-one-round/marketplace_one_round.yaml --out runs

## Tools and help
Claude (in the Chrome side panel) guided setup, suggested candidate settings, and pointed me to the validator code; it also warned that renaming the scenario detaches the validator. I chose the setting, wrote the hypothesis before running, ran both runs myself, and personally checked `ev-34`/`ev-42` in `events.jsonl` and the hard-coded counts in `validators.py`.
EOFcat > experiments/estherisherely-marketplace-one-round/README.md <<'EOF'
# Marketplace: rounds 2 -> 1

**Scenario:** `marketplace` (seed 42), NANDA Town commit `cd58d758b902d5091d131b85603f1787ad692a11`, evaluator lab-0.2.6, Python 3.11.5.

## Change
`buyer-1.config.rounds`: **2 -> 1**. Everything else is held fixed (agents, prices, seed 42, duplicate-delivery fault, scenario `name: marketplace`).

## Hypothesis (written before running)
With only one round there is no second transaction to reuse memory or add a second receipt, so I expected `memory_reuse` and `reputation` to be skipped/Inconclusive rather than Failed, and all other stages to be unaffected.

## Result
| Stage | Baseline (`sim-12dc437832fc`) | rounds=1 (`sim-39a49ac21fb5`) |
|---|---|---|
| discovery | Passed | **Failed** |
| negotiation | Passed | Inconclusive |
| settlement | Passed | Inconclusive |
| duplicate_recognized | Passed | **Failed** |
| reputation | Passed | **Failed** |
| memory_reuse | Passed | **Failed** |
| ledger_conserved | Passed | Passed |
| privacy | Passed | Passed |

Events 65 -> 43, intents 24 -> 15. Ledger: 10000 cents conserved in both runs.

## What surprised me and how I checked
My hypothesis was wrong: the stages failed instead of being skipped, and `duplicate_recognized` also failed. I checked the trace: `ev-34` (`message_duplicated`, delivery to buyer-1) and `ev-42` (`duplicate_recognized` by buyer-1) are both present, so the agent behaved correctly. In `src/nandatown/sim/validators.py` (marketplace validator, ~lines 949-986) the checks hard-code a two-round run: `len(quote_requests) == 3`, `len(released) == 2`, and final reputation `score == 2`.

**Conclusion:** the failures mean "differs from the two-round script", not "the agents misbehaved". The evaluator has no "not applicable" outcome.

**Limitation:** the validator is bound by scenario name, so a renamed scenario gets "no validator registered". A fair one-round evaluation would need a validator that reads `rounds`. Only one seed was run.

## Reproduce

    nandatown run src/nandatown/sim/scenarios/marketplace.yaml --out runs
    nandatown run experiments/estherisherely-marketplace-one-round/marketplace_one_round.yaml --out runs

## Tools and help
Claude (in the Chrome side panel) guided setup, suggested candidate settings, and pointed me to the validator code; it also warned that renaming the scenario detaches the validator. I chose the setting, wrote the hypothesis before running, ran both runs myself, and personally checked `ev-34`/`ev-42` in `events.jsonl` and the hard-coded counts in `validators.py`.

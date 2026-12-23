# Registry eviction without signatures: a pass for the wrong reason

**Question.** In `registry_eviction`, an owned registry stops a rival from replacing an honest seller's listing. What does the protecting: ownership, or the signature behind it?

**Why I picked this.** I am building an insurance broker where agents do the paperwork and only a licensed advisor gives advice. That only works if other agents can trust who they are dealing with, so I wanted to see what really protects an identity.

**The one change.** Auth layer: `hmac.v1` (default) to `plain.v1` (no signatures). Held fixed: seed 42, all three agents, `index.owned.v1` and every other layer. Only the description text also differs. NANDA Town commit `cd58d758b902d5091d131b85603f1787ad692a11`.

**Prediction, made before the changed run.** The run errors out, because the owned registry needs signatures to decide who owns a listing. **This was wrong.**

```
nandatown run registry_eviction
nandatown run experiments/registry-eviction-no-signatures/scenario.yaml
```

## Before and after

| | Baseline (`hmac.v1`) | Changed (`plain.v1`) |
|---|---|---|
| Verdict | PASSED | PASSED |
| Forged card | refused (`ev-15`): "not signed by the listing's key" | refused (`ev-14`): "version 1 is not above 1" |
| `signature_invalid` event | yes (`ev-14`) | none |
| Honest seller paid | 3590 cents (`ev-37`) | 3590 cents (`ev-36`) |

Same verdict, different reason.

## Why it still passed

The owned registry checks a replacement card twice (`src/nandatown/layers/registry_layer.py`, lines 115 to 120):

1. Is it signed by the listing's key? Under `plain.v1`, `verify` always returns true (`auth.py`, lines 27 to 29).
2. Is its version number higher than the current one?

The rival copies the honest card, so it reuses version 1 and fails the second check.

## Further check: a rival that raises the version number

If the version rule were real protection, it should also stop a rival that raises the number. This is a second change, so it is kept apart in `followup/`.

```
nandatown run experiments/registry-eviction-no-signatures/followup/smart_rival.yaml
nandatown run experiments/registry-eviction-no-signatures/followup/smart_rival.yaml --layer auth=hmac.v1
```

| | Signatures on | Signatures off |
|---|---|---|
| Original rival (version 1) | PASSED, refused by signature | PASSED, refused by version |
| Rival that raises the version | PASSED, refused by signature | **FAILED, forged card accepted** |

With signatures off, the forged card was recorded as a verified update (`ev-14`). The honest seller was still paid (`ev-36`), because the forged card kept the seller's name and the scripted buyer does not act on the card's "closed for business" note. The stage `honest_trade_completed` still reads Failed because the validator only counts orders placed after a forgery it has recorded, and here none was recorded.

## Conclusion

In this scenario, the signature is what protects the listing. The version rule only stopped a rival that did not raise the number, so the first PASSED was true but misleading.

**Limitation.** Scripted agents, one seed and one attack pattern. This does not show how agents driven by a model would behave.

## Files

- `scenario.yaml`: the changed scenario
- `PREDICTION.md`: the prediction and its result
- `evidence/`: report and event log for all four runs
- `followup/`: the second rival, separate from the main experiment

## Tools and help

Claude Code (Anthropic) did the technical work: it installed NANDA Town, ran the scenarios, compared the logs, read the code, wrote the second rival and drafted this README. It also suggested experiment options and possible predictions. I chose the experiment and committed to a prediction before the run. I then asked whether a smarter rival could take over the real seller, which led to the further check. I inspected the baseline and changed runs in the town viewer.

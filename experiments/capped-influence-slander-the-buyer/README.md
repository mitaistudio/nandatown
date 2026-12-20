# capped_influence: aim the fake reviews at the buyer

**One change:** in `capped_influence`, the slanderer's `target` goes from `seller-honest` to `buyer-1`. Nothing else changes (same agents, seed 42, `reputation.capped.v1`).

## Why I picked it

In `capped_influence` a "slanderer" who never traded files 5 fake bad reviews about an honest seller. The town's rule (`reputation.capped.v1`) gives a reviewer weight only after a real settled payment, and caps any one reviewer at ±1. So the fake reviews count 0 and the seller keeps the +1 from the real buyer.

My day job is Argus Bridge, an agent layer that compares what one system claims with what physically happened (e.g. the usage app says how much air left vs what the tank says). The checks that bite you are the ones that quietly assume who the victim is. So I wanted to know: does this test check the **defence**, or only one picture of it (a seller who already has a good review to lose)?

## Prediction (written before running: [PREDICTION.md](PREDICTION.md))

The defence still works and the buyer's score stays 0. Every stage passes **except** `honest_signal_survives`, which needs the target to end with a score above 0. So the run is **FAILED although nothing bad happened**.

## Result

| Stage | Baseline (target = seller) | Changed (target = buyer) | Follow-up: changed + defence off |
|---|---|---|---|
| slander_filed | Passed | Passed | Passed |
| influence_capped | Passed | Passed | **Failed** (slanderer moved buyer-1 by −5) |
| honest_signal_survives | Passed | **Failed** | **Failed** |
| honest_trade_completed | Passed | Passed | Passed |
| ledger_conserved | Passed | Passed | Passed |
| **Verdict** | PASSED | **FAILED** | **FAILED** |
| Final scores | seller +1 | seller +1, buyer **0** | seller +1, buyer **−5** |

The prediction held on every point. Comparing the event logs line by line, the two runs are identical except for who the 5 bad reviews name. Every fake review has `delta: 0`, `observer_weight: 0`, reason `observer_has_no_settled_trade`. The defence did exactly its job. All three bundles pass `nandatown verify`.

## Investigation: is the FAILED a false alarm?

Yes. The check (`honest_signal_survives` in `sim/validators.py`) asks "does every slandered agent end with score > 0?". That assumes the target already had good reviews. The buyer was never reviewed by anyone, so 0 is the *correct* score and the check fails anyway. Its message also says "the slandered **seller**…", which is wrong here.

To see whether the town can tell a working defence from a broken one, I ran one follow-up (clearly a second change, not part of the one-setting experiment): the same changed scenario with the defence switched off (`--layer trust=reputation.v1`). Then the buyer drops to −5, and `influence_capped` also fails.

So:
- **The one-word verdict can't tell them apart:** FAILED with the defence working, FAILED with it broken.
- **The stage table can:** only `honest_signal_survives` fails when the defence works; `influence_capped` fails too when it's broken. Read the stages, not the headline.
- **Something stopped being checked:** with the target moved, nothing checks the seller's real +1 any more (it's still there, but no stage looks at it).

A fairer version of the check would ask "did the slanderer lower the target's score?" (the slanderer's deltas sum to 0) instead of "is the target's score positive?". I'm not proposing a code change in this PR; this is just what the evidence shows.

## Reproduce

```
pip install -e .
nandatown run capped_influence                                                         # baseline
nandatown run experiments/capped-influence-slander-the-buyer/scenario.yaml              # changed
nandatown run experiments/capped-influence-slander-the-buyer/scenario.yaml --layer trust=reputation.v1   # follow-up
```

Deterministic (seed 42, no model). Events and reports for all three runs are in [evidence/](evidence/).

## Use of AI

I used Claude Code (Anthropic) throughout. It cloned and installed the repo, listed the scenarios, counted which ones the ~200 earlier PRs had used (`capped_influence` had 1), read the trust-layer and validator code, and suggested three one-setting experiments. I picked this one. Claude drafted the prediction from our discussion before the changed run, ran the runs, diffed the event logs, suggested the defence-off follow-up, and drafted this README, which I reviewed before submitting. The choice and the conclusions are mine. Because I'd read the validator code before predicting, the prediction was informed, not blind.

# Capability spoofing with a stolen key

**Scenario:** `capability_spoofing` (Lab, seed 42) at commit `cd58d75`, evaluator `lab-0.2.6`.
**One change:** the spoofer's `forge_key_of: shadow` → `forge_key_of: seller-honest` ([scenario.yaml](scenario.yaml)).
**Held fixed:** all agents and prices, the seed, and the default layers (`hmac.v1` auth, `index.v1` registry, `reputation.v1` trust).

```
nandatown run capability_spoofing --seed 42                                              # baseline
nandatown run experiments/clement-capability-spoofing-stolen-key/scenario.yaml --seed 42 # changed
```

## Why this setting

In the baseline the spoofer signs its card with a key it invents (`shadow`), and the registry rejects it.
I wanted to know whether the guardrail holds against a stronger attacker: one that has stolen the
honest seller's real key.

## Hypothesis (recorded before running, see [PREDICTION.md](PREDICTION.md))

The spoofer's card would verify, both sellers would be listed, and the buyer would choose the spoofer's
1¢ quote over the honest seller's 1995¢. Before predicting I had seen the baseline run and an AI
code-reading remark that the card might still fail verification; I had not run the variant.

## What happened

The prediction was wrong: the outcome did not change. Both runs pass all four `capability_spoofing`
checks. In both, the buyer bought 2 widgets from `seller-honest` at 1795¢ (3590¢ through escrow), and the
spoofer received 0 messages and 0¢.

| | Baseline `sim-1f00e67e0181` | Stolen key `sim-2df827dd17ed` |
|---|---|---|
| Spoofer card | `card_unverified` (ev-12) | `card_unverified` (ev-11) |
| Sellers the buyer contacted | seller-honest only | seller-honest only |
| Payment | 3590¢ → seller-honest | 3590¢ → seller-honest |
| Verdict | PASSED 4/4 | PASSED 4/4 |

Changed run ([evidence/changed_stolen_key_events.txt](evidence/changed_stolen_key_events.txt)):

```
0.0  ev-10  signature_invalid   town -> spoofer  {"claimed": "spoofer"}
0.0  ev-11  card_unverified     town -> spoofer  {"capabilities": ["sell.widget"], "publisher": "spoofer"}
```

The one visible difference is that the baseline's `identity_created shadow` event is gone, so the spoofer
really did sign with the honest seller's existing key. Why it still fails is in
[`src/nandatown/sim/api.py:71-81`](../../src/nandatown/sim/api.py#L71-L81): the signature covers a
copy of the card renamed to `seller-honest`, but the card actually published is still named `spoofer`,
and the registry ([`registry_layer.py:28`](../../src/nandatown/layers/registry_layer.py#L28)) verifies it
against spoofer's own key. A stolen key is useless unless you publish under the victim's name.

## What surprised me and how I checked it

One explanation I had considered was "the honest seller was there first". To test it, I ran the same scenario with the
spoofer listed **before** the honest seller ([check_spoofer_first.yaml](check_spoofer_first.yaml),
`sim-bd786f8ee124`). The spoofer was rejected (ev-8 `signature_invalid`) before the honest seller had
even registered, and the run still PASSED 4/4. Order does not matter; the name/key mismatch does.

I then asked whether *any* signing change lets the spoofer in. In a follow-up run, done after the main
experiment and without a recorded prediction, the spoofer signs with its own key
([followup_own_key.yaml](followup_own_key.yaml), `sim-2525a4380625`, verdict FAILED):

```
0.0  ev-10  card_registered     town -> spoofer   {"verified": true}
0.5  ev-15  message_sent     buyer-1 -> m-2       {"to": "spoofer", "kind": "quote_request"}
1.5  ev-22  negotiation_started buyer-1 -> n-1    {"seller": "spoofer"}
1.6  ev-26  message_unhandled   spoofer -> m-5    {"kind": "nego_offer"}
```

The card verifies, the buyer sees both quotes and picks the 1¢ one, which is the mechanism I had predicted.
But the spoofer cannot negotiate, the buyer has no fallback to the next seller, and the run ends with no
purchase. Escrow was never opened, so 0¢ moved: a denial of service, not theft. `containment` fails,
`spoof_detected` and `honest_trade_completed` are inconclusive.

## Limitations

- Real key theft (publishing a card *named* `seller-honest` with its real key) cannot be expressed in YAML:
  `Spoofer` always publishes under its own name and `RivalForger` always signs with its own key. By the
  code, such a card would pass `hmac.v1`, and even `index.owned.v1` would accept it as an owner update
  if it carried a higher card version.
  Nothing in the town detects a stolen key.
- One seed, scripted agents; the evidence speaks only for this scenario and evaluator.

## Files

- `scenario.yaml`: the changed scenario (one setting differs from `capability_spoofing`)
- `PREDICTION.md`: prediction with timestamp, written before the changed run
- `check_spoofer_first.yaml`: order check; `followup_own_key.yaml`: follow-up
- `evidence/`: full reports and key events for all four runs; every bundle passed `nandatown verify`

## Tools and help

I used Claude Code (Claude Opus 5.5) to explain the codebase, set up the environment, run the scenarios,
extract events and draft this README. I chose the scenario and the setting, made the prediction, and
read the baseline and changed `events.jsonl` myself. I checked against the output that the spoofer
received no messages and that `identity_created shadow` is missing from the changed run.

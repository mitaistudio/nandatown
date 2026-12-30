# Hiding the sellers' walk-away price from the record

**Scenario:** `marketplace` (seed 42), nandatown 0.2.0, evaluator lab-0.2.6
**One change:** add `floor_cents` to `redact_fields`

```diff
-redact_fields: [budget_cents]
+redact_fields: [budget_cents, floor_cents]
```

File: [`marketplace_floor_private.yaml`](marketplace_floor_private.yaml)

## Why this setting

I have been building a tool for negotiations between several parties, where each
side tells an AI facilitator its limits in private. In a real negotiation, the
secret that matters most is a party's walk-away price, and every party has one.

My first idea was to hide the buyer's walk-away price (`cap_cents`). I ran it,
then found that PR #215 had already tested exactly that change. It found that
the agents behaved the same and the run still failed. My run reproduced that
result. So I asked the next question instead: is this about the buyer's cap
specifically, or does hiding *any* party's walk-away price blind the checker?
The sellers' `floor_cents` is the same kind of secret on the other side of the
table.

## Hypothesis (stated before running)

I expected the same behavior as hiding the cap: the agents would trade exactly
as before, and the checker would fail the run because it cannot read the
sellers' limits. I made this prediction after my cap run, so it tests whether
the effect applies to both sides, not whether it exists.

What I would compare: the agreed price per unit, the number of settled orders
(2 in the original run), and the stage verdicts.

## Result

| | Original | `cap_cents` private (repeats #215) | `floor_cents` private |
|---|---|---|---|
| Agreed price per unit | 1795, 1795 | 1795, 1795 | 1795, 1795 |
| Settled orders | 2 (to seller-b, 3590 each) | 2 (same) | 2 (same) |
| Events | 65 | identical apart from the run ID | identical apart from the run ID |
| `privacy` | Passed | Passed | Passed |
| `negotiation`, `settlement` | Passed | Inconclusive | Inconclusive |
| `duplicate_recognized` | Passed | **Failed** | **Failed** |
| Verdict | PASSED | **FAILED** | **FAILED** |

Bundles: `runs/sim-ad9c2e9d2071` (original), `runs/sim-5ac4c8ed5329` (cap),
`runs/sim-cb8a06293008` (floor).

Hiding either side's walk-away price gives the same result. The agents trade
exactly as before, but the checker can no longer confirm the trade.

## Investigation

1. **Redaction happens after the run.** `src/nandatown/layers/privacy.py`
   removes declared fields "from exported records". The sellers still knew
   their floors and negotiated the same way. Diffing the `events.jsonl` files
   shows only the run ID changed.
2. **The checker reads the exported copy.** In `profile.json`, both sellers'
   `floor_cents` are now `"[redacted]"`. To confirm that each agreed price is
   between the seller's floor and the buyer's cap, the checker needs both as
   integers. So `negotiation` and `settlement` became Inconclusive ("requires
   ... integer price terms", `validators.py:611`).
3. **That turned into a failure.** `duplicate_recognized` needs two released
   escrows from the settlement check (`validators.py:966`). With settlement
   unreadable, it counted zero and failed, although the duplicate was handled
   the same way as in the original run.
4. **Why `budget_cents` was safe to hide.** The checker reads `cap_cents`,
   `quantity`, `floor_cents` and `ask_cents` from the configuration
   (`validators.py:618-632`). It never reads `budget_cents`. That explains why
   the original scenario's redaction passes: a field can be hidden without
   cost only if the checker does not need it as evidence. On the same logic,
   hiding `ask_cents` or `quantity` should break the checks the same way. I
   have not run those.

**What I learned:** hiding a field from the record also hides it from the
auditor, whichever side it belongs to. The checker cannot confirm that a price
stayed within limits it is not allowed to see. Privacy and verifiability pull
against each other. A mediator faces the same tension when it promises each
party confidentiality and still has to show that the deal was fair to both. One
way to resolve it would be for the checker to see the private limits while the
exported record does not. In this build both read the same copy.

**Open question:** should unreadable inputs make a stage fail, or should it
report that there was not enough evidence? Here a run where nothing went wrong
was marked FAILED.

**A side finding:** my first attempt also renamed the scenario. A scenario's
`validator` defaults to its `name` (`scenario.py:73`), so the rename silently
disabled every check specific to `marketplace` (verdict INCOMPLETE). I reverted
the name so that the diff is exactly one line.

## Use of AI

I used Claude Code (Opus) to install nandatown and to list possible
one-setting changes. I picked the walk-away price, in line with my interest in
AI-aided negotiation, and wrote the hypotheses myself. Claude suggested the
rename that broke the first run, then traced the cause in the source. It found
PR #215 when checking for overlap before submitting. It also ran the bundle
comparisons and drafted this README, which I reviewed and edited.

## Reproduce

From the nandatown repository, with the scenario file copied in:

```bash
nandatown run marketplace
nandatown run marketplace_floor_private.yaml
```

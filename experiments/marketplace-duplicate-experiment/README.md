# Marketplace: a duplicated purchase order ships twice, and every check passes

**Scenario:** `marketplace` at commit `cd58d758`, seed 42. No code is changed; this folder adds two scenario copies and notes.

## The change
One fault rule added; the original rule is kept.

```yaml
faults:
  - action: duplicate      # original: duplicate the first delivery
    kind: delivery
    nth: 1
  - action: duplicate      # added
    kind: purchase_order
    nth: 1
```

Held fixed: seed 42, every agent setting, the original delivery fault, all layers. `validator: marketplace` is set because the copy is renamed.

**Why:** the scenario tests duplicate recognition on one message type, `delivery`. This checks whether that protection covers a message it didn't plan for.

## Prediction
Recorded before running, in [`PREDICTION.md`](PREDICTION.md). Traced through `agents.py`, `transport.py` and `validators.py`: the seller receives order 1 twice and, having no duplicate check (`agents.py:75-85`), ships it twice. The buyer pays once and recognises the extra deliveries as repeats. All 8 checks pass, because no check reads the seller's stock.

## Result
PASSED on all 8 checks, matching the prediction in every count.

| | Normal run | With the duplicate |
|---|---|---|
| Verdict | PASSED, 65 events | PASSED, 70 events |
| Orders sent by the buyer / received by the seller | 2 / 2 | 2 / **3** (`ev-33`, `ev-36`, `ev-62`) |
| Deliveries sent | 2 | **3** (`ev-34`, `ev-37`, `ev-63`) |
| Repeats recognised by the buyer | 1 | **2** (`ev-45`, `ev-47`) |
| Escrow releases | 2 | 2 (`ev-39`, `ev-65`) |

The seller shipped 6 widgets and was paid for 4. Its stock ends at 4 instead of 6, but no event records stock, so that number comes from the code (`agents.py:82`), not the trace.

## Further check: seller-b stock 10 → 5
[`followup_stock5.yaml`](followup_stock5.yaml), one change from the run above. Purpose: test whether the stock lost in round 1 causes a failure later.

FAILED. Round 1 is identical. In round 2 the seller has 1 widget left, so it replies `order_rejected` ("out of stock", `ev-63`). The buyer has no handler for it: the run records `message_unhandled` (`ev-65`, `agents.py:37-41`) and ends, with the buyer's 3,590 cents still in escrow (`ev-60`). `ledger_conserved` still passes, because escrow counts toward the total.

| Check | Stock 10 | Stock 5 |
|---|---|---|
| settlement | Passed | Inconclusive |
| duplicate_recognized | Passed | **Failed** |
| reputation | Passed | Failed |
| other five | Passed | Passed |

The report names `duplicate_recognized` as the first broken stage, although both repeats were recognised (`ev-45`, `ev-47`). It fails only because it needs exactly two escrow releases (`validators.py:968`). The real cause is the stock used up by round 1's duplicate.

## Limitations
- Stock is not recorded in the trace, so the link between the round 1 duplicate and the round 2 rejection comes from reading the code.
- The agents are scripted and the runs deterministic: this shows a gap in this seller's code and these checks, not general agent behaviour.

## Related work
After recording my predictions, I found that #198 (duplicated purchase order, stock 4 follow-up) and #184 (seller stock 3, the same `duplicate_recognized` misattribution) reached similar findings independently. This version keeps the original delivery fault alongside the new one, and uses stock 5.

## Reproduce
```
nandatown run marketplace
nandatown run experiments/marketplace-duplicate-experiment/scenario.yaml
nandatown run experiments/marketplace-duplicate-experiment/followup_stock5.yaml
```

## Use of AI
To help run these experiments, I used Claude Code to set up the repo and environment, offer possible changes, run the scenarios, and summarize the experiment's flow in an artifact. Claude Code also helped me find specific lines in the code to trace how the code would perform.

I decided which specific variables to modify after reviewing possible options presented by Claude. I also traced line by line and recorded my predictions before each run.

I checked that a duplicate message was delivered in the events.jsonl file by finding two matching message_delivered lines for a purchase_order.

Claude Code drafted this README and the PR description from my notes, which I then reviewed.

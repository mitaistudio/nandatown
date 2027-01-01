# Experiment: duplicate the first purchase_order (marketplace)

## Setup
- Scenario: marketplace (copy: `scenario.yaml` in this folder)
- Commit: cd58d758b902d5091d131b85603f1787ad692a11
- Change: added one fault rule — `action: duplicate, kind: purchase_order, nth: 1`
- Held fixed: seed 42, all agents and their settings, the existing duplicate-`delivery` fault, all layers, max_time
- Promise being tested: duplicate recognition ("each effect applies once") outside the one message type the scenario planned for

## Prediction (written before running, 2026-12-31; recorded from the fillable diagram page)

### Trace 
| Step | Prediction |
|---|---|
| Order 1 sent | rule 1 (purchase_order) counter 0 → 1, fires: seller receives 2 copies |
| Seller | replies once per copy: D1 then D2; stock 10 → 8 → 6 |
| D1 sent | rule 0 (delivery) counter 0 → 1, fires: 2 arrivals |
| D2 sent | rule 0 counter 1 → 2, doesn't fire: 1 arrival |
| Buyer, order 1 | 3 arrivals: D1 1st copy is new; 2 repeats (duplicate_recognized); 1 escrow release; 1 rating |
| Round 2 | 1 quote request (remembered seller) |
| Order 2 sent | rule 1 counter 1 → 2, doesn't fire: 1 copy; stock 6 → 4 |
| D3 sent | rule 0 counter 2 → 3, doesn't fire: 1 arrival; new; no round 3 |

### Totals 
| events.jsonl count | Prediction |
|---|---|
| message_duplicated | 2 |
| message_sent, kind purchase_order | 2 |
| message_sent, kind delivery | 3 |
| message_delivered, kind delivery | 4 |
| duplicate_recognized | 2 |
| escrow_released | 2 |
| reputation_updated | 2 |
| message_sent, kind quote_request | 3 |
| Seller-b stock at end | 4 |

### Checks 
| Check | Prediction | Reason |
|---|---|---|
| discovery | Passed | 3 quote requests sent |
| negotiation | Passed | Price is agreed |
| settlement | Passed | 2 of each |
| duplicate_recognized | Passed | 2 duplicates recognized |
| reputation | Passed | 2 score updates with a good rating. |
| memory_reuse | Passed | 3 quote_requests |
| ledger_conserved | Passed | escrow unaffected by duplicate |
| privacy | Passed | Unaffected by duplicate |
| **Overall verdict** | **PASSED** | |

### Notes
"Nothing reviews if the qty on the seller side is correct which it is not."

### How the prediction was built
Traced line by line through agents.py, transport.py and validators.py with a diagram page. Claude pointed out misreadings with file:line references (counters don't reset between rounds; nth is a target, not an index; settlement doesn't count deliveries); the answers are mine.

## Results (run 2026-12-31, seed 42)

Verdict: PASSED, 4.3 s, 70 events (normal run: PASSED, 4.3 s, 65 events).

| events.jsonl count | Predicted | Actual |
|---|---|---|
| message_duplicated | 2 | 2 (purchase_order ev-32, delivery ev-35) |
| message_sent, purchase_order | 2 | 2 (ev-31, ev-61) |
| message_delivered, purchase_order | (implied 3) | 3 (ev-33, ev-36, ev-62) |
| message_sent, delivery | 3 | 3 (ev-34, ev-37, ev-63) |
| message_delivered, delivery | 4 | 4 |
| duplicate_recognized | 2 | 2 (ev-45, ev-47) |
| escrow_released | 2 | 2 (ev-39, ev-65) |
| reputation_updated | 2 | 2 |
| quote_request sent | 3 | 3 |
| Seller stock at end | 4 | not recorded in any event (inferred: 3 purchase_order arrivals x 2) |

All 8 checks: predicted Passed, actual Passed. Prediction matched in full.

Order 1 timeline: escrow 3590 held ev-30 -> order sent ev-31, duplicated ev-32 -> copies arrive ev-33 (1.8 s), ev-36 (1.9 s) -> seller replies D1 ev-34 (duplicated ev-35) and D2 ev-37 -> first D1 copy arrives ev-38, escrow released ev-39 -> D2 arrives ev-44 and D1's second copy ev-46, each recognized (ev-45, ev-47).
Detail: D2 (2.0 s) arrived just before D1's second copy (2.0000000000000004 s), a floating-point tie; counts unchanged.

The 5 extra events vs normal run: message_duplicated (purchase_order), a 2nd message_delivered (purchase_order), message_sent + message_delivered for the extra delivery, and a 2nd duplicate_recognized.

## Further check: seller-b stock 10 → 5 (`followup_stock5.yaml`)
One change from the duplicate run above; everything else held fixed (seed 42, both fault rules).
Purpose: make the stock lost to the duplicate visible.

### Prediction (written before running, 2026-12-31)
"The buyer doesn't have any way to handle rejected orders. I think that many tests will now fail b/c there won't be a second delivery to the buyer."

### Results
Verdict: FAILED (exit 1), 4.3 s, 66 events. First broken stage reported: duplicate_recognized.

| Check | Duplicate, stock 10 | Duplicate, stock 5 |
|---|---|---|
| discovery | Passed | Passed |
| negotiation | Passed | Passed |
| settlement | Passed | Inconclusive: "missing escrow release evidence for one of two transactions" |
| duplicate_recognized | Passed | Failed: "the duplicated delivery must be recognized and released once" |
| reputation | Passed | Failed: "expected the winning seller to end with reputation 2" |
| memory_reuse | Passed | Passed |
| ledger_conserved | Passed | Passed (10000 cents conserved) |
| privacy | Passed | Passed |

Round 1 identical to the stock-10 run (same event IDs ev-30..ev-47: both duplicates recognized ev-45, ev-47).
Round 2: order 2 sent ev-61 -> seller replies order_rejected "out of stock" ev-63 (stock 5 -> 3 -> 1 after order 1's two copies; order 2 needs 2)
-> buyer has no handler: message_unhandled ev-65 (agents.py:37-41 records it and returns; no crash) -> run ends ev-66.
Buyer's 3,590 cents for order 2 held in escrow ev-60, never released or refunded; ledger still passes because escrow counts toward the total.
duplicate_recognized fails only because len(released) == 1, not 2 (validators.py:968), even though both duplicates were recognized.

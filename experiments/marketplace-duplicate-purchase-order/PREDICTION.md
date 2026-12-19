# Prediction (written before running the changed scenario)

Commit tested: `cd58d758b902d5091d131b85603f1787ad692a11` (mitaistudio/nandatown main)

At this point I had run the unchanged `marketplace` scenario once (PASSED).
I had **not** run `scenario.yaml` in this folder.

## The one change

`faults[0].kind`: `delivery` → `purchase_order`

Everything else stays the same as `src/nandatown/sim/scenarios/marketplace.yaml`:
seed 42, the same three agents and configs, default layers, `action: duplicate`,
`nth: 1`, `redact_fields`, `max_time`.

## Why this setting

Duplicate delivery is normal in this town: the README says delivery is
at least once, so a participant has to recognize work it has already handled.
The built-in scenario duplicates only the seller's `delivery` message, which
the buyer receives. That tests the side of the trade where money moves.
I wanted to know whether the other side, where goods move, is protected too.

From reading the reference agents (`src/nandatown/sim/agents.py`):

- The buyer keeps a set of released order ids and ignores a second
  `delivery` for the same order (line 159).
- The seller's `handle_purchase_order` (line 75) has no such check. It
  subtracts stock (line 82) and replies with a `delivery` every time the
  message arrives.

## What I expect

1. The first purchase order reaches the winning seller twice. The seller
   subtracts stock twice and sends two `delivery` messages for the same
   order id.
2. The buyer releases escrow for the first delivery and logs
   `duplicate_recognized` for the second, so the buyer pays once.
3. Money is conserved, and the run probably still says **PASSED** on every
   stage. The settlement and duplicate checks in `validators.py` look at
   purchase orders, escrow and the buyer's duplicate recognition. I did not
   see a check that counts deliveries per order or reads seller stock.
4. So the seller should end up shipping 2 more widgets than it was paid for,
   and nothing in the report should say so.

## What would prove me wrong

- Any stage fails or turns inconclusive (for example, a check I missed
  that counts deliveries per order).
- The trace shows only one `delivery` message for the first order.
- The buyer pays twice.

# NANDA Town Experiment: Preferred Seller Stock Depletion (`marketplace`)

## 1. Scenario & Commit
- **Scenario:** `marketplace` (seed 42)
- **Base Commit:** `cd58d758b902d5091d131b85603f1787ad692a11`
- **Baseline Run ID:** `sim-be5f4c9653d4`
- **Modified Run ID:** `sim-40e1ebff1e55`

## 2. Setting Changed & Hypothesis
- **Change:** In `marketplace.yaml`, changed `seller-b` (the lower-asking seller) inventory `stock` from `10` → `2`. Held all other parameters fixed (`buyer-1` buys `quantity: 2` across `rounds: 2`, `seller-a` keeps `stock: 10`, `seed: 42`).
- **Why & Hypothesis:** In the baseline run, `buyer-1` selects `seller-b` (`ask_cents: 1995` vs `2100`) in Round 1 and reuses `seller-b` via memory in Round 2 (total demand = 4 widgets). I hypothesized that reducing `seller-b` stock to `2` would allow Round 1 to succeed, but cause Round 2 to fail or force the buyer to fall back to `seller-a` once `seller-b` runs out of stock.

## 3. Before vs. After Evidence
- **Baseline (`stock: 10`, `sim-be5f4c9653d4`):** Overall verdict **PASSED** (8/8 stages passed, 100%). 65 events and 24 intents recorded. Both rounds settled through escrow (`[ev-30, ev-36, ev-55, ev-60]`).
- **Changed (`stock: 2`, `sim-40e1ebff1e55`):** Overall verdict **FAILED** (5/8 stages passed, 62.5%; 2 Failed, 1 Inconclusive). 61 events and 22 intents recorded.
- **Trace Evidence (`runs/sim-40e1ebff1e55/events.jsonl`):**
  - Round 2 negotiation still succeeded (`negotiation: Passed`), and `buyer-1` locked 3590 cents in escrow (`ev-55`).
  - Upon receiving `purchase_order`, `seller-b` replied with `order_rejected` (`ev-58`: `{"order_id":"order-buyer-1-2","reason":"out of stock"}`).
  - `buyer-1` logged `message_unhandled` (`ev-60`: `{"kind":"order_rejected"}`), leaving `settlement` **Inconclusive** (`missing escrow release evidence for one of two transactions`) and `reputation` **Failed** (score 1 instead of 2).

## 4. Investigation of Surprising Findings
- **Surprise 1 (Coupled Validator Failure):** Even though Round 1 duplicate delivery occurred and was properly recognized (`[ev-34, ev-42]`), the `duplicate_recognized` stage switched from `Passed` to `Failed` (and was named the `First broken stage`).
  - **Investigation:** I inspected `src/nandatown/sim/validators.py` (lines 965–970) and found the check requires `bool(dup_fault) and bool(recognized) and len(released) == 2`. Because Round 2 escrow never released (`len(released) == 1`), the validator failed `duplicate_recognized` despite the agent handling the duplicate correctly.
- **Surprise 2 (Locked Escrow & Unchecked Stock):** In `src/nandatown/sim/agents.py` (lines 53–83), `Seller` only checks `self.stock < body["quantity"]` inside `handle_purchase_order`—after quoting and negotiating with zero stock. Furthermore, `Buyer` (lines 87–168) has no `handle_order_rejected` handler, so the 3590 cents in Round 2 escrow (`ev-55`) remain locked without refund or fallback to `seller-a`.

## 5. Tools & Help Used
- Used AI assistant (Gemini) to navigate CLI commands, locate scenario/validator files, and structure documentation.
- I personally chose the `marketplace` stock depletion experiment, ran both simulations locally, and verified the exact event IDs (`ev-55` to `ev-60`) in `events.jsonl` and line 968 of `validators.py`.

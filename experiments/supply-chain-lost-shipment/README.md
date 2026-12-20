# Supply Chain: Lost Shipment Experiment

## 1. Choice

- **Baseline scenario:** `supply_chain`
- **NANDA Town commit:** `cd58d758b902d5091d131b85603f1787ad692a11`
- **Random seed:** 42

I changed the first `part_delivery` fault from `action: delay` to `action: drop`, keeping all other behavioural settings and the random seed fixed. I wanted to understand how agents would respond to a missing shipment, a common real-world disruption, and the knock-on effects across the supply chain.

## 2. Hypothesis

Initially, I expected the funds to be refunded. However, before running the modified scenario, I examined the source code defining the agents’ behaviour and found no delivery deadlines or automatic refund mechanisms. I therefore predicted that no cart would be assembled, the axle supplier would remain unpaid, and the customer's and manufacturer's payments would remain in escrow.

## 3. Evidence

| Outcome            | Baseline | Modified     |
| ------------------ | -------- | ------------ |
| Parts delivered    | 2/2      | 1/2          |
| Cart delivered     | Yes      | No           |
| Outstanding escrow | 0 cents  | 10,450 cents |
| `procurement`      | Passed   | Passed       |
| `milestones`       | Passed   | Failed       |
| `assembly_order`   | Passed   | Inconclusive |
| `customer_settled` | Passed   | Inconclusive |
| `ledger_conserved` | Passed   | Passed       |
| Overall verdict    | PASSED   | FAILED       |

In the baseline, despite the axle arriving one second late, the cart was delivered and all escrow payments were released (`evidence/baseline/events.jsonl`, lines 55–67).

In the modified scenario, the axle delivery message was dropped (`evidence/lost-shipment/events.jsonl`, line 51). The wheel arrived and its supplier was paid, but no reorder or refund occurred. No cart was assembled, and the axle supplier remained unpaid.

Consistent with my hypothesis, 74.6% of the system's initial funds remained in escrow (10,450 of 14,000 cents), comprising the customer's 10,000-cent payment and the manufacturer's 450-cent axle payment.

## 4. Investigation

What surprised me was that `ledger_conserved` passed despite nearly 75% of the system's funds remaining in escrow. I wanted to understand whether the validator distinguished outstanding escrow from successfully settled payments.

I reconstructed the final balances from the event log:

- Agent wallets: 3,550 cents
- Outstanding escrow: 10,450 cents
- Total: 14,000 cents

Examining `src/nandatown/sim/validators.py` (line 146) confirmed that the validator accounts for both wallet and escrow balances. While it correctly measures financial conservation, no check explicitly verifies whether all outstanding escrow balances have been resolved through payments or refunds.

**Limitation:** The scenario uses scripted agents, so the experiment does not establish whether LLM-driven agents would exhibit the same failure or recognise the missing shipment and attempt recovery.

## 5. AI and other assistance

I consulted the NANDA Town documentation to understand how to configure and run simulations, and used Claude Code to navigate the repository and summarise the available scenarios.

I selected the supply chain scenario, ran the baseline, decided which setting to change and formulated my hypothesis. I then instructed Claude to modify the configuration and run the modified scenario.

I independently compared both event logs, confirming the change from `message_delayed` to `message_dropped` at line 51 and the absence of subsequent reorders or refunds. I also manually reconciled the final wallet and escrow balances.

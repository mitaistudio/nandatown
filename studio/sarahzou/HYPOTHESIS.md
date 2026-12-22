# Hypothesis (written before running the changed scenario)

**Scenario:** `supply_chain` (built-in), nandatown commit `cd58d75`, seed 42
**Baseline run:** `sim-6a06813e5c31` (PASSED, 14000 cents conserved)
**Change:** `maker` `balance_cents` 2000 → 700
**Held fixed:** customer price (10000) and balance (12000), all four supplier prices, the `part_delivery` delay fault, and the seed.

## Why I chose it

In the baseline the maker starts with 2000 cents, well above the 750 it pays its winning suppliers (axle 450 + wheel 300). In real supply chains a manufacturer often does not have enough cash on hand to pay every supplier up front. It bridges the gap with a customer deposit, supplier credit or a short-term loan.

I want to see what this maker does when the suppliers' winning bids add up to more than the cash it holds. 700 is a deliberately tight number: it covers either part on its own (450 or 300), but not both (750). So the outcome depends on what the maker does about that 50-cent gap.

My prediction is based on business intuition and on reading the baseline trace. I wrote it before reading the maker's agent code and before running the change.

## Why not the other candidates

- **Removing the delay fault:** the baseline already passes with the delay in place, so removing it would most likely just shift timings. There is little to analyse.
- **Letting a later bidder see the earlier bid:** this changes the bidding protocol itself rather than one configuration setting, so it is out of scope for a one-setting experiment.
- **Also considered:** a price tie between the two axle suppliers (which one wins?), and a dropped rather than delayed part delivery (which stages break?). Both are valid. I found the working-capital gap the most realistic and the most interesting.

## Possible outcomes for the 50-cent gap

1. **Stall:** the maker pays one supplier, cannot pay the second, and the run stops before assembly.
2. **Rescued by timing:** the customer's payment reaches the maker before the second part payment is due, so everything completes.
3. **Customer deposit:** the maker asks the customer for a deposit up front and uses it to pay the suppliers.
4. **Supplier credit:** one supplier ships on short-term credit and the maker pays it once the customer's money arrives.
5. **Short-term loan:** the maker borrows the shortfall, possibly with interest, and repays it after the customer pays.
6. **Re-bid:** the maker runs another bidding round to push a supplier's price down until the total fits within 700 (it needs 50 cents off in total).

Outcomes 3–6 are what a real manufacturer would do. They will only happen here if the scripted maker was written to do them. In the baseline the customer's money stays in escrow until the product is delivered, so I do not expect 2 or 3.

## Prediction

**What a real manufacturer would do: 4 (supplier credit).** Trade credit is the most common way to bridge a short cash gap like this; Amazon-style negative cash conversion cycles rely on it. With supplier credit every stage would pass.

**What I expect this simulation to do: 1 (stall).** When the maker places a part payment into escrow, it has to check that its balance is sufficient. After holding the first part's payment it will not have enough for the second. Without both parts it cannot assemble, and without assembly it cannot deliver to the customer. So the run stops before assembly.

Stage by stage, for the simulation:

- `procurement`: **Passed.** Bidding does not depend on the maker's cash.
- `milestones`: **Will not pass.** The second part's escrow cannot be funded.
- `assembly_order`: **Will not pass.** Assembly is never reached.
- `customer_settled`: **Will not pass.** The product is never delivered, so the customer never pays.
- `ledger_conserved`: **Passed,** with 12700 cents conserved (12000 + 700). Money is only moved or held, never created or destroyed, so there is no reason the total should change.
- `privacy`: **Not sure.** It was Not tested in the baseline.

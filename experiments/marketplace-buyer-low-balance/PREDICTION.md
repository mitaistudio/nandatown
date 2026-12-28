# Prediction: buyer's balance_cents 10000 -> 5000

Written on 2026-12-28, before the experiment was run. This file is not edited
after the run; the results go in the README.

## The change

In the built-in `marketplace` scenario, the buyer starts with 5,000 instead of
10,000. Every other setting is unchanged.

Each round costs 2 × 17.95 = 3,590, which the buyer puts into escrow before the
seller ships. After round one the buyer has only 1,410 left, so it cannot
afford round two. All the money in this run starts with the buyer, so the total
is 5,000.

## Expected behaviour

- The run finishes normally and produces a report.
- **Round one works as in the original.** The buyer finds the sellers, agrees on
  a price with seller-b, pays through escrow and receives the widgets.
- **Round two breaks down at payment.** The buyer still agrees on a price, but
  it doesn't have enough money to put the second 3,590 into escrow, so the
  second purchase can't be completed.

## Expected check results

| Check | Prediction | Reason |
|---|---|---|
| Discovery | Pass | The buyer finds the sellers through the index. Its balance plays no part in finding them. |
| Negotiation | Pass | The price cap hasn't changed, so the buyer and seller-b should agree on 17.95 in both rounds. The balance only matters once it's time to pay. |
| Settlement | Fail | Only round one goes through escrow. In round two the buyer doesn't have enough money to put the payment into escrow, so the second transaction is never paid for. |
| Duplicate recognition | Pass | The duplicated delivery happens in round one, when the buyer can still pay. It should be recognized and paid for only once, as in the original. |
| Reputation | Fail | Seller-b only completes one sale, so it gets one good rating and ends with a score of 1, not the expected 2. |
| Memory reuse | Fail | I don't think the buyer will complete round two with the seller it remembered, because it can't afford the second purchase. |
| Money total | Fail | When the buyer runs short in round two, I expect money to go missing somewhere, so the total won't stay at 5,000. |
| Privacy | Pass | The buyer's budget should stay hidden. Changing the balance doesn't change which fields are hidden. |

**Will fail:** settlement, reputation, memory reuse, money total
**Not tested:** none
**Overall:** FAILED

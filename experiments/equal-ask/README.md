# Marketplace: equal asks show the buyer breaks ties by name, then never re-quotes

## Choice

I started from the built-in `marketplace` scenario: two sellers, one buyer, two
rounds of buying 2 widgets with haggling, escrow, a duplicated delivery,
reputation and memory.

In the original, seller-a asks 2100¢ and seller-b asks 1995¢, so the buyer
always picks seller-b and then remembers it as its "preferred seller". I wanted
to test how strong that preferred-seller designation is. If both sellers come
to the table with the same opening offer, why wouldn't the buyer field quotes
from both again in round two?

Base: `marketplace` at commit `cd58d75`, nandatown 0.2.0, evaluator
lab-0.2.6, seed 42.

**One setting changed:** seller-a's `ask_cents`, 2100 → 1995. Everything else
is identical, including the hidden floors (seller-a 1800¢, seller-b 1700¢) and
seed 42.

```diff
-    config: {sku: widget, ask_cents: 2100, floor_cents: 1800, ...}
+    config: {sku: widget, ask_cents: 1995, floor_cents: 1800, ...}
```

## Hypothesis (written before running, see `HYPOTHESIS.md`)

With equal asks, the buyer would split its business: one round with seller-a
and one with seller-b. I assumed the buyer would ask both sellers for quotes
again each round, and that equal prices would make the choice a toss-up.

## Evidence

```bash
nandatown run marketplace                                       # original
nandatown run experiments/equal-ask/marketplace_equal_ask.yaml  # experiment
```

|                         | Original (`sim-0453c91d4bfa`) | Equal asks (`sim-75fa0242c0d9`) |
|-------------------------|-------------------------------|---------------------------------|
| Round 1 seller          | seller-b                      | seller-a                        |
| Round 2 seller          | seller-b                      | seller-a                        |
| Agreed unit price       | 1795¢                         | 1800¢                           |
| Buyer's total spend     | 7180¢                         | 7200¢                           |
| Verdict                 | PASSED (8/8 stages)           | PASSED (8/8 stages)             |

The hypothesis was wrong: seller-a won 2–0, and the buyer paid 20¢ more
overall. Full output is in `run_output.txt`. In the event logs
(`nandatown replay <bundle>`), the runs diverge at `ev-17` (seller-a's quote)
and `ev-22` (which seller the buyer negotiates with).

## Investigation

Three things in `src/nandatown/sim/agents.py` explain the result:

1. **Ties are broken alphabetically.** The buyer picks
   `min(quotes, key=(price, name))`. With equal prices, `"seller-a"` sorts
   first.
2. **A 1–1 split was never possible with this buyer.** After a successful
   delivery the buyer stores `preferred_seller`, and in later rounds it only
   requests a quote from that seller. Whoever wins round 1 wins every round,
   so my hypothesis could not have come true with this buyer.
3. **Equal asks hid unequal floors.** A seller counters with
   `max(floor, (offer + ask) // 2)`. The buyer opened at 1596¢, so the
   midpoint was 1795¢. seller-b could go that low; seller-a's 1800¢ floor
   stopped it there. The buyer had no way to see this before committing.
   This floor effect is consistent with
   [#203](https://github.com/mitaistudio/nandatown/pull/203), which changed
   the same setting to a *lower* ask (1950¢) and found the same 1800¢ price.
   What an exact tie adds is points 1 and 2: with no price difference, the
   buyer's choice comes down to seller names, and memory then makes that
   choice permanent.

### Further check: does the name alone decide the tie?

To test point 1, I renamed seller-a to seller-z and changed nothing else
(`check/rename_seller_a.yaml`). If the tie-break is alphabetical, seller-b
should now win.

```bash
nandatown run experiments/equal-ask/check/rename_seller_a.yaml
```

Result (`sim-0e531024689d`, output in `check/run_output.txt`): seller-b won
both rounds at 1795¢ (`ev-22 negotiation_started {"seller": "seller-b"}`,
`ev-26 counter_made {"cents": 1795}`), and the run still PASSED. Same prices,
same floors, different name, different winner. The seller's name alone decided
who got all the business.

## What I learned

- **The preferred-seller designation is very strong.** Once set, it's absolute:
  the buyer never asks the other seller again, even though both started at the
  same price.
- **A tie isn't a toss-up.** With equal quotes, the seller whose name sorts
  first wins. Renaming seller-a to seller-z handed all the business to seller-b (see the
  further check above).
- **Memory cuts off price discovery.** One alphabetical tie-break in round 1
  locked in the more expensive seller for the rest of the run.
- **Meeting at the lower opening price still cost the buyer more.** I expected
  equal asks to help the buyer, but seller-a's hidden 1800¢ floor meant the
  deal settled 5¢ per widget higher than in the original (the same floor
  effect #203 reports).
- **"Passed" doesn't mean "good outcome."** Every stage passed even though the
  buyer got a worse deal. The evaluator checks that the system behaved
  correctly (money conserved, escrow used, duplicate caught, reputation
  updated), not that agents made good choices.
- **The scenario name is a setting too.** My first attempt renamed the
  scenario, and the run came back INCOMPLETE ("no validator registered").
  Checks are looked up by scenario name, so I kept the name `marketplace` to
  keep the comparison fair.

## Next experiment

This run showed the preferred-seller designation is absolute when the
preferred seller keeps delivering. Next I'd test it under pressure: keep the
equal asks and set seller-a's `stock` to 2, enough for round 1 but not round
2. Does the buyer fall back to seller-b when its preferred seller can't fill
the order, or does the lock-in hold even then? And what happens to the
buyer's money if the order is rejected after escrow is already held?

## Use of AI

I used Claude (Claude Code) to install NANDA Town, explain the marketplace
scenario, run both scenarios, diff the event logs and find the relevant buyer
and seller code. Claude also pointed out #203 when we checked existing PRs
before opening this one. Claude made the renaming mistake described above and then
fixed it. I chose the scenario, the setting and the hypothesis. Claude drafted
this README and I edited it.

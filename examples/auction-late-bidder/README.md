# Auction: what if the highest bidder is no longer late?

**Scenario:** built-in `auction` - **Commit:** `cd58d758b902d5091d131b85603f1787ad692a11` - **Seed:** 7 (both runs)

## Choice
One setting changed in the scenario YAML: `bidder-late.config.bid_delay` **6.0 -> 2.5**.
Held fixed: seed, close_after (3.0), all valuations, balances, layers, agents. Diff vs. built-in: one line (`auction_late_bidder.yaml`, line 16).

## Hypothesis (written before the changed run, see `PREDICTION.txt`)
The auction closes at t=3.5 (0.5 open + `close_after` 3.0). With a 2.5s delay the 950c bid arrives ~t=3.1, before close, so bidder-late (highest valuation) should win and pay 950c; the others pay nothing; the validator should still pass.

## Evidence
| | Baseline (`sim-d81262902363`) | Changed (`sim-4bb1f315e60c`) |
|---|---|---|
| bids placed / rejected | 2 / 1 (bidder-late rejected, "task closed", ev-52) | 3 / 0 |
| winner, price | bidder-y, 900c (ev-31) | **bidder-late, 950c** (ev-34) |
| payments settled | 1 | 1 (bidder-late -> auctioneer, 950c, ev-40) |
| ledger | 6000c conserved | 6000c conserved |
| verdict | PASSED | **FAILED** at `bidding` |

Excerpt (changed run, `events.jsonl`): `"kind":"task_awarded" ... "winner":"bidder-late","cents":950,"rule":"highest","bids":{"bidder-late":950,"bidder-x":700,"bidder-y":900}`.
Percentages: none used; counts above are event counts from `events.jsonl`.

## Investigation: the surprise
The market behaved as predicted, but the verdict was FAILED. Hypothesis: the `auction` validator hardcodes the baseline story instead of checking the declared `highest` rule. Check: `src/nandatown/sim/validators.py` line ~1075 requires `len(bids) == 2 and bool(rejected)`; event counts above match (3 bids, 0 rejections). Conclusion: the failure is a validator assumption, not a market failure. Award, settlement, delivery and ledger stages all passed.

Side finding: my first attempt renamed the scenario to `auction_late_bidder`, which gave INCOMPLETE ("no validator registered"), because validators are keyed by scenario name. That rename was a second change, so I reverted it.

**Limitation:** one seed, deterministic simulation, no faults or LLM agents; the result applies only to this config.

## Use of AI and other help
Claude (Anthropic) helped explore the repo, drafted the config diff, and ran commands. I chose the setting and prediction, and re-ran both scenarios myself on my machine. Docs used: the repo README and `CONTRIBUTING.md`.

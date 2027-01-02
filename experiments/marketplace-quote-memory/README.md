# When the Lowest Quote Costs More

*An experiment on supplier selection and memory in agent-driven procurement*

## 1. Research question

In e-commerce, the lowest advertised price does not always translate into the lowest purchase price. Having managed an e-commerce business, I wanted to understand how an autonomous purchasing agent would handle that distinction.

**Does selecting a seller based on the lowest initial quote minimize procurement costs?**

I chose NANDA Town’s `marketplace` because the buyer compares quotes, negotiates with one seller, and remembers that seller for subsequent purchases. The buyer cannot see the sellers’ price floors.

## 2. Experimental design and hypothesis

I changed one parameter so the seller with the lower initial quote had the higher minimum acceptable price.

| Parameter (cents) | Baseline | Experiment |
|---|---:|---:|
| **Seller A — `ask_cents`** | **2100** | **1990** |
| Seller A — `floor_cents` | 1800 | 1800 |
| Seller B — `ask_cents` | 1995 | 1995 |
| Seller B — `floor_cents` | 1700 | 1700 |

I held all other settings fixed, including the $19 unit price cap, two rounds of two units each, seed 42, and the duplicated first delivery message.

**Prediction before the changed run.** I expected the buyer to switch to A because its quote was $0.05 lower. A’s $18.00 floor exceeded B’s observed $17.95 negotiated price. I expected spending to rise and the buyer to remember A for the second order.

## 3. Results

**The buyer paid 0.28% more for the same four units. All eight technical checks passed in both runs.**

| Metric | Baseline | Experiment |
|---|---:|---:|
| Selected seller | B | A |
| Selected initial quote | $19.95 | $19.90 |
| Buyer’s first offer | $15.96 | $15.92 |
| Negotiated unit price | $17.95 | $18.00 |
| Second-round seller | B | A |
| Total units purchased | 4 | 4 |
| **Total procurement cost** | **$71.80** | **$72.00** |
| Technical checks passed | 8/8 | 8/8 |

The changed run’s `events.jsonl` records A’s $18.00 counteroffer at `ev-26` and two $36.00 payments at `ev-37` and `ev-61`. Baseline payments were $35.90 each. The $0.20 increase was 0.28% of baseline spending.

## 4. Further investigation

**Was a cheaper deal still available?** A lower floor alone does not guarantee a lower negotiated price. B still quoted $19.95 in the changed run (`ev-19`), but the buyer negotiated only with A (`ev-24`).

In a separate diagnostic, Codex passed each quote individually through the original buyer and seller functions using simulated messaging. Both offers led to accepted orders in isolation. Only A received payment in the changed run.

To check the calculation in [agents.py](../../src/nandatown/sim/agents.py), follow `Buyer.close_quotes` and `Seller.handle_nego_offer`. In cents, the buyer opens at 80% of the quote, capped at 1900. Both offers fall below the sellers’ floors, so each counteroffer is the greater of the floor and the midpoint rounded down.

| Seller | Opening offer | Counteroffer (cents) |
|---|---:|---:|
| A | 1592 | max(1800, 1791) = 1800 |
| B | 1596 | max(1700, 1795) = 1795 |

B’s counteroffer matched the baseline. The buyer screened out a cheaper option before negotiation.

## 5. Insights and limitations

**Technical checks.** The checks verified transaction execution without comparing the selected deal with alternatives.

**Memory.** The buyer contacted two sellers initially and only its remembered seller in round two (`ev-43`). With unchanged quotes, a fresh search under the same rule would also favor A. This experiment cannot isolate memory’s effect on spending.

**Negotiation costs.** An additional negotiation could save $0.10 per two-unit order. The experiment did not measure whether those savings justify the extra computation, communication, and delay.

## 6. Reproducing the experiment

NANDA Town 0.2.0 · Base commit `cd58d758b902d5091d131b85603f1787ad692a11` · Seed 42

After standard installation, run these commands from the repository root with this experiment present.

```sh
nandatown run marketplace --out runs/baseline
nandatown run experiments/marketplace-quote-memory/marketplace.yaml --out runs/changed
```

Inspect each run’s `events.jsonl` for transactions and `result.json` for validation outcomes.

## 7. AI usage and contributions

I selected the research direction, predicted the supplier switch and higher cost, and questioned whether testing another seller would change the decision rules. ChatGPT and Codex helped interpret the repository, suggested the exact price, prepared the configuration, ran both simulations and the isolated check, compared traces, and helped draft this report.

# Can a manufacturer lose money on an order that passes every check?

In NANDA Town's `supply_chain` scenario, the manufacturer buys an axle and a wheel, assembles a cart, and delivers it. I wanted to see what would happen if even the cheapest pair of parts cost more than the customer offered.

## One change and my prediction

I changed only the customer's `price_cents` in [the scenario](supply_chain_price_600.yaml), from 10000 to 600. The cheapest parts cost 750 cents. The manufacturer starts with 2000 cents, enough to buy both. This separates whether the manufacturer can afford the order from whether the order pays for itself.

Before the modified run, I expected the manufacturer to negotiate with suppliers and decline the order if it couldn't bring costs down. If it went ahead and lost money, I expected the evaluator to fail the run.

## What happened

Both predictions were wrong. The same suppliers won, the cart arrived, and all five tested stages passed in both runs. The privacy check was inactive.

| Evidence | Baseline | Modified |
| --- | ---: | ---: |
| Customer payment (`ev-67`) | $100.00 | $6.00 |
| Wheel and axle payments (`ev-56`, `ev-61`) | $7.50 | $7.50 |
| Manufacturer's net cash flow | +$92.50 | −$1.50 |
| Ending balance, calculated from a $20 start | $112.50 | $18.50 |

After normalizing the run IDs, all 20 manufacturer records in `intents.jsonl` matched. Only four of 71 events differed in `events.jsonl`. Each carried the customer amount (`ev-26`, `ev-27`, `ev-67`, `ev-68`).

## Why did it pass?

I first wanted to rule out double-counting. Each escrow release also generates a settlement record. Counting just the three `payment_settled` events gives `2000 - 300 - 450 + 600 = 1850` cents. The reconstructed balances matched the simulator's ledger for all six accounts.

The [manufacturer](../../src/nandatown/sim/agents.py#L459-L498) picks the lowest bid for each part and commits funds without comparing the combined cost with the customer's offer. The [evaluator](../../src/nandatown/sim/validators.py#L1290-L1336) checks procurement, escrow releases, assembly order, and settlement. The [ledger check](../../src/nandatown/sim/validators.py#L83-L160) allows one participant to lose money while the system's total stays at $140.

This was one order at two prices with scripted agents and one seed. A business might authorize a loss. I'd want the manufacturer to check the owner's loss limit before committing funds.

## Reproduce

From the repository root with the CLI installed, using base commit `cd58d758b902d5091d131b85603f1787ad692a11` and this experiment directory, run the following in Bash.

```bash
nandatown run supply_chain --seed 42 --out runs/baseline
nandatown run experiments/supply-chain-unprofitable-order/supply_chain_price_600.yaml --seed 42 --out runs/modified
for bundle in runs/{baseline,modified}/sim-*; do
  nandatown verify "$bundle"
done
```

## AI assistance

ChatGPT/Codex suggested several experiments, including the $6 order. I selected this one, made the predictions, and proposed an owner-defined loss limit. Claude Code ran the scenarios, checked the source and ledger, and drafted the report. Codex also reproduced both runs, checked the evidence, and revised the write-up.

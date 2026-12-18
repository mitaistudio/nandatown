# Can a maker with $7 fill a $100 order?

The customer puts $100 in escrow before the maker places either order.
I picked `supply_chain` to see whether the maker could use any of that money
to pay suppliers. With $7, the maker can afford either part on its own.
What happens when it needs both?

Only `maker.config.balance_cents` changes, from 2000 to 700. The cart price,
four bids, component order, delivery delay and seed (42) stay fixed. Before
the $7 run, the prediction was that the first supplier would get paid and
the second would be 50 cents out of reach. The cheapest axle and wheel cost
$4.50 and $3.00.

## Reproduce

Base revision: `mitaistudio/nandatown@cd58d758b902d5091d131b85603f1787ad692a11`.
From the repository root after installation, run these separately.

```sh
nandatown run supply_chain --out runs/base
nandatown run experiments/eaboufadel3/supply_chain.yaml --out runs/seven
```

At $20, the cart arrives (ev-66) and the customer pays once (ev-68).
At $7, the CLI exits with `PaymentError: maker lacks 300` before it writes
a report. To inspect that failure, run this Python snippet from the same directory.

```python
from nandatown.sim.runner import build_engine, resolve_spec
from nandatown.layers.payments import PaymentError

engine = build_engine(resolve_spec("experiments/eaboufadel3/supply_chain.yaml"))
try:
    engine.run()
except PaymentError as error:
    print(error)
    for event in engine.events[-5:]:
        print(event.event_id, event.kind, event.subject, event.detail)
    ledger = engine.layers["payments"]
    print(ledger.balances, ledger.escrow)
```

## Two awards, one order, no supplier payments

The maker reserved $4.50 for the axle (ev-44) and sent the order (ev-45).
It selected the wheel supplier (ev-46), then failed to reserve the $3
needed for the wheel (ev-47). The maker had 250 cents left. Both suppliers
still had zero. The customer's $100 remained in escrow.

The error prints the **requested amount** (`src/nandatown/layers/payments.py`,
lines 61–68). At 749 cents the maker was only a penny short and the error
still said 300. At 750 the cart arrived. These scripted agents have no way
to negotiate an advance.

Counting awards alone would have made both runs look identical. The maker
records an award before it reserves the money and sends the order
(`src/nandatown/sim/agents.py`, lines 472–480). I’d check that the maker
can fund both parts before letting it place either order.

## Help

I chose the $7 case after exploring options with ChatGPT. I used Codex
to record the prediction, edit the YAML, run and debug the experiment
with NANDA Town’s CLI and Python API, and draft the write-up. I checked
the axle payment in both outputs. In the baseline, ev-61 shows 450 cents
paid to `axle-2`. In the $7 replay, `axle-2` still had zero and the 450
cents were in escrow. No other people helped.

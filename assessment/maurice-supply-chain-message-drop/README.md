# Supply-chain coordination under 5% message loss

## Experiment design and pre-run hypothesis

I started with the built-in `supply_chain` scenario and changed exactly one
supported setting: `failures.message_drop` from `0.0` to `0.05`.

I chose this setting because a building depends on sequential handoffs among
designers, suppliers, builders and operators. I wanted to know whether a small
failure rate at the communication layer would produce a larger failure rate at
the completed-output layer.

The baseline produces 15 materials and requires four successful messages for
each material to return as a confirmed delivery. Before running the modified
scenario, my hypothesis was that the raw message delivery rate would remain
near 95%, while the completed-material rate would fall to approximately
`0.95^4 = 81.5%`, or roughly 12 of 15 materials. I also expected the pipeline
validator to pass for anything that was delivered, while the no-lost validator
would fail if any chain stopped before confirmation.

## Results

The baseline delivered all 15 materials. It recorded 60 sends, 60 receives
and no drops, and both supply-chain validators passed.

With `message_drop: 0.05`, only 10 of 15 materials returned as confirmed
deliveries. The trace recorded 52 sends, 47 receives and 5 drops, so the
observed message-loss rate in this small deterministic run was 9.6%, not 5%.
The successful-message delivery rate was therefore 90.4%, while the completed-
material rate fell to 66.7%.

The result was worse than my approximately 12-of-15 hypothesis. I first
checked each `dropped` event rather than treating the configured probability as
the observed rate. One material message, one product message and three shipment
messages were dropped, each for a different material. Each drop stopped that
material's chain because the scenario has no acknowledgement, retry or timeout.
Early failures also prevented eight downstream sends that appeared in the
baseline.

The `supply_chain_pipeline` validator still passed because each completed
delivery retained its prior hops. The `supply_chain_no_lost` validator failed
and reported five missing materials across rounds 1, 3, 4 and 5. A second run
with the same seed produced a byte-identical trace, confirming that these
specific results are reproducible.

## Reproduce

```bash
uv sync
uv run nest run scenarios/supply_chain.yaml -o /tmp/supply-chain-baseline.jsonl
uv run nest run assessment/maurice-supply-chain-message-drop/scenario.yaml \
  -o /tmp/supply-chain-experiment.jsonl
uv run nest inspect /tmp/supply-chain-baseline.jsonl
uv run nest inspect /tmp/supply-chain-experiment.jsonl
```

I used Codex to inspect the NANDA Town documentation and scenario code, record
the hypothesis before the modified run, execute the commands, count message
types in the JSONL traces and edit this README. I checked the raw dropped events
and validator output directly.

# Supply chain: byzantine_agents 0.0 -> 0.25, corruption invisible to send-only validators

**Scenario:** `supply_chain` · **Setting changed:** `failures.byzantine_agents`, `0.0 -> 0.25`

**Files:** `supply_chain_byzantine.yaml` (a one-setting diff from the built-in) · `baseline.jsonl` · `byzantine.jsonl` · `seed_sweep.py` · `seed_sweep_output.txt`

## The setting I changed, and why

I picked supply chain + byzantine_agents because of my last startup, Reforged Labs. Our customers made multimillion-dollar decisions every week based on the agents we built, and garbage in, garbage out - one bad output upstream and it was a very costly mistake. Supply chain is that risk at a micro scale: 4 agents passing 15 items down a line (supplier -> manufacturer -> distributor -> retailer), 128 log lines total - short enough to read the entire thing myself.

For the setting, I set `failures.byzantine_agents` to 0.25 so exactly 1 of the 4 agents starts garbling everything it sends: `max(1, int(4 * 0.25))` = 1.

The only other edit in the YAML is `output.trace`, moved out of the gitignored `traces/` folder so the evidence could actually be committed. That changes where the file lands but not what happens.

## My hypothesis, written before running

A chain has no backups - no retries, no second path. I thought corrupting one agent meant everything downstream of it should fail, so `supply_chain_no_lost` should report way fewer than 15/15 materials delivered.

I got it half right.

## What happened

|                          | baseline                          | byzantine_agents: 0.25            |
|--------------------------|-----------------------------------|-----------------------------------|
| events                   | 128                               | 128                               |
| sends / receives         | 60 / 60                           | 60 / 60                           |
| `supply_chain_pipeline`  | PASS, "all hops present"          | PASS, "all hops present"          |
| `supply_chain_no_lost`   | PASS, "15/15 materials delivered" | PASS, "15/15 materials delivered" |

Nothing moved: same event counts, same PASSes, same detail strings. The corrupted run basically looked like a healthy run.

Then I opened the trace. On seed 42, every message retailer-0 sends arrives as garbage. Same delivery confirmation (`corr-46`), before vs after:

```
clean  : 'delivered:1:good-manufacturer-0-1'
garbled: '���\x1a��o�P\x03�c�N\x08a\x14��l����d�3Xg���'
```

15 receive events look like that. The validators read this exact file and said 15/15 delivered.

## What surprised me, and how I dug in

The double PASS. I expected the run to fall apart - and it DID fall apart, the graders just didn't notice. In order:

1. `nest inspect`: event counts identical, so corruption garbles messages in flight instead of dropping them.
2. Grepped the simulator: corruption happens at delivery time - each payload byte gets XORed right before the receiver sees it (`simulator.py:385-388`). The sender's clean copy was already written to the trace before that. The garbage only exists in `receive` events.
3. Grepped the validators: both supply chain checks skip everything that isn't a `send` event (`validators.py:734` and `:783`). They rebuild the whole story from what senders claimed and never once read what receivers got.
4. Was seed 42 special? Kind of. I swept seeds 1-20 (`seed_sweep.py`): the corrupted agent is picked by a seeded shuffle (`simulator.py:254-255`), and the validators only stay silent when it lands on the retailer (4/20) - last hop, its only outbound messages are confirmations, and those get logged clean before the garbling. The other 16 seeds poison the chain upstream and `no_lost` fails loudly. Same fault, same rate - whether you catch it is a dice roll.

## What I take from this

The validators grade what agents claimed, not what actually happened. The repo's own README warns that a passing validator is "a regression signal, not a proof of protocol correctness" - this is that warning with receipts. The send log is an agent's claim about itself; the receive log is what its counterparty actually got. Any instrument that only reads claims will happily certify a system shipping garbage.

## Reproducing

From a clone of this repo (Python 3.12+):

```bash
uv sync --python 3.12
uv run nest run supply_chain -o examples/supply-chain-byzantine-send-vs-receive/baseline.jsonl
uv run nest run examples/supply-chain-byzantine-send-vs-receive/supply_chain_byzantine.yaml
uv run python -c "from pathlib import Path; from nest_core.validators import validate_trace; [print('PASS' if r.passed else 'FAIL', r.name, '-', r.detail) for r in validate_trace(Path('examples/supply-chain-byzantine-send-vs-receive/byzantine.jsonl'), 'supply_chain')]"
uv run python examples/supply-chain-byzantine-send-vs-receive/seed_sweep.py
```

Runs are seeded and deterministic - you should get byte-identical traces.

## Tools and help

Claude Code (Fable 5) for planning (scoping the assignment, rehearsal run, runbook) and execution (env setup, reading the simulator and validator source with me, drafting this README and `seed_sweep.py`).

# Consensus with a shorter round budget

## Choice and hypothesis

I chose the built-in `consensus` scenario and first ran its five-round
baseline. I then changed only the behavioral parameter `task.config.rounds`,
from `5` to `2`. The baseline needed three rounds to commit, so before the
experimental run I expected a two-round budget to reduce coordination traffic
but terminate without a committed value, despite perfect message delivery.

## Run

```bash
uv run nest run consensus -o traces/consensus_baseline.jsonl
uv run nest run examples/consensus-round-budget/consensus_round_budget_2.yaml
```

Validate both traces:

```bash
uv run python - <<'PY'
from pathlib import Path
from nest_core.metrics import compute_metrics
from nest_core.validators import validate_trace

for name in ("consensus_baseline", "consensus_round_budget_2"):
    path = Path(f"traces/{name}.jsonl")
    metrics = compute_metrics(path, ["delivery_rate", "message_count"])
    print(name, metrics)
    for result in validate_trace(path, "consensus"):
        status = "PASS" if result.passed else "FAIL"
        print(name, status, result.name, result.detail)
PY
```

## Evidence

The five-round baseline aborted rounds 1 and 2 with 12/19 and 11/19 accept
votes, then committed in round 3 with 13/19. It generated 342 message events.

With a two-round budget, the same first two tallies aborted and the simulation
ended without a committed value. Message events fell to 228, a 33.3% reduction.
Both traces had a delivery rate of `1.000`, so communication failure did not
cause the missing decision.

## Investigation

Each round sends 19 proposals, 19 votes, and 19 result messages. Reducing the
budget removed the third round that would have reached quorum. I checked the
trace by round and message type, then inspected the leader logic that starts a
new round only after an aborted result and only while the configured budget
remains.

All three built-in consensus validators still passed. Agreement and
non-conflict checked zero rounds, while validity checked zero committed values:
they protect agreement, validity, and per-round non-conflict, but do not require
liveness. I therefore treated the absence of a commit as evidence rather than
relying on a green validator summary. A repeated experimental run produced an
identical SHA-256 hash.

## Limitations

This is one deterministic run with seed 42, not a distribution across seeds.
The built-in scenario models a simplified leader-and-follower protocol, not a
full Byzantine fault-tolerant consensus system.

## AI and other help

I used OpenAI Codex, the official NANDA Town quickstart and scenario guide,
repository source, NEST CLI, validators, GitHub pull-request review, and small
Python scripts. My strategy was a one-variable experiment, baseline comparison,
per-round event counts, source inspection, duplicate checking, and a
deterministic rerun.

# Quorum threshold on `consensus`: a configured value the agreement validator does not read

Changes exactly one field in the built-in `consensus` scenario —
`task.config.quorum`, from `0.667` to `0.50` — and compares the two runs.

The finding is not evidence of a protocol failure. Execution honors the configured
quorum, while `validate_consensus_agreement` enforces a fixed `2/3`. Set a quorum
below `2/3` and a configuration-compliant commit can be reported as a violation.

## What was run

Every scenario in `scenarios/` was first run once at its shipped defaults to
record baselines and to see which settings actually have a consumer in code.
That survey is what identified `consensus`/`quorum` as one of the few genuine
*decision* parameters rather than a volume dial, and pointed at it as a target.

- **Baseline**: built-in `consensus`, unmodified — `rounds: 5`, `quorum: 0.667`,
  1 leader + 19 followers, `seed: 42`.
- **Modified**: [`scenario.yaml`](./scenario.yaml) — a copy with only
  `task.config.quorum` changed, `0.667 -> 0.50`. Verified as a one-line diff.
  Agent counts, roles, layers, `rounds`, `failures`, `duration` and `seed` are
  untouched.

Reading `consensus.py` first established two things. `rounds: 5` is a **retry
budget**, not a fixed count: `if self._round <= self._rounds and not reached`
means the run ends on the first *success*. And `quorum` never touches
`ctx.rng` — followers vote with `ctx.rng.random() > 0.3`, and the quorum appears
only in `accepts / total >= self._quorum`. So changing it cannot shift any
agent's random draws.

Holding the seed fixed makes this a controlled paired comparison. It does not
estimate how often the effect occurs across seeds; other seeds produce different
tallies.

## Hypothesis before the modified run

The baseline had already been run and analysed, giving its per-round tallies:

| round | accepts | ratio | clears 0.667? | clears 0.50? |
|---|---|---|---|---|
| 1 | 12/19 | 0.6316 | no — aborted | **yes** |
| 2 | 11/19 | 0.5789 | no — aborted | yes |
| 3 | 13/19 | 0.6842 | yes — committed | yes |

Because `quorum` draws no randomness, those tallies are fixed and the prediction
is arithmetic:

> At `quorum: 0.50`, round 1's 63.2% already clears the bar, so the leader
> commits on its first attempt instead of its third. Rounds 2 and 3 never
> happen, sends fall from 171 to 57, and the committed tally reads `12/19`.

And from reading the validator rather than the scenario:

> `validate_consensus_agreement` compares against a hardcoded `2/3`. Since
> `12/19 = 0.6316 < 0.6667`, it should fail the modified run even though
> committing was correct under the configured quorum.

## Evidence

Both predictions held.

| | baseline | modified (`quorum=0.50`) |
|---|---:|---:|
| sends | 171 | **57** (exactly one third) |
| `message_count` | 342 | **114** (exactly one third) |
| total events | 382 | 154 (−59.7%) |
| rounds attempted | 3 | **1** |

Total events fall by less than the sends do, because 40 of them are the fixed
`start`/`stop` records for 20 agents.

None of the success or delivery metrics exposes the mismatch. `success_rate`,
`delivery_rate`, `mean_latency` and `agent_count` are identical across both
runs. `message_count` only reveals that the modified run terminated earlier.

The leader's own announcements carry the whole result:

| run | announcements |
|---|---|
| baseline | `result:1:aborted:12/19`, `result:2:aborted:11/19`, `result:3:committed:13/19` |
| modified | `result:1:committed:12/19` |

Validators (`validate_trace(..., "consensus")`):

| validator | baseline | modified |
|---|:--:|:--:|
| `consensus_agreement` | PASS | **FAIL — round 1: committed with only 12/19 accepts** |
| `consensus_validity` | PASS | PASS |
| `consensus_no_conflict` | PASS | PASS |

Round 1's tally is identical in both runs — `12 accept / 7 reject` — confirming
the change moved the decision, not the votes.

## The mismatch

The modified run committed round 1 on `12/19 = 63.2%` against a configured
quorum of `0.50`. That is correct. The validator still flags it.

```python
# scenarios_builtin/consensus.py
quorum = task_config.get("quorum", 2 / 3)      # :107  reads the configured value
reached = accepts / total >= self._quorum       # :63   and uses it
```

```python
# validators.py
"""If the leader announces committed, >= 2/3 of followers voted accept."""
if actual_accepts / actual_total < 2 / 3:       # :608  a fixed constant
```

Execution is parameterized; the invariant is not. A quorum below `2/3` does not
*guarantee* disagreement — it makes disagreement **possible**, whenever an
observed ratio lands between the configured threshold and `2/3`. At seed 42
round 1 lands in exactly that band, so the two disagree.

I read this as a **contract mismatch rather than conclusively a validator bug.**
The validator states `>= 2/3` as the definition of agreement, in its docstring
and in the repository documentation, so the constant may well be deliberate. The
fixed check was introduced after configurable quorum already existed and was
retained when the validator was later strengthened. I could not determine
whether that contract was intentional.

Worth noting the direction of the failure. A dead config key fails silently —
nothing moves and you record a variable as tested that never varied. This fails
loudly and misleadingly: it names a round and blames the protocol for obeying
its own configuration.


## What I would do next

Two fixes are plausible and they imply different intents:

1. **Make validation config-aware** — have `validate_consensus_agreement` read
   the configured quorum. This needs the quorum to be recoverable from the
   trace, since validators receive only events.
2. **Treat `2/3` as a real invariant** — reject quorums below `2/3`, or
   explicitly document that such configurations are expected to fail agreement
   validation.

Deciding between them requires knowing whether the fixed threshold is intended,
which I could not establish.

## Reproduce

```bash
# From a clone of NANDA Town:
cd examples/consensus-quorum-mismatch

uv run nest run consensus -o traces/baseline.jsonl
uv run nest run scenario.yaml -o traces/modified.jsonl

uv run nest inspect traces/baseline.jsonl
uv run nest inspect traces/modified.jsonl

for f in baseline modified; do
  echo "-- $f"
  grep '"kind":"send"' traces/$f.jsonl |
    grep -Eo 'vote:[0-9]+:(accept|reject)' |
    sort | uniq -c
  grep -Eo 'result:[0-9]+:[a-z]+:[0-9]+/[0-9]+' traces/$f.jsonl |
    sort -u
done

uv run python3 -c "
from pathlib import Path
from nest_core.validators import validate_trace

for label, path in [
    ('baseline', 'traces/baseline.jsonl'),
    ('modified', 'traces/modified.jsonl'),
]:
    print(f'=== {label} ===')
    for result in validate_trace(Path(path), 'consensus'):
        status = 'PASS' if result.passed else 'FAIL'
        print(status, result.name, '-', result.detail)
"
```

## Use of AI and other help

At my direction, Claude Code performed the broad survey across all scenario files
and the source analysis of `consensus.py` and `validators.py`, and helped identify
the retry semantics and the determinism argument.

I independently reran the two relevant conditions and verified every number
reported here. Repository documentation read directly: `README.md`,
`CONTRIBUTING.md`, `docs/writing-a-scenario.md`. Last, Codex separately reviewed
the factual consistency and reproduction steps before submission.

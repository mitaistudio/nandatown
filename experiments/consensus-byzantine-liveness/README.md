# Consensus under Byzantine agents: a liveness cliff at one agent

A single-parameter experiment on the bundled `consensus` scenario, varying
`failures.byzantine_agents` from 0.33 down to 0.00 across five seeds each.

## What I changed and why

The setting that I changed was `failures.byzantine_agents` in the consensus
scenario. I chose this parameter because I was interested in how different
numbers of misbehaving agents would affect overall output. As agentic harnesses
are built on top of frontier models that are becoming more advanced every day,
the idea that misbehaving agentic behavior should also decrease was an
interesting experiment route. My initial hypothesis was that fewer misbehaving
agents would raise the commit rate, and that the system would degrade gradually,
since a 2/3 quorum should tolerate fewer than 1/3 misbehaving agents.

## What happened before and after

Before the change, with `byzantine_agents` set to 0.00, all five of my seeds
reached consensus. In seed 42 the leader ran three rounds, aborting at 12/19 and
11/19 before committing at 13/19, and that run produced 171 messages. Across all
five baseline seeds the mean was 114 messages and 2.0 rounds to commit. After I
introduced misbehaving agents at 0.05, which is one agent out of twenty, none of
the five seeds committed. Each run stopped at 38 messages, where the leader sent
out 19 proposals and received 19 votes back and then went silent, never emitting
a result. Looking at the trace, follower-9's vote arrived at the leader
corrupted and failed signature verification, so it was never counted, and the
leader kept waiting for a nineteenth vote that never came. Raising the fraction
to 0.10, 0.20 and 0.33 changed nothing, and the validators still reported 3/3
passing because they had zero committed rounds to check.

| `byzantine_agents` | committed | mean rounds-to-commit | mean messages | validators |
|---|---|---|---|---|
| 0.00 | 5/5 | 2.00 | 114.0 | 3/3 PASS |
| 0.05 | 0/5 | — | 38.0 | 3/3 PASS |
| 0.10 | 0/5 | — | 38.0 | 3/3 PASS |
| 0.20 | 0/5 | — | 38.0 | 3/3 PASS |
| 0.33 | 0/5 | — | 38.0 | 3/3 PASS |

## What surprised me and how I investigated it

What surprised me most was that there was no gradual decline. I initially
expected the commit rate to fall off as I incrementally increased the
`byzantine_agents` parameter, but every run from 0.05 through 0.33 produced
exactly 38 messages with zero commits. I also didn't expect the validators to
keep reporting 3/3 passing on runs where nothing happened. To investigate, I
scanned the traces for messages that no longer parsed as propose, vote or
result, and found a single corrupted vote from follower 9 in the leader's inbox.
I then saw that the leader waits for all 19 votes before tallying, so one
discarded vote stalls the result permanently and the 2/3 quorum is never
evaluated. Finally, I also took notice that the leader itself was never
corrupted, so I ran extra seeds until it was, and those runs died even earlier
at 19 messages.

The relevant gate is in `packages/nest-core/nest_core/scenarios_builtin/consensus.py`:

```python
self._votes.setdefault(rnd, []).append(vote)
if len(self._votes[rnd]) < self._num_followers:
    return
```

A corrupted vote fails verification and is never appended, so the count sticks
one short of `_num_followers` and the tally on the following lines — including
the `quorum` comparison — is never reached.

## Why the validators miss it

All three consensus validators are safety properties, and on a deadlocked run
they pass vacuously:

```
PASS consensus_agreement   - checked 0 committed rounds
PASS consensus_validity    - all 0 committed values were proposed
PASS consensus_no_conflict - checked 0 rounds
```

There is no liveness check, so a protocol that commits nothing is
indistinguishable from a healthy one on validator output alone.

## Reproduce

Set up a virtual environment and install the CLI:

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install "nest-core[plugins]"
nest doctor                        # expect: 7/7 checks passed
```

Run the treatment and the baseline:

```bash
# treatment: one Byzantine agent out of twenty
nest run experiments/consensus-byzantine-liveness/consensus_byzantine.yaml

# baseline: the bundled scenario, byzantine_agents defaults to 0.00
nest run consensus
```

Check the validators on either trace:

```bash
python -c "
from pathlib import Path
from nest_core.validators import validate_trace
for r in validate_trace(Path('traces/consensus_byzantine.jsonl'), 'consensus'):
    print(('PASS' if r.passed else 'FAIL'), r.name, '-', r.detail)
"
```

For the full sweep, vary `failures.byzantine_agents` over
`0.00 / 0.05 / 0.10 / 0.20 / 0.33` and `seed` over `42-46`.

Run with: Python 3.14.6, `nest-core` 0.1.4, `nest-plugins-reference` 0.1.1.

### Evidence files

Two representative traces are included under `evidence/`:

| file | events | sends | rounds resolved |
|---|---|---|---|
| `baseline_byz000_seed42.jsonl` | 382 | 171 | 3 (commits at round 3, 13/19) |
| `byzantine_byz005_seed42.jsonl` | 116 | 38 | 0 (no `result:` ever emitted) |

**Counting note.** Message counts in this README are outbound `send` events.
`nest inspect` reports sends and receives together, so it shows 342 and 76 for
these two files respectively.

## What I would build next

A service or agent that I would build for Nanda Town would be a semantically
misbehaving agent. After reviewing the codebase, I understood that the
`byzantine_agents` parameter scrambles the bytes of a message, so it is always
caught by signature verification and never reaches the agent's decision logic. I
would introduce an agent that sends well-formed, correctly signed messages that
carry wrong decisions instead, such as voting against a value it should accept.
This would test whether the protocol can handle agents that look legitimate but
behave incorrectly, which is closer to how LLM agents actually fail.

## Tools and help

I primarily used Claude Code (Opus 5) to get a better understanding of the
simulation. Whenever there were gaps in my understanding, I would prompt Claude
to explain them, going back and forth in the chat until I had a strong grasp of
what was going on. I also used a parallel approach where I asked the agent to
run a simulation, then ran it manually in the terminal, to confirm my
understanding matched Claude's. Beyond that I used the Nanda Town quickstart and
scenario documentation, the nest-core library, and Python scripts for trace
analysis.

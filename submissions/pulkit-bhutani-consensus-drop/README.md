# Consensus under message loss: one dropped message freezes the protocol

**Author:** Pulkit Bhutani · MIT AI Studio Fall 2026, Step 2 NANDA Town assessment

## TL;DR

I ran the built-in `consensus` scenario and changed **one** setting:
`failures.message_drop` from `0.0` to `0.3`. I expected slower, messier
agreement. Instead the protocol never decided anything: zero rounds
committed, zero rounds aborted. And all three consensus validators still
reported **PASS**, because they only check rounds that committed, and
there were none. A follow-up sweep showed that even a **1 % drop rate,
a single lost message** is enough to freeze it.

## Files

| File | What it is |
|---|---|
| `consensus_drop30.yaml` | The built-in `consensus` scenario with the one change (commented inline). |
| `summarize.py` | Small script: round-by-round breakdown of a consensus trace + validator output. |
| `results.txt` | Saved output of `summarize.py` for baseline and experiment. |

## How to reproduce

```bash
uv sync
uv run nest run consensus                                                     # baseline
uv run nest run submissions/pulkit-bhutani-consensus-drop/consensus_drop30.yaml   # experiment
uv run python submissions/pulkit-bhutani-consensus-drop/summarize.py traces/consensus.jsonl
uv run python submissions/pulkit-bhutani-consensus-drop/summarize.py traces/consensus_drop30.jsonl
```

Seed is 42 in both, so the numbers below should match exactly.

## Part A: baseline

`nest run consensus`: 1 leader, 19 followers, up to 5 rounds, quorum 0.667.

| Round | Accept / Reject | Share | Outcome |
|---|---|---|---|
| 1 | 12 / 7 | 63 % | aborted |
| 2 | 11 / 8 | 58 % | aborted |
| 3 | 13 / 6 | 68 % | **committed** |

382 events, 171 sends, 171 receives, 0 dropped. The leader stops
proposing after a commit, so rounds 4 and 5 never run. Validators:
`consensus_agreement`, `consensus_validity`, `consensus_no_conflict`
all PASS.

## Part B: the experiment

### Choice and hypothesis (written before running)

**Setting:** `failures.message_drop: 0.0 → 0.3`.

**Why:** a consensus protocol exists to reach agreement on an unreliable
network. The quorum is only 2/3, so on paper the leader can afford to
lose up to a third of the votes and still commit.

**Hypothesis:** more rounds will abort and it may take all 5 tries, but
at least one round should still commit. Validators stay PASS.

### What actually happened

| | Baseline | drop = 0.3 |
|---|---|---|
| Events | 382 | 94 |
| Sends | 171 | 27 |
| Dropped | 0 | 14 |
| Rounds proposed | 3 | 1 |
| Rounds committed | 1 | **0** |
| Rounds aborted | 2 | **0** |
| `result:` messages from leader | 57 | **0** |
| Validators | 3/3 PASS | 3/3 PASS (vacuous) |

Round 1 in the experiment: the leader sent 19 proposals, **11 were
dropped**, so only 8 followers ever saw it. Those 8 voted (5 accept,
3 reject); 3 of the votes were dropped. The leader received 5 votes and
then nothing else happened for the rest of the run.

### What surprised me and how I investigated

Two things.

**1. Zero rounds decided, not "fewer".** I expected aborts, not silence.
I checked the trace with `summarize.py` and saw no `result:` messages at
all. Then I read `packages/nest-core/nest_core/scenarios_builtin/consensus.py`.
The leader's `on_message` does this:

```python
if len(self._votes[rnd]) < self._num_followers:
    return
```

It waits for **all 19** votes before tallying, even though quorum is
only 2/3. There is no timeout. So the protocol's *liveness* depends on
100 % delivery, while its *safety* threshold is 66 %. Any single lost
proposal or vote means the leader waits forever and never moves to
round 2.

To confirm that it's "any single message" and not something specific to
30 %, I swept the drop rate:

| `message_drop` | Dropped messages | Rounds decided |
|---|---|---|
| 0.01 | 1 | 0 |
| 0.05 | 3 | 0 |
| 0.10 | 6 | 0 |
| 0.30 | 14 | 0 |

One dropped message out of 38 (1 %) is enough to freeze it.

**2. Validators say PASS on a run that did nothing.** Looking at
`validators.py`, `consensus_agreement` checks "if committed, then ≥ 2/3
accepted", `consensus_validity` checks "committed values were proposed",
and `consensus_no_conflict` checks "≤ 1 value per round". All are
conditional on a commit existing. With zero commits they pass trivially
(the detail string even says "checked 0 committed rounds"). They are
*safety* checks; nothing in the suite checks *liveness* ("at least one
round terminates"). A green validator run is therefore not evidence
that consensus worked.

### What I learned

- Read the mechanism, not just the metric. The stall was invisible in
  `nest inspect` (it just shows fewer messages) and invisible in the
  validators. It only became obvious by counting `result:` messages per
  round and then reading 10 lines of agent code.
- Quorum thresholds are about *safety*; progress under loss needs a
  separate mechanism (timeouts, retransmission, or "decide once quorum
  is reached" instead of "decide once everyone answered").
- Validators that pass vacuously should say so loudly. A cheap fix
  would be a `consensus_liveness` validator that fails when no round
  produces a `result:` message.

## Part C: tools and help used

- **Claude (Anthropic), via the Claude desktop app** as a coding agent:
  it read the form and repo docs, ran the baseline and candidate
  experiments in a sandbox, wrote `summarize.py` and this README, and
  explained the results to me step by step. I reproduced the baseline
  and experiment runs on my own machine and verified the numbers match.
- NANDA Town docs: `docs/quickstart.md`, `docs/writing-a-scenario.md`,
  and the source of `scenarios_builtin/consensus.py` and `validators.py`.
- No other people helped.

## What I'd build next

A `consensus_liveness` validator plus a leader variant that decides as
soon as quorum is reached (with a per-round timeout), then re-run the
same drop-rate sweep to show the protocol degrading gracefully instead
of freezing.

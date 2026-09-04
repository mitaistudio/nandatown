# Voting: the validators cannot fail

**Setting changed:** `failures.message_drop`, `0.0` → `0.05`. One line, on the
built-in `voting` scenario. Everything else is stock.

**Headline finding:** a 5% drop rate deadlocks the election before round 1
completes — and all three `voting` validators still report PASS. Following
that up, I could not construct *any* configuration of this scenario in which a
validator fails. Across 170 runs varying seed, `message_drop`,
`byzantine_agents`, `threshold` and `network_partition`, there were **zero
validator failures**, including **110 runs that completed zero rounds**.

This is specific to `voting`. It is not a general claim about Nanda Town — see
[Scope](#scope-this-is-a-voting-problem-not-a-framework-problem).

---

## Hypothesis, stated before running

I chose `message_drop` because the other supported knobs only rescale or
re-decide the vote: `rounds` repeats the same process, and `threshold` changes
the verdict without perturbing the run. `message_drop` is the only setting that
breaks the scenario's baked-in assumption of a perfect agent network.

I predicted `voting_tally_correct` or `voting_all_counted` would **fail**: the
validators count `vote:` *send* events, while the coordinator can only tally
what it *receives*, so a vote lost in transit should produce a mismatch.

That prediction was wrong, and the reason it was wrong is the finding.

## What happened

| | Before (`0.0`) | After (`0.05`) |
|---|---|---|
| Total events | 410 | 108 |
| `send` / `receive` | 185 / 185 | 34 / 32 |
| `dropped` | 0 | **2** |
| `propose:` / `vote:` / `result:` | 90 / 90 / 5 | 18 / 16 / **0** |
| Rounds completed | **5/5** | **0/5** |
| `success_rate` | 1.0000 | 0.9412 |
| `delivery_rate` | 1.0000 | 0.9412 |

Both dropped messages were proposals, not votes:

```
{"agent":"voter-13","from":"proposer-0","kind":"dropped","msg":"propose:1:increase-budget"}
{"agent":"voter-17","from":"proposer-0","kind":"dropped","msg":"propose:1:increase-budget"}
```

voter-13 and voter-17 never learned a vote was happening. Their entire
lifetime in the trace is `start → dropped → stop`; they never speak.

### Only two messages were lost; 149 were never created

The 151 missing sends decompose exactly:

| | |
|---|---|
| Votes never cast (the two silenced voters) | 2 |
| Round-1 result never announced | 1 |
| **Rounds 2–5 never happened** (4 × 37) | **148** |
| **Total** | **151** |

A 5% loss rate did not delete 82% of the traffic. It deleted *two* messages,
and those two stopped the system generating any further work. The two dropped
messages appear instead in the `send`(34) − `receive`(32) gap: they were sent,
they just never arrived.

## Root cause

The coordinator announces a result only after **every** voter has replied
([`voting.py:99`][v99]):

```python
all_voted = len(self._votes[round_num]) >= self._num_voters   # needs all 18
```

and the proposer starts the next round only on receiving that result
([`voting.py:39`][v39]). There is no timeout, no retry, no quorum-based
progress. Any single loss anywhere in a round is therefore fatal.

The irony: `threshold: 0.5` means **10 votes suffice to decide**. The
coordinator was holding 16 — six more than it needed — and still refused to
call it. The threshold governs *what* is decided, never *when there is enough
to decide*.

## Why the validators cannot fail

All three validators read only `send` events, and all three can only fire if a
`result:` message exists. That leaves exactly two states:

| Votes the coordinator holds | What it does | Validator outcome |
|---|---|---|
| Fewer than 18 | says nothing | nothing to inspect → **passes vacuously** |
| Exactly 18 | announces `…/18` | nothing was lost, so 18 sent = 18 counted → **agrees** |

There is no third case. `voting_tally_correct` on the deadlocked run reports
`checked 0 rounds` — a pass with nothing behind it.

### The validators themselves are fine

To separate "the checks are weak" from "the condition is unreachable", I
hand-built a trace containing the violation my hypothesis described — one
event of 410 edited, `result:1:passed:12/18` → `result:1:passed:11/17`:

```
FAIL voting_tally_correct - round 1: reported 11/17 but actual 12/18
FAIL voting_all_counted   - round 1: 18 voted but tally says 17
```

They catch it immediately. The checks work correctly. The coordinator simply
can never emit the message that would trigger them.

## How fragile is it?

Sweeping the drop rate, 20 seeds each. Observed "≥1 result" tracks the
theoretical per-round survival probability (1−p)³⁶ almost exactly:

| `message_drop` | ≥1 result | all 5 rounds | avg rounds | theory (1−p)³⁶ |
|---|---|---|---|---|
| 0.0 | 20/20 | 20/20 | 5.00 | 1.000 |
| 0.001 | 20/20 | 17/20 | 4.50 | 0.965 |
| 0.005 | 16/20 | 8/20 | 2.65 | 0.835 |
| 0.01 | 13/20 | 4/20 | 1.80 | 0.696 |
| 0.02 | 9/20 | 0/20 | 0.50 | 0.483 |
| 0.05 | 3/20 | 0/20 | 0.15 | 0.158 |

The protocol needs ~0.1% loss to be reliable. A healthy real network runs
around 0.1% and a congested one 1–2%, so this survives only on a good network.
Every one of these runs passed 3/3 validators.

## Scope: this is a `voting` problem, not a framework problem

I swept all six scenarios that have validators (20 runs each, varying seed and
drop rate) to check whether this generalises. **It does not:**

| Scenario | Validator failures | Degraded runs | …that still passed |
|---|---|---|---|
| marketplace | 15 | 5 | **0** |
| auction | 14 | 12 | **0** |
| supply_chain | 10 | 0 | 0 |
| reputation | 9 | 5 | 1 |
| consensus | 0 | 0 | 0 |
| **voting** | **0** | **12** | **12** |

120 runs, 48 validator failures, with useful diagnostics
(`17 unanswered buy requests`, `1 of 15 materials not delivered (round 4)`).
Marketplace and auction caught *every* degraded run. Voting is the only
scenario where every degraded run passed.

This is consistent with the README's own caution that validators are
"a regression signal, not a proof of protocol correctness". The one thing it
does not cover: on `voting`, a pass is not even a regression signal, because a
check that cannot fail cannot detect a regression either.

## Suggested next step: a completion auditor

Marketplace and auction already ship completion checks (`all_responded`,
`all_notified`); `voting` has no equivalent. Rather than patch one scenario, the
better fix is an auditor that checks a single scenario-agnostic property across
all seven: **did the run actually do the configured work, and did each validator
examine anything?** A validator reporting `checked 0 rounds` should not count as
a pass. That one rule would have caught all 110 dead runs above, and follows a
pattern the project already uses.

## Reproducing

```bash
pip install "nest-core[plugins]"
nest run ./voting_message_drop.yaml
nest inspect ./voting_drop05.jsonl
python -c "
from pathlib import Path
from nest_core.validators import validate_trace
for r in validate_trace(Path('voting_drop05.jsonl'), 'voting'):
    print(('PASS' if r.passed else 'FAIL'), r.name, '-', r.detail)
"
```

Deterministic: same seed → byte-identical trace, verified across repeat runs
(`md5 df22ac6a…` baseline, unchanged on rerun).

## AI and tool use

I used Claude Code (Opus 5) to run the before and after scenarios for the
setting adjustment, and to test the cases where the validators could fail. I
chose the setting and the hypothesis, and directed the follow-up questions that
produced the 170-run sweep and the cross-scenario comparison. All numbers here
come from runs on my machine against `nest-core` 0.1.4 /
`nest-plugins-reference` 0.1.1, Python 3.12.

[v99]: ../../packages/nest-core/nest_core/scenarios_builtin/voting.py#L99
[v39]: ../../packages/nest-core/nest_core/scenarios_builtin/voting.py#L39

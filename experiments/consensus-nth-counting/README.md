# Consensus: `nth` counts per rule, and a healthier run fails `fault_recovered`

**One change:** in the built-in `consensus` scenario, the second fault's `nth` goes from `2` to `3`.
**Result:** consensus is reached faster and with fewer messages, but the verdict flips from PASSED to **FAILED**.

## Why I chose this setting

While exploring the baseline (Part A), I read its event log to see which acknowledgements were dropped.
The YAML says "drop the 1st and the 2nd `prepare_ack`", but the dropped acks were from **acceptor-1 and acceptor-3**:
the 1st and the **3rd** acks sent.

`MemoryTransport._match` in `src/nandatown/layers/transport.py` explains this. Each fault rule has
its own counter, and the loop returns at the first rule that matches. Rule 1 consumes ack #1, so
rule 2 never counts it, and rule 2's "2nd" is the 3rd ack overall. Changing that one number is a
cheap way to test whether I understand what a scenario setting means. I checked the open PRs first:
"drop a commit" (#202) and the retry interval (#195, #204) were already taken, and nobody had looked at `nth`.

## Hypothesis (committed before running; see `PREDICTION.md` and the commit history)

- If `nth` were a global count, `nth: 3` would drop acks #1 and #3, the same as the baseline actually does. The result would be an identical PASS.
- If `nth` is a per-rule count (my reading of the code), rule 2 waits for ack #4. Round 1 then delivers acks #2 and #3, a quorum of 2,
  so the proposer commits without retrying, ack #4 is never sent, and the fault never fires.
  I predicted `quorum_commit` and `agreement` pass, `fault_recovered` **fails**, and the verdict is FAILED.

## Evidence

Same seed (42), same agents, same evaluator (`lab-0.2.6`). Raw reports and event logs are in `evidence/`.

| | Baseline (`nth: 2`) | Changed (`nth: 3`) |
|---|---|---|
| Acks dropped | 2 (acceptor-1, acceptor-3) | 1 (acceptor-1) |
| Retry rounds | 1 (`proposal_retry` at t=2.0) | 0 |
| Commit time | t=2.2 | **t=0.7** |
| Messages sent | 13 | **9** |
| All 3 acceptors commit v42 | yes | yes |
| `quorum_commit` / `agreement` | Passed / Passed | Passed / Passed |
| `fault_recovered` | Passed | **Failed** (only evidence: the one drop, `ev-23`) |
| Reported "Duration" | 3.5 | 2.0 |
| **Verdict** | **PASSED** | **FAILED** |

The prediction held on every point, including the details: exactly one `message_dropped`, and
`consensus_committed` (`ev-30`) lists acks from acceptor-2 and acceptor-3.

## Investigating what surprised me

**1. "Duration" is not time to agreement.** The changed run reports 2.0 logical seconds, but the last
real activity is at t=0.8. In `sim/engine.py`, `run()` ends when the event queue is empty. The proposer
always schedules a `check()` timer at 0.5 + `retry_after` (1.5) = 2.0. After the commit that timer
does nothing, but it still sets the end time. The baseline is similar: it committed at 2.2 and
"ends" at 3.5 because of the next leftover timer. So reported Duration measures leftover timers, and
time-to-commit is the honest latency metric. The real speedup is 2.2 to 0.7, not 3.5 to 2.0.

**2. FAILED here describes the script, not the system.** `fault_recovered` (`sim/validators.py`) passes only if
a drop happened **and** a retry happened **and** more `prepare`s were sent than there are acceptors.
It checks that the *planned* recovery path ran, not that the system tolerated the faults it actually got.
When a fault turns out to be harmless, a better outcome counts as a failure. This is a useful
reminder: a verdict depends on the questions the validator asks, and I can't read it as a quality score.

## What I learned / takeaways

- A fault spec's meaning lives in the transport code, not in the YAML. `nth` means "the nth message
  of this kind *that no earlier rule already claimed*". Authors stacking two rules on the same
  `kind` probably expect a global count. A one-line doc note, or a separate counter per rule that
  advances even when an earlier rule matches, would remove the ambiguity. I haven't changed any code here.
- Read the event log, not just the verdict. The verdict alone (PASSED to FAILED) suggests a regression,
  while the events show a faster, cheaper, fully agreeing run.

## Limitations

One deterministic seed and one scenario. I didn't test whether other scenarios stack rules on the same `kind`.
I ran this on Python 3.14.6 (CI uses 3.11 and 3.12). Both runs were Lab-only, with no model calls.

## Reproduce

```
nandatown run consensus --seed 42
nandatown run experiments/consensus-nth-counting/scenario.yaml --seed 42
```

## Use of AI

I used Claude Code (Anthropic) as a pair and tutor. It helped install the tool (working around
Windows path-length errors), read the transport, engine and validator code, search existing course
PRs for overlap, print event timelines, and draft this README. When I found my first idea
(drop a commit) was already PR #202, I chose to switch to this experiment. I reviewed the
prediction before running and checked each claim here against the event logs in `evidence/`.

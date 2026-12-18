# consensus: retry faster than one round trip

**Scenario:** built-in `consensus` (seed 42), NANDA Town commit `cd58d758b902d5091d131b85603f1787ad692a11`.

**One change:** proposer `retry_after` **1.5 → 0.15**. Held fixed: seed, agents, both
`drop prepare_ack` faults, `max_time`, every layer, and the evaluator. The file also has a new
`name`, plus `validator: consensus` so that the built-in checks still run (see "Surprises").

```
nandatown run consensus                                           # baseline
nandatown run experiments/consensus-fast-retry/scenario.yaml      # changed
```

## Why this setting

In `memory.v1`, latency is 0.1 s each way, so a prepare→ack round trip takes 0.2 s
(`src/nandatown/layers/transport.py:14`). I wanted to see what a retry timer *shorter than one round trip*
does. Does it break quorum, or does it only waste messages?

## Hypothesis (written before running the change, see `HYPOTHESIS.md`)

Still PASSED, because the proposer keeps acks in a set of senders (`src/nandatown/sim/agents.py:383`).
Commit moves from t=2.2 to about t=0.85. Prepares go from 5 to about 8: one retry to all 3 acceptors
at 0.65 (no ack can have arrived yet), then one to the 2 still missing at 0.80.

## Result

| | baseline `sim-d9bfbe6868c2` | changed `sim-b822c6bc2a9b` |
|---|---|---|
| Verdict | PASSED | PASSED |
| Commit time (logical s) | 2.2 (`ev-38`) | **0.85** (`ev-44`) |
| Retries | 1, at 2.0 | 2, at 0.65 and 0.80 |
| prepare / prepare_ack sent | 5 / 5 | **8 / 8** |
| All messages sent | 13 | 19 (+46%) |
| Dropped | m-4, m-6 | m-4, m-6 |

Every prediction held. Commit came 2.6× sooner, at the cost of 6 extra messages.
The retry at 0.65 also re-sent a prepare to acceptor-2, even though its ack was already in flight:

```
{"event_id":"ev-29","at":0.65,"kind":"proposal_retry","detail":{"missing":["acceptor-1","acceptor-2","acceptor-3"]}}
```

The selected events are in `evidence-excerpt.jsonl.txt`, and the full reports are in
`baseline-report.md` and `changed-report.md`.

## Surprises and how I checked them

1. **`nth: 2` dropped the 3rd ack, not the 2nd.** In the baseline, m-4 (acceptor-1) and m-6 (acceptor-3)
   were dropped, while m-5 (the 2nd ack) was delivered. In `MemoryTransport._match`, a rule's counter only
   counts messages that earlier rules did not already catch. *Check:* I set both rules to `nth: 1`
   (a scratch run, not included here). That run dropped m-4 and m-5, so the explanation holds. Fault indices
   count per rule, not over all messages of that kind.
2. **Renaming the scenario made the run INCOMPLETE.** The validator is looked up by scenario name
   (`src/nandatown/sim/scenario.py:73`). Adding `validator: consensus` fixed it without changing the checks.

## Limitation

`fault_recovered` cites the retry at 0.65 (`ev-29`) as recovery, but that retry was set off by the timer
before the drop could be noticed. So the check shows that a retry happened, not that the proposer
detected the loss. Latency here is a fixed 0.1 s with one seed. On a real network with jittery latency,
a 0.15 s timer would mostly cause duplicate traffic.

## Tools and help

Claude Code (Claude Opus 5.5) installed the package, ran both scenarios, read the transport and agent code,
proposed the scenario, the setting and the hypothesis, and drafted this README. I reviewed and accepted that
choice, and I checked the drop and commit lines (`ev-23`, `ev-28`, `ev-38`, `ev-44`) in `events.jsonl` myself.
Sources: the repository README and source code. No other human help.

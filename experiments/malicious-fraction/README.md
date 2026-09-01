# Experiment: does `malicious_fraction` do anything?

## Part A — Scenario

[`reputation`](../../scenarios/reputation.yaml): 16 honest traders, 4 malicious
traders, 1 observer tracking reputation over 5 rounds. Ran it once unmodified
as the baseline (`baseline.yaml` → `traces/reputation.jsonl`).

## Part B — The change

**Setting changed:** `task.config.malicious_fraction`, from `0.2` to `0.5`
(`my.yaml` → `traces/mal50.jsonl`). Nothing else touched, including `seed: 42`.

**Hypothesis, written before running (full reasoning in
[HYPOTHESIS.md](HYPOTHESIS.md)):** the scenario declares its malicious
population twice — `agents.roles` explicitly lists 4 malicious agents, and
`malicious_fraction: 0.2` restates the same 4/20 ratio. I expected the run to
be unchanged, since `roles` looked like the thing actually driving agent
creation, making `malicious_fraction` redundant and unconsulted at runtime.

## Evidence

`reputation.jsonl` (0.2) and `mal50.jsonl` (0.5) are **identical event
sequences** once timestamps are stripped: same 665 events (21 start, 280
send, 340 receive, 3 broadcast, 21 stop), same four malicious agents
(`malicious-0..3`), same per-agent send counts (9–11 malicious vs. 11–17
honest). Raising `malicious_fraction` 2.5x had zero measurable effect.
Hypothesis confirmed — for this case.

## Investigation

That result only tells you `roles` beats `malicious_fraction` *when both are
set*. To check whether `malicious_fraction` does anything at all, I removed
`agents.roles` entirely and kept `malicious_fraction: 0.5`
(`noroles.yaml` → `traces/noroles.jsonl`, 20 agents total).

Result: 10 malicious agents out of 20 — exactly the 0.5 fraction.
`malicious_fraction` isn't dead code; it does size the malicious population.
It's just silently ignored, rather than validated or erroring, whenever
`roles` already specifies one. That silent precedence (not the field being
unused) is the actual surprise here.

## Files

- `baseline.yaml`, `my.yaml`, `noroles.yaml` — the three configs
- `traces/reputation.jsonl`, `traces/mal50.jsonl`, `traces/noroles.jsonl` — matching traces
- `HYPOTHESIS.md` — hypothesis, prediction, and result written inline
- `baseline-report.html` — rendered report for the baseline run

## AI use

Used Claude Code (Sonnet 5) as a pair-programming assistant throughout:
running the scenarios and diffing configs, writing the trace-comparison
script (strip timestamps, compare event sequences, tally per-agent send
counts), and drafting this README from the resulting data. The hypothesis,
the choice of what to change, and the interpretation of the results are
mine.

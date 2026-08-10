# Reputation experiment: what changes when agents have more time to interact?

I was curious to see whether giving agents more time to interact would change
how effectively harmful behavior was identified. To explore this, I asked: if
a reputation system sees more interactions, does it become better at noticing
harmful behavior?

## Hypothesis

I expected that increasing the number of rounds would give the observer more
chances to receive reports about malicious agents. I expected more trace
evidence and better reporting coverage, while recognizing that more messages
do not automatically guarantee correct detection.

## Design

I started with NANDA Town's built-in `reputation` scenario: 16 honest traders,
4 malicious traders, and one observer. To keep the comparison focused, I held
the seed, agents, plugins, failures, and duration constant, and changed just
one parameter:

```yaml
task.config.rounds: 5 -> 10
```

## Results

| Run | Events | Messages | Reputation scoring | Warnings |
| --- | ---: | ---: | --- | --- |
| Baseline, 5 rounds | 665 | 620 | FAIL: `malicious-3` was not reported | PASS: 3/3 warnings |
| Treatment, 10 rounds | 1,225 | 1,180 | PASS: 4 cheaters checked, 20 agents scored | PASS: 3/3 warnings |

With 10 rounds, the trace gained 560 events and 560 messages. The initial
hypothesis was supported: giving agents more time to interact improved the
identification of harmful behavior. We can see this in the
`reputation_scoring` validator, which changed from failing to passing. This
means that every agent that emitted a `cheat:` message had a matching bad
report. The warning validator passed in both runs, so the additional rounds
improved reporting coverage without changing the required warning outcome.

## Investigation

The baseline failure gave me something concrete to investigate rather than a
reason to discard the run. I inspected the trace with `nest inspect` and ran
the reputation validators. The failure named the missing report
(`malicious-3`), while the separate warning property still passed. I then
checked the scenario and validator logic to separate an evidence-coverage
issue from an installation problem. `nest doctor` passed all 7 checks. With
the same seed and otherwise identical configuration, the 10-round run resolved
the missing-report failure.

## Reproduce

From the repository root:

```bash
uv run nest run scenarios/reputation.yaml -o traces/reputation-baseline.jsonl
uv run nest run experiments/reputation-rounds/reputation-rounds-experiment.yaml \
  -o traces/reputation-rounds-10.jsonl
uv run nest inspect traces/reputation-baseline.jsonl
uv run nest inspect traces/reputation-rounds-10.jsonl
```

Then validate each trace with `nest_core.validators.validate_trace(...,
"reputation")`.

## Tools and help

I used Codex to navigate the documentation, set up the environment, and
troubleshoot issues that appeared in the terminal. I used NANDA Town's README,
quickstart, scenario guide, CLI, and built-in validators.

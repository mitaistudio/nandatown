# Voting threshold experiment

## Choice

I started from the built-in `voting` scenario because its `threshold` setting
directly controls whether a proposal passes. I changed exactly one supported
setting:

```yaml
task:
  config:
    threshold: 0.67
```

The baseline keeps `task.config.threshold: 0.5`. Both runs use seed `42`, 20
state-machine agents, 1 proposer, 1 coordinator, 18 voters, `rounds: 5`,
`failures.message_drop: 0.0`, and `duration: "ticks: 10000"`.

## Hypothesis

Raising the voting threshold from 0.5 to 0.67 should make proposals harder to
pass. I expect more rounds to be rejected because the same set of yes/no votes
now needs roughly a two-thirds yes share instead of a simple majority.

## How to reproduce

```bash
uv sync
uv run nest doctor
uv run nest run voting -o ./traces/voting-baseline.jsonl
uv run nest run docs/hackathon/submissions/voting-threshold/voting_threshold.yaml
```

Then compare outcomes:

```bash
uv run python -c "
import json
from collections import Counter
from nest_core.metrics import compute_metrics

metrics = ['delivery_rate', 'message_count', 'agent_count']
for label, path in [
    ('baseline', 'traces/voting-baseline.jsonl'),
    ('threshold_0.67', 'traces/voting_threshold.jsonl'),
]:
    outcomes = Counter()
    tallies = []
    for line in open(path):
        ev = json.loads(line)
        msg = str(ev.get('msg', '')).rsplit('|sig:', 1)[0]
        if ev.get('kind') == 'send' and msg.startswith('result:'):
            _, rnd, result, tally = msg.split(':')
            outcomes[result] += 1
            tallies.append(f'round {rnd}: {result} ({tally})')
    print(label, compute_metrics(path, metrics), dict(outcomes), tallies)
"
```

Validate the traces:

```bash
uv run python -c "
from pathlib import Path
from nest_core.validators import validate_trace
for label, path in [
    ('baseline', 'traces/voting-baseline.jsonl'),
    ('threshold_0.67', 'traces/voting_threshold.jsonl'),
]:
    print(label)
    for r in validate_trace(Path(path), 'voting'):
        print(('PASS' if r.passed else 'FAIL'), r.name, '-', r.detail)
"
```

## Evidence

I ran both scenarios locally with `uv run` after `nest doctor` reported
`7/7 checks passed`.

| Run | threshold | passed rounds | rejected rounds | yes votes | no votes | delivery_rate | message_count |
|---|---:|---:|---:|---:|---:|---:|---:|
| Baseline | 0.50 | 5 | 0 | 59 | 31 | 1.0000 | 370 |
| Modified | 0.67 | 1 | 4 | 59 | 31 | 1.0000 | 370 |

Round-level results:

| Round | Vote tally | Baseline result | Modified result |
|---|---:|---|---|
| 1 | 12/18 yes | passed | rejected |
| 2 | 11/18 yes | passed | rejected |
| 3 | 12/18 yes | passed | rejected |
| 4 | 9/18 yes | passed | rejected |
| 5 | 15/18 yes | passed | passed |

Validator output:

```text
baseline
PASS voting_tally_correct - checked 5 rounds
PASS voting_all_counted -
PASS voting_no_double_vote - checked 90 votes

threshold_0.67
PASS voting_tally_correct - checked 5 rounds
PASS voting_all_counted -
PASS voting_no_double_vote - checked 90 votes
```

## Investigation

The hypothesis matched the result. With `threshold: 0.5`, every round passed.
With `threshold: 0.67`, only round 5 passed.

The important detail is that the vote stream did not change: both runs had 59
yes votes, 31 no votes, 370 total message events, and 100% delivery. That makes
the experiment clean. The only changed setting was the rule used by the
coordinator to interpret the same vote tallies.

Rounds 1 and 3 each had 12 yes votes out of 18. That is enough for a simple
majority, but `12 / 18 = 0.666...`, which is just below `0.67`, so both rounds
changed from `passed` to `rejected`. Round 5 had `15 / 18 = 0.833...`, so it
still passed under the stricter threshold.

## AI and other help

I used ChatGPT/Codex to read the assignment and docs, inspect how the voting
threshold is applied, run the scenario commands, compare metrics and outcomes,
and draft this concise README. The experiment choice, commands, and conclusions
are recorded here so reviewers can verify the work from the repository.

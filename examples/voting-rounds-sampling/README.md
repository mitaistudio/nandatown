# Voting over a longer sampling horizon

## Choice

I used the built-in `voting` scenario and changed exactly one supported setting:
`task.config.rounds`, from `5` to `50`. The seed, 18 voters, 0.5 decision
threshold, layer stack, failure settings, duration, metrics, and output setting
are unchanged.

I chose this setting because each `VoterAgent` votes yes when a seeded random
draw is greater than 0.3, giving an expected yes probability of 70%. The five
built-in rounds produce only 90 votes. Fifty rounds produce 900 votes, which is
a more useful sample for asking whether the trace reflects that configured
behavior. This scenario-and-setting combination was not represented in the
repository's 115 existing pull requests when I began the experiment.

## Hypothesis, recorded before running

With the same seed, I expect the first five rounds of the treatment to match
the baseline exactly. Extending the run should consume new random draws only
after those rounds; it should not rewrite earlier decisions.

Each completed round should contain 18 proposal sends, 18 vote sends, and one
result send. I therefore expect message activity and completed decisions to
increase by exactly 10x: from 185 sends in five rounds to 1,850 sends in fifty
rounds. With zero failure injection, delivery rate should remain 1.0 and all
voting validators should pass. Across 900 votes, the observed yes share should
be reasonably close to 70%, although a finite deterministic sample need not be
exactly 70%.

The checks I plan to make are:

1. Compare `nest inspect` metrics and validator output for the baseline and
   treatment traces.
2. Count proposals, votes, results, passed decisions, and rejected decisions.
3. Compare the first five rounds event-for-event after excluding lifecycle
   records.
4. Investigate any non-linear message growth, missing round, changed early
   decision, validator mismatch, or yes share far from 70% in the source and
   raw trace.

## Evidence

Both runs used seed 42. The treatment trace contains all 50 result messages,
and the first five rounds contain the same 370 send/receive events as the
entire baseline trace, in the same order and with the same payloads.

| Measure | Baseline: 5 rounds | Treatment: 50 rounds |
|---|---:|---:|
| Total events | 410 | 3,740 |
| Send events | 185 | 1,850 |
| Receive events | 185 | 1,850 |
| Message events | 370 | 3,700 |
| Proposal sends | 90 | 900 |
| Vote sends | 90 | 900 |
| Result sends | 5 | 50 |
| Yes votes | 59 | 642 |
| Yes share | 65.56% | 71.33% |
| Passed / rejected | 5 / 0 | 50 / 0 |
| Delivery rate | 1.0 | 1.0 |
| Dropped messages | 0 | 0 |
| Unique communicating pairs | 37 | 37 |

The validators passed in both runs and expanded their evidence with the
experiment:

| Validator | Baseline | Treatment |
|---|---|---|
| `voting_tally_correct` | PASS, checked 5 rounds | PASS, checked 50 rounds |
| `voting_all_counted` | PASS | PASS |
| `voting_no_double_vote` | PASS, checked 90 votes | PASS, checked 900 votes |

The treatment's mean tally was 12.84 yes votes out of 18, close to the
configured expectation of 12.6. Round tallies ranged from 9 to 16 yes votes.

## Investigation and what I learned

The main result supported the hypothesis. Extending the horizon did not
perturb earlier behavior: the first five rounds and their outcomes were
identical. Message activity, completed rounds, and validator evidence all
grew by exactly 10x, while delivery reliability and the communication graph
were unchanged. The overall yes share moved from 65.56% in the small sample
to 71.33% in the larger sample, closer to the `VoterAgent` rule's 70%
probability.

Two details initially looked surprising:

1. **All 50 proposals passed.** This does not mean every voter voted yes.
   The coordinator uses `yes_count / total >= 0.5`, so 9 yes votes out of 18
   are enough. Two rounds passed on exactly that tie. Under independent 70%
   yes votes, one round has about a 97.90% chance of reaching at least 9 yes
   votes, and all 50 passing still has about a 34.66% probability. The result
   is therefore plausible rather than evidence of a broken random generator.
2. **Total events did not grow by exactly 10x.** Message events did grow from
   370 to 3,700, but each trace also has a fixed 20 start and 20 stop events.
   Those 40 lifecycle records explain the totals of 410 and 3,740.

I learned that `rounds` is a clean sampling-horizon control in this scenario:
it adds independent ballots without changing the first ballots, topology, or
delivery conditions. A short run can make a seeded 70% voting policy look
less representative than it is. I also learned not to interpret “50 of 50
proposals passed” as unanimous agreement; the raw tallies and the inclusive
majority rule matter. Finally, the unchanged `duration: 0.0` is a reminder
that the default in-memory transport has zero simulated latency. This
experiment measures protocol behavior and evidence volume, not real-time
performance.

## Reproduce

From the repository root:

```bash
uv run nest doctor

uv run nest run scenarios/voting.yaml \
  -o traces/voting-baseline-5-rounds.jsonl
uv run nest run examples/voting-rounds-sampling/voting-50-rounds.yaml \
  -o traces/voting-treatment-50-rounds.jsonl

uv run nest inspect traces/voting-baseline-5-rounds.jsonl
uv run nest inspect traces/voting-treatment-50-rounds.jsonl
```

Run the scenario validators on either trace:

```bash
uv run python -c "
from pathlib import Path
from nest_core.validators import validate_trace
for result in validate_trace(Path('traces/voting-treatment-50-rounds.jsonl'), 'voting'):
    print(('PASS' if result.passed else 'FAIL'), result.name, '-', result.detail)
"
```

## Use of AI and other help

I used OpenAI Codex to inspect the repository and existing pull requests,
identify a scenario-setting combination that had not already been submitted,
run the controlled comparison, analyze the JSONL traces, and help draft this
write-up. I reviewed the scenario choice, hypothesis, evidence, investigation,
and final changes before submission.

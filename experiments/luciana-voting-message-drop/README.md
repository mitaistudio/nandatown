# Voting under 5% message loss

## Experiment

I ran the built-in `voting` scenario as a baseline and changed exactly one supported setting:

```yaml
failures:
  message_drop: 0.0
```

to:

```yaml
failures:
  message_drop: 0.05
```

I kept the 20 agents, five rounds, threshold, seed, and all other settings unchanged.

## Hypothesis

I expected a 5% message-drop rate to cause a modest reduction in delivered messages, but I thought the system would still complete at least some voting rounds because it had 18 voters. I wanted to test whether the effect on the voting process would be proportional to the communication failure or whether a small amount of message loss could prevent the protocol from completing.

## Results

| Evidence                      | Baseline | 5% message drop |
| ----------------------------- | -------: | --------------: |
| Agents                        |       20 |              20 |
| Send attempts                 |      185 |              34 |
| Receives                      |      185 |              32 |
| Dropped messages              |        0 |               2 |
| Votes received by coordinator |       90 |              16 |
| Completed rounds              |        5 |               0 |
| Reported success rate         |     100% |          94.12% |

The two dropped messages were the first-round proposals addressed to `voter-13` and `voter-17`. Those agents never received the proposal and therefore did not vote. The coordinator received 16 votes but required all 18 before announcing a result. Round 1 stalled, and because the proposer waits for that result, rounds 2–5 never started.

## What surprised me and how I investigated it

The effect was not proportional. Two drops among 34 attempted messages produced a 94.12% delivery rate but reduced completed voting rounds from five to zero. I compared the trace summaries, searched the JSONL trace for dropped messages and results, and counted the votes received by the coordinator. I then ran the voting validators. All three returned `PASS`, although `voting_tally_correct` reported that it checked zero rounds. The validators assess properties of available votes and completed results but do not verify that the expected rounds actually finish. Finally, I reran the scenario with seed `42` and compared the traces byte for byte; they matched.

## Tools and help

I used the NANDA Town quickstart and scenario documentation, the NEST CLI, Python, and Terminal commands including `diff`, `grep`, and `cmp`. I used OpenAI Codex to explain unfamiliar concepts, troubleshoot commands, consider experiment options, structure the investigation, and edit this README. I personally ran the scenarios, inspected the traces, and verified the evidence reported here.

## Reproduction

Run the baseline:

```bash
nest run voting
```

Run the experiment:

```bash
nest run ./voting-message-drop.yaml
```

Inspect the trace:

```bash
nest inspect ./traces/voting.jsonl
```

The scenario uses seed `42`, making the result reproducible.

## Included evidence

* `voting-message-drop.yaml`: experimental scenario
* `voting-baseline-summary.txt`: baseline trace summary
* `voting-message-drop-summary.txt`: experimental trace summary
* `voting-baseline-validators.txt`: baseline validator output
* `voting-message-drop-validators.txt`: experimental validator output
* `voting-baseline-report.html`: baseline HTML report
* `voting-message-drop-report.html`: experimental HTML report


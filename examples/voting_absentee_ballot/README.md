# The absentee ballot: when is an agent election over?

**Scenario:** `voting`, seed 7, at commit `cd58d758b902d5091d131b85603f1787ad692a11`

## Choice
I delayed voter-1's ballot so that it arrived after the result was announced. I wanted to know whether the final result depends on when the election closes or on when the last ballot is counted.

| Setting | Baseline | Changed |
|---|---|---|
| `faults` | `[]` (default) | `[{action: delay, kind: ballot, nth: 1, delay: 5.0}]` |

Agents, choices, `close_after: 3.0`, layers and seed stayed the same.

## Hypothesis
Plum would win 2-1, the late ballot would still be counted (2-2), and the verdict would still pass. See [HYPOTHESIS.md](HYPOTHESIS.md).

## Run it
```
nandatown run voting --seed 7
nandatown run examples/voting_absentee_ballot/voting_absentee_ballot.yaml --seed 7
```

## Evidence
| | Baseline | Delayed ballot |
|---|---|---|
| Verdict | PASSED | PASSED |
| Result announced | 3.5 | 3.5 |
| voter-1's ballot counted | 0.7 | 5.7 |
| Count when announced | 2-2 | 2-1 for plum |
| Count in the saved announcement | 2-2, total 4 | 2-2, total 3 |

Times are logical seconds. From the changed run's `events.jsonl` (`ev-44`, then `ev-58`):

```
"at":3.5, "kind":"vote_result", "detail":{"counts":{"apricot":2,"plum":2},"total":3}
"at":5.699999999999999, "kind":"ballot_cast", "subject":"voter-1", "detail":{"choice":"apricot"}
```

## Investigation
The saved announcement says 2-2, but its total is 3. Copying the counts at the moment of the announcement gave apricot 1, plum 2. After the late ballot arrived, the same event read 2-2.

`tally()` puts the live `self.counts` dictionary in the event instead of a copy, so a later ballot changes the earlier record. `handle_ballot` also never checks whether voting has closed. The `tally` check reads the changed record, so it passes.

**Limitation:** this is one delayed ballot in one simulation where agents share memory. Agents on separate machines would probably keep the 2-1 result they were sent.

## Use of AI
I used Claude to explore scenarios, set up and run the experiment, and inspect the results. I chose the scenario and the change, and opened the trace myself.

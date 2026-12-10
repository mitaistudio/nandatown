# Voting: closing the vote in the middle of voting

Scenario: `voting` (built-in), NANDA Town commit `cd58d758b902d5091d131b85603f1787ad692a11`.

## Choice

One setting changed in [`scenario.yaml`](scenario.yaml):

```
ballot-box.close_after: 3.0 → 0.3
```

Held fixed: seed 42, the four voters and their choices (voter-double still sends a second ballot), the default layers, `max_time: 60`, and the commit above.

**Why.** Can closing a vote while ballots are still arriving corrupt the result? In the baseline the vote opens at t=0.5, every first ballot is counted at t=0.70, voter-double's second ballot is rejected at t=0.90, and the result is published at t=3.50 (0.5 + `close_after`). With `close_after: 0.3` the tally runs at t=0.80. That is after the first ballots but before the second ballot arrives, so the vote closes in the middle of voting.

The question: when a ballot arrives after the close, does the ballot box refuse it *because the vote is closed*? And does Town's evidence show the difference?

## Hypothesis (written before running the change)

What I knew beforehand: the baseline run (all stages passed, final count `apricot 2, plum 2`, a tie), and the ballot box code in [`agents.py:315-336`](../../src/nandatown/sim/agents.py#L315-L336). I had not read the stage validators and had not run the changed scenario.

Prediction:

- **Published result:** the same as the baseline, `apricot 2, plum 2, total 4`, but published at t=0.80, not t=3.50.
- **The ballot after the close:** voter-double's second ballot arrives at about t=0.90, after the result is out. It is still rejected, but with the reason `already voted`, not "vote closed". `handle_ballot` has no closed check. Only the one-vote rule stops this ballot, and the deadline plays no part.
- **No corruption in this run,** but only by luck: if the ballot arriving after the close had come from a voter who had *not* voted yet, I expect it would have been added to the count after the result was published.

Stage by stage:

| Stage | Baseline | Predicted | Confidence |
|---|---|---|---|
| ballots | Passed | Passed | high |
| one_agent_one_vote | Passed | Passed (the rejection still happens, for the same reason) | high |
| tally | Passed | Passed (published 2–2 matches the four counted ballots) | medium |
| result_broadcast | Passed | Passed | medium: voter-double's second ballot is sent while the result is in flight |
| ledger_conserved | Passed | Passed (no money in this scenario) | high |

Overall: **PASSED**, with the same stage verdicts as the baseline. Only the timing changes. If this is right, Town's checks cannot tell apart "rejected because the voter already voted" from "rejected because the vote was closed". I will check the trace and the validators for that.

## Form answer: setting, reason, hypothesis

> I changed `ballot-box.close_after` 3.0 → 0.3 in `voting` (seed 42, same voters, default layers, commit cd58d75). The tally now runs at t=0.80: after the four first ballots (t=0.70), before voter-double's second ballot (~t=0.90). I wanted to know whether closing mid-vote could corrupt the result. I predicted, before running, an unchanged 2–2 result and all stages passing. The late ballot would still be rejected, but as "already voted", not "closed", because the box has no closed check. I had read the agent code and the baseline, not the validators or the changed run.

## Evidence

The hypothesis was committed (`dd3bb04`) before the changed scenario was run.

```bash
nandatown run voting --out runs/voting-baseline
nandatown run experiments/voting-early-close/scenario.yaml --out runs/voting-early-close
nandatown replay <bundle> --kind ballot_cast      # also ballot_rejected, vote_result
nandatown verify <bundle>                         # both: "bundle verified"
```

| | Baseline (`close_after: 3.0`) | Changed (`close_after: 0.3`) |
|---|---|---|
| First ballots counted | 4 of 4 voters at t=0.70 (ev-35/37/39/41) | 4 of 4 voters at t=0.70 (ev-35/37/39/41) |
| Result published | t=3.50, `apricot 2, plum 2, total 4` (ev-45) | t=0.80, `apricot 2, plum 2, total 4` (ev-42) |
| Second ballot from voter-double | rejected at t=0.90, `already voted` (ev-44) | sent at t=0.80 (ev-47), arrives *after* the result, rejected at t=0.90, `already voted` (ev-57) |
| Run length | 3.6 logical seconds | 0.9 logical seconds |
| Stages | ballots, one_agent_one_vote, tally, result_broadcast, ledger_conserved: all Passed | the same: all Passed |

Trace excerpt from the changed run:

```
t=0.80  ev-42  [ballot-box] vote_result vote {"counts": {"apricot": 2, "plum": 2}, "total": 4}
t=0.80  ev-47  [voter-double] message_sent m-13 {"body": {"choice": "plum"}, ... "kind": "ballot"}
t=0.90  ev-57  [ballot-box] ballot_rejected voter-double {"reason": "already voted"}
```

Every prediction held. The task outcome (a 2–2 tie) is unchanged. The ballot arriving after the close is refused only by the one-vote rule. The ballot box never records that the vote was closed, because [`handle_ballot`](../../src/nandatown/sim/agents.py#L322-L335) has no closed check.

## Investigation

**Assumption tested.** My hypothesis said that a *first* ballot arriving after the close would still be counted after the result was published. The main run could not show this, so I ran one side check. [`investigation/late-ballot.yaml`](investigation/late-ballot.yaml) is the changed scenario plus a 0.3 s `delay` fault on the first ballot (voter-1, apricot). This side check is not the experiment; it only tests that assumption.

**What surprised me.** The run **passed**, and its trace contradicts itself:

```
t=0.80  ev-41  [ballot-box] vote_result vote {"counts": {"apricot": 2, "plum": 2}, "total": 3}
t=1.00  ev-58  [ballot-box] ballot_cast voter-1 {"choice": "apricot"}
```

At t=0.80 only three ballots had been counted (`total: 3`), yet the counts add up to 4. Voter-1's apricot ballot, counted at t=1.00, appears in a result recorded at t=0.80.

**Explanation.** [`tally`](../../src/nandatown/sim/agents.py#L337-L341) records `{"counts": self.counts, ...}`, which is a reference to the ballot box's live counter, not a copy. `total` is a number and is fixed when written; `counts` is not. The late ballot updates the counter, so it also changes the stored result event and the result messages already sent to voters. The [`tally` validator](../../src/nandatown/sim/validators.py#L1116-L1126) then compares this rewritten record with the voters' configured choices and passes.

**Check of that explanation.** [`investigation/snapshot_check.py`](investigation/snapshot_check.py) reruns the side check, changing only one thing: each event's detail is copied at the moment it is written. The recorded result becomes `{"apricot": 1, "plum": 2}, "total": 3`: plum actually won the published vote. With that record, `tally` **fails** ("the tally must match the first ballot of every voter"). `nandatown verify` accepts the original bundle, because its hashes are taken at the end of the run, after the record was overwritten.

**Conclusion.** Closing mid-vote can corrupt the result. In the side check, the published outcome (plum wins 2–1) was later rewritten into a 2–2 tie in the evidence, and every check passed. Two fixes would be: a "closed" check in `handle_ballot`, and copying event details when they are recorded.

**Proposed fix (not built).** A stricter ballot box would (1) refuse any ballot after the close as `vote closed`, and (2) treat a double vote as disqualifying: the voter is banned and *both* ballots are discarded, not just the second. For (2) to change the result, the tally has to run after the double vote arrives. In this scenario that means `close_after` above 0.4, not the mid-vote 0.3 tested here. With seed 42 I would expect `apricot 2, plum 1` (voter-double's plum ballot removed). The `ballots` and `tally` validators would need to change too, because they expect every voter's first ballot to count. This is a protocol change, not a setting, so it is left as a proposal.

**Limitations.** One seed, scripted voters, and simulated time. The side check adds a second change (the delay fault) to test an assumption, so it is not part of the one-setting experiment. The snapshot script is a diagnostic patch, not a proposed fix.

## Use of AI and other help

- **Claude Code (Opus 5.5)** set up the environment, explained the repository, ran the baseline and the changed scenario, drafted the hypothesis from the baseline timeline and the ballot box code, found the trace inconsistency in the side check, wrote the snapshot diagnostic, and drafted this README.
- **My decisions:** testing the voting scenario, closing the vote *in the middle of voting* (after the first ballots, before the double vote) rather than before any ballot, and reviewing the hypothesis before it was committed.
- **Docs used:** the NANDA Town README and the scenario files in `src/nandatown/sim/scenarios/`.
- **Checked against the output:** in the side-check trace, ev-41 records `"total": 3` while its counts add up to 4.

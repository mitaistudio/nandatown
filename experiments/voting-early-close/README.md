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

_To be added after running._

## Investigation

_To be added after running._

## Use of AI and other help

_To be completed._ Claude Code (Opus 5.5) set up the environment, ran the baseline, and drafted this hypothesis from the baseline timeline and the ballot box code. I reviewed and agreed with it before running.

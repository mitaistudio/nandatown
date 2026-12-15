## Commands to reproduce
Commit: cd58d758b902d5091d131b85603f1787ad692a11
    nandatown run auction                                         # baseline
    nandatown run experiments/auction-vrnv1v2/auction_changed.yaml   # changed

## Results
| | Baseline (sim-91d1dd9ac3ea) | Changed (sim-9fbfc75e11a8) |
|---|---|---|
| $9.50 bid arrives | t=6.7 | t=3.5 (same moment as close) |
| Rejected? | Yes, "task closed" (ev-52) | Yes, "task closed" (ev-38) |
| Winner / paid | bidder-y, $9.00 | bidder-y, $9.00 (ev-40) |
| Run ends | t=6.7 | t=3.8 |
| Verdict | PASSED | PASSED |

At t=3.5 the auction closed first (ev-32), and then the bid was rejected (ev-38):
`"bidder":"bidder-late","cents":950,"reason":"task closed"`. My hypothesis held.
"6000 cents conserved" means all $60 across the four wallets was still accounted for.

## Surprise and investigation
My first changed run (sim-cc1e4bb7f796) said INCOMPLETE: "no validator registered for
'auction_changed'". I had also renamed the scenario so I could tell my runs apart,
which was accidentally a second change. In `src/nandatown/sim/validators.py`,
line 1484 looks up the validator by exact name, and line 1487 produces the error.
After I set the name back to `auction` and reran, all six auction checks passed.
Conclusion: renaming a scenario quietly turns its checks off.

## Limitation
The validator's "bidding" check (validators.py lines 1064–1097) only counts bids:
two accepted and at least one rejected. It never compares the rejected bid's arrival
time with the closing time, so PASSED shows a bid was rejected, not that it was
actually late. I confirmed the timing myself from the trace. I tested only one seed.

## Use of AI and other help
Tools: Claude (AI chat), the NANDA Town README and docs, Git/GitHub, VS Code, PowerShell. No human help.

Claude gave me a high-level overview of NANDA Town and then I decided to go for the auction scenarios. It helped me understand how I should be looking at the outputs and what I should be looking for in the report.md and events.jsonl files. I also renamed the scenario to auction_changed so I could tell my runs apart but this is what led to the surprise. 

Claim I checked: the $9.50 bid is delivered at t=3.5 (ev-37), the same time as the award (ev-32), and rejected at ev-38. There was no need of Claude Code for this assignment.

## Evidence
See `evidence/` for the report and events files from each run.
# Auction with a tied top bid

## Scenario

`auction`: one auctioneer, three bidders. The highest on-time bid wins. One bidder is late and gets rejected.

## What I changed

One setting in `auction.yaml`:

- bidder-x `valuation_cents`: `700` -> `900`

Now bidder-x and bidder-y both bid 900.

## Why I chose it

The baseline always has one clear winner. I wanted to see what happens when two bidders offer the same price. A tie needs a rule, and the scenario doesn't say what that rule is.

## What I expected (written before the run)

bidder-x and bidder-y both bid 900. bidder-x wins and pays 900, because the code breaks ties by bidder name. bidder-late is still rejected. The verdict stays PASSED, because the evaluator only checks the winning price, not which tied bidder won.

## Result

The prediction held.

| | Baseline | Tied bid |
|---|---|---|
| bidder-x bid (ev-27) | 700 | 900 |
| bidder-y bid (ev-30) | 900 | 900 |
| Winner (ev-31) | bidder-y | bidder-x |
| Payment (ev-37) | bidder-y pays 900 | bidder-x pays 900 |
| Item delivered to (ev-47) | bidder-y | bidder-x |
| Late bid (ev-52) | rejected | rejected |
| Verdict | PASSED | PASSED |

Every stage has the same status in both runs. The two reports look the same, but the winner is different. Full reports: `baseline-report.md` and `variant-report.md`.

## Investigation

The first run left one open question. bidder-x is first by name and also bid first. Which one broke the tie?

I ran a follow-up (`followup.yaml`): same tie, but bidder-x now bids later (`bid_delay` 1.0 -> 1.5).

| | Tied bid | Follow-up |
|---|---|---|
| First to bid | bidder-x (t=1.7) | bidder-y (t=1.9) |
| Second to bid | bidder-y (t=1.9) | bidder-x (t=2.2) |
| Winner (ev-31) | bidder-x | bidder-x |
| Verdict | PASSED | PASSED |

bidder-x wins even when it bids second. So the tie goes to the first name in alphabetical order, not the first bid. This matches the code: `award()` in `src/nandatown/layers/coordination.py` sorts bids by amount, then by bidder name.

The evaluator does not see any of this. Its award check in `src/nandatown/sim/validators.py` only tests that the winning amount equals the highest bid. All three runs get the same PASSED report.

## What I learned

- A PASSED verdict only covers what the evaluator checks. The winner changed and the report did not.
- The tie-break rule is real but hidden. It is not in the scenario file or the announcement (`rule: highest`). An agent named "a-bidder" would win every tie.
- To understand a run, I had to read the events, not just the verdict.

One more note: my first idea was to give the winner too little money to pay its bid. Claude tested that on its own copy and the simulator crashed with a Python error instead of writing a report, so I switched to the tie.

## How to reproduce

```
nandatown run auction --out runs/baseline
nandatown run experiments/yunpeng-cui/auction.yaml --out runs/variant
nandatown run experiments/yunpeng-cui/followup.yaml --out runs/followup
```

Reports from my runs: `baseline-report.md`, `variant-report.md`, `followup-report.md`.

## AI and other help

I used Claude (Anthropic) for this exercise. It helped me to review and understand the auction code, suggested the tied-bid experiment, and drafted the code including this README. I picked the scenario, ran every command by myself, and reviewed all the outputs and the text.

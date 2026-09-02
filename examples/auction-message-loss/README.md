# Auction under 1% message loss

**Scenario:** `auction` · **Setting changed:** `failures.message_drop` — `0.0` → `0.01`

## Hypothesis

I chose `message_drop` because the auction scenario ships three invariants —
`winner_highest`, `single_winner`, and `all_notified` — so I could see which
breaks first, and I picked a deliberately tiny rate to test whether damage
scales proportionally.

My hypothesis: 1% loss would cause minimal degradation, with a few auctions
hanging, since the auctioneer waits for all 19 bidders to reply and each
message carries a 1% chance of being dropped.

## What happened


|               | baseline                          | 1% drop             |
| ------------- | --------------------------------- | ------------------- |
| sends         | 285                               | 37                  |
| message types | `auction:95 bid:95 lost:90 won:5` | `auction:19 bid:18` |
| dropped       | 0                                 | 1                   |
| validators    | 3 PASS                            | 2 PASS, 1 FAIL      |


Exactly **one** message was dropped — the announcement to `bidder-17`:

```json
{"kind":"dropped","from":"auctioneer-0","agent":"bidder-17","msg":"auction:item-1:100"}
```

`bidder-17` never learned an auction existed, so it never bid. The auctioneer
waits for all 19 bids before closing a round:

```python
if len(self._bids) >= self._num_bidders:   # no timeout
```

Holding 18, it blocked forever. `won:0` — no auction ever closed, and because
rounds are sequential, rounds 2–5 never began.

The 248 missing messages were not dropped. They were **never sent**.

## What surprised me

Two validators reported PASS on a completely dead run:

```
PASS auction_winner_highest - checked 0 auctions
PASS auction_single_winner  - checked 0 items
FAIL auction_all_notified   - item-1: 18 bidders not notified
```

Both passing validators iterate over *winners*. With zero winners the loop body
never executes, so no violation can be found — vacuously true. Only
`all_notified` caught the failure, because it anchors on *bidders who bid*,
evidence that survives the outage.

A property anchored on the thing that is missing cannot detect that it is
missing.

Note also that `bidder-17` does **not** appear in the FAIL list. The one agent  
actually harmed by the dropped message is invisible to the validator, which  
only knows about bidders who bid.

## Reproduce

```bash
nest run auction -o traces/auction_baseline.jsonl
nest run auction_drop01.yaml -o traces/auction_drop01.jsonl

python -c "
from pathlib import Path
from nest_core.validators import validate_trace
for r in validate_trace(Path('traces/auction_drop01.jsonl'), 'auction'):
    print(('PASS' if r.passed else 'FAIL'), r.name, '-', r.detail)
"
```

Both traces are included in this directory.

## What I would build next

A new scenario: population genetics. Agents carry traits and reproduce over
rounds, with `mutation_rate`, `breeding_rate`, and `death_rate` as
`task.config` settings. Metrics would track genotype and phenotype
distribution and population size, and a validator could assert that no agent
inherits a trait neither parent carried. 3Blue1Brown-style simulations show
how much emergent behaviour comes from a few tunable rates — the same shape as
this experiment, where one rate change caused a total collapse. It reuses
NANDA Town's existing agent, round, and trace machinery on a non-market
domain.

## AI use

Claude Code (Opus 5). I asked it to review the repo and the assignment and
summarise how the scenarios work, then to explain them at an ELI5 level and
give pros and cons of each before I picked one. I ran every shell command
myself with the `!` prefix so it could read the output and help debug. I kept
prodding it to dig deeper into why and how things happened — it located the
auctioneer's wait-for-all-bids logic and the validator sources, and walked
through how the baseline was supposed to run versus how mine failed. It also
reviewed the branch and pushed the PR via the `gh` CLI. All runs were mine and
every claim here was checked against the traces.
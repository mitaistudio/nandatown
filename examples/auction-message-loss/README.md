# Auction under 1% message loss

**Scenario:** `auction` · **Setting changed:** `failures.message_drop` — `0.0` → `0.01`

## Hypothesis

1% message loss would cause roughly 1% degradation — perhaps one of the five
auctions resolving oddly, with `auction_winner_highest` failing if the
auctioneer awarded an item to the highest bid that *arrived* rather than the
highest bid actually made. I expected the other two validators to keep passing.

## What happened

|                | baseline                          | 1% drop              |
| -------------- | --------------------------------- | -------------------- |
| sends          | 285                               | 37                   |
| message types  | `auction:95 bid:95 lost:90 won:5` | `auction:19 bid:18`  |
| dropped        | 0                                 | 1                    |
| validators     | 3 PASS                            | 2 PASS, 1 FAIL       |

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

## Suggested follow-up

A coverage guard for validators: fail any validator that reports zero examined
cases instead of passing it. Every property assertion should have to prove it
inspected something.

## AI use

Claude Code (Opus 5) — reviewed the repo and assignment, explained the
scenarios, located the auctioneer's wait-for-all-bids logic and the validator
sources, and drafted this write-up. I ran every command myself and checked the
claims against the traces.

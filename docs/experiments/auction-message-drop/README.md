# Experiment: `failures.message_drop` on the `auction` scenario

## Part A — scenario explored

`auction` (1 auctioneer, 19 bidders, 5 rounds). Ran the built-in version once:

```bash
nest run auction
nest inspect ./traces/auction.jsonl
python -c "
from pathlib import Path
from nest_core.validators import validate_trace
for r in validate_trace(Path('traces/auction.jsonl'), 'auction'):
    print(('PASS' if r.passed else 'FAIL'), r.name, '-', r.detail)
"
```

Baseline result: 610 trace events, 285 messages delivered, all 5 items
auctioned, all three validators PASS:

```
PASS auction_winner_highest - checked 5 auctions
PASS auction_single_winner - checked 5 items
PASS auction_all_notified - all bidders notified for 5 items
```

## Part B — the experiment

**Setting changed:** `failures.message_drop` from `0.0` to `0.2`
(scenario file: [`scenarios/auction_message_drop.yaml`](../../../scenarios/auction_message_drop.yaml),
copied from the built-in `auction` scenario with only that one field —
plus `name`/`output.trace` for a distinct trace file — touched).

**Why this setting:** it's one of the three documented `failures` knobs,
applies at the transport layer without touching task logic, and the
`auction` validators (highest-bid-wins, single-winner, all-notified) give
concrete pass/fail signal to read the effect off of.

**Hypothesis (written before running):** bid *resolution* would stay
correct — `auction_winner_highest` / `auction_single_winner` would keep
passing, since the auctioneer only reasons over bids that actually
arrive — but `auction_all_notified` would start failing roughly in
proportion to the 20% drop rate, since some result notifications would
get lost.

### Run it

```bash
nest run ./scenarios/auction_message_drop.yaml
python -c "
from pathlib import Path
from nest_core.validators import validate_trace
for r in validate_trace(Path('traces/auction_message_drop.jsonl'), 'auction'):
    print(('PASS' if r.passed else 'FAIL'), r.name, '-', r.detail)
"
```

### Evidence: before vs. after

| | baseline (`drop=0.0`) | experiment (`drop=0.2`) |
|---|---|---|
| trace events | 610 | 96 |
| messages delivered | 285 | 44 (+12 explicitly `dropped`) |
| items auctioned | 5 / 5 | **1 / 5** (stalled in round 1) |
| `auction_winner_highest` | PASS — checked 5 auctions | PASS — **checked 0 auctions** |
| `auction_single_winner` | PASS — checked 5 items | PASS — **checked 0 items** |
| `auction_all_notified` | PASS — all notified | **FAIL** — item-1: 9/19 bidders not notified |

## Part B — investigation

The hypothesis was half right and half wrong in an interesting way. I
expected *proportional* degradation — most items resolved, a handful of
missed notifications. Instead the entire auction stalled after round 1,
and the two "winner" validators only *look* healthy because they had
nothing to check (0 auctions), not because resolution was robust.

I read the task implementation
(`nest_core/scenarios_builtin/auction.py`) to find out why. The
auctioneer's round-resolution logic is:

```python
if len(self._bids) >= self._num_bidders:
    ...pick winner, notify everyone, advance self._round...
```

There is no timeout and no quorum threshold — it waits for *all 19*
bidders to reply before resolving anything, and round advancement is
nested inside that same `if`. Under `message_drop: 0.2`, in round 1
alone 12 of 19 announce messages and 2 of 7 bid replies were dropped,
so `len(self._bids)` (7) never reaches 19. The auctioneer waits forever;
rounds 2–5 are never even announced. This also explains the "PASS" on
`auction_winner_highest`/`auction_single_winner`: they're vacuously true
because zero rounds ever completed, which is the opposite of a robustness
signal — it's exactly the "passing validators aren't proof of
correctness" caveat the repo's own README calls out.

## Tools and help used

Claude Code (Sonnet 5) to explore the repo, run the `nest` CLI, read the
JSONL trace and the `auction.py` source to find the root cause, and draft
this README. No tutorials beyond the repo's own `README.md`,
`docs/quickstart.md`, and `docs/writing-a-scenario.md`. No other AI
tools or human help.

## What I'd build next

A resolution policy for `AuctioneerAgent` that closes a round on a
quorum threshold or a tick-based timeout instead of requiring all
`num_bidders` replies (e.g. `task.config.quorum: 0.8` /
`task.config.round_timeout_ticks`), plus a validator that checks the
auction actually completed all configured rounds under lossy conditions
— "silently stuck forever" is a worse failure mode than "a few bidders
missed a notification," and right now nothing catches it.

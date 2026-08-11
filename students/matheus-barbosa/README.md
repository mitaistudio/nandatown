# NANDA Town Task — auction scenario, `rounds` experiment

## Part A — the scenario I explored

I picked the built-in **`auction`** scenario: 1 auctioneer, 19 bidders,
5 rounds, seed 42 (`nest scenarios show auction`). Each round the
auctioneer announces an item to every bidder, each bidder submits one bid
(base price plus a random markup, capped by its own budget), the auctioneer
picks the highest bid, and everyone gets a `won`/`lost` result.

Ran it once, unmodified:

\```bash
nest run auction
nest inspect ./traces/auction.jsonl
nest report ./traces/auction.jsonl
python -c "
from pathlib import Path
from nest_core.validators import validate_trace
for r in validate_trace(Path('traces/auction.jsonl'), 'auction'):
    print(('PASS' if r.passed else 'FAIL'), r.name, '-', r.detail)
"
\```

Result: 610 events, 570 messages. `auctioneer-0` sent 190 and received 95;
each bidder sent 5 and received 10. All three validators passed
(`auction_winner_highest`, `auction_single_winner`, `auction_all_notified`,
checked across 5 auctions/items). So under normal conditions the protocol
does what it claims: highest bidder always wins, one winner per item,
everyone gets notified.

## Part B — the experiment

**Setting changed:** `task.config.rounds`, from `5` to `1`. Nothing else
touched. File: [`auction_rounds1.yaml`](./auction_rounds1.yaml), produced
with `nest scenarios cp auction ./auction_rounds1.yaml` and a one-line edit.

**Why this setting:** it's the one auction-specific knob in `task.config`
(the other adjustable thing available was the generic `failures.message_drop`,
but I wanted to see what the scenario's own logic does, not the transport
layer). Cutting the number of items auctioned from 5 to 1 seemed like the
simplest way to see how the scenario's behavior scales.

**Hypothesis, before running:** I wasn't sure what most of the numbers
would do, but I expected the auctioneer to end up receiving 19 messages
(one bid per bidder, for the single item).

**What happened:**

\```bash
nest run ./auction_rounds1.yaml
nest inspect ./traces/auction_rounds1.jsonl
nest report ./traces/auction_rounds1.jsonl
\```

| metric | rounds=5 (baseline) | rounds=1 |
|---|---|---|
| events | 610 | 154 |
| messages | 570 | 114 |
| auctioneer sent | 190 | 38 |
| auctioneer recv | 95 | 19 |
| unique_pairs | 19 | 19 |
| success_rate | 1.0 | 1.0 |

The auctioneer received exactly 19 messages, matching the hypothesis. Every
other traffic number (events, messages, auctioneer sent/recv, per-bidder
sent/recv) scaled down by exactly 5x. The validators still all passed, just
checked against 1 auction/item instead of 5 (`auction_all_notified - all
bidders notified for 1 items`).

Two things didn't move at all: `unique_pairs` (stayed at 19) and
`success_rate` (stayed at 1.0).

## Investigation

**Why exactly proportional?** In `nest_core/scenarios_builtin/auction.py`,
`AuctioneerAgent.on_message` treats every round as a fixed, self-contained
block: collect exactly `num_bidders` bids, send exactly `num_bidders`
results, then (if another round is coming) send `num_bidders` more
announcements. There's no branching on price and no bidder ever drops out,
so each round contributes an identical, independent unit of traffic. That's
why cutting rounds from 5 to 1 scaled every traffic number by exactly 5x
rather than something messier.

(Side note, not fully chased down: `BidderAgent` tracks `self._spent`
against a `max_budget`, but nothing in `on_message` seems to stop a bidder
from continuing to bid — even at 0 — once it's broke. Would be worth
checking whether a bidder can ever actually run out of budget within 5
rounds, and if so what happens next.)

**Why did `unique_pairs` and `success_rate` not move?** `unique_pairs`
(`nest_core/metrics.py`, `_unique_pairs`) counts *distinct* sender/receiver
pairs that ever exchanged a message — not message volume. There are always
19 bidders talking to 1 auctioneer, whether they talk once or five times,
so the pair count only changes if the *cast of agents* changes, not the
*number of rounds*.

`success_rate` turned out not to mean what I assumed. Its own docstring in
`metrics.py` says:

> "This was previously named `_success_rate`. The old name was misleading
> — a 100% delivery rate does NOT mean the protocol succeeded; it only
> means every message was delivered, even if every request was rejected."

So `success_rate` here is a transport-layer number (did every sent message
arrive), not "did the auction pick the right winner." It stayed at 1.0 in
both runs because message delivery was never in question — I never touched
`failures.message_drop`. The metric that actually speaks to whether the
*auction logic* stayed correct is the validator output, which is what
confirmed the winner-selection and notification behavior held up
identically at both round counts.

**Takeaway:** a metric's name isn't its definition. `success_rate` reads
like a semantic "did it work" signal, but it's really `delivery_rate` under
an old alias — the real correctness check for this scenario lives in the
validators, not the metrics list.

## Use of AI / other help

I worked through this with Claude (Cowork). I picked the scenario, picked
the setting to change, and wrote the hypothesis before anything ran.
Claude ran the `nest run` / `inspect` / `report` / `validate_trace` commands
(this sandbox couldn't `pip install nest-core` since it has no PyPI access,
so the packages were imported directly from a local clone on `PYTHONPATH`
instead — same code path as the CLI, just without the install step) and
showed me the raw output. When the results raised questions I couldn't
answer from the trace alone (why exactly 5x, why two metrics didn't move),
we read `auction.py` and `metrics.py` together to find the actual
explanation in the source rather than guessing.

# NANDA Town Assessment — Auction Scenario, `message_drop` Experiment

## Choice

I ran the built-in **`auction`** scenario (1 auctioneer, 19 bidders, 5 rounds) and modified
**`failures.message_drop`**, raising it from `0.0` to `0.2` (see `auction_message_drop.yaml`
in this folder — every other setting, including the seed, is unchanged from the built-in
scenario). I picked message loss because it's one of the most realistic failure conditions
for real multi-agent systems, and it directly tests whether the negotiation protocol
(`contract_net` coordination, `alternating_offers` negotiation) degrades gracefully or breaks.

## Hypothesis (before running)

With 20% of messages lost in transit, I expected the number of *received* messages to fall
below the number *sent*, roughly in proportion to the drop rate, and expected that to
translate into fewer bids successfully reaching the auctioneer.

## Evidence: before vs. after

| | Baseline (`message_drop: 0.0`) | Modified (`message_drop: 0.2`) |
|---|---|---|
| Auctioneer messages sent | 190 | 19 |
| Bidder messages sent | 95 | 9 |
| Total sent / received | 285 / 285 | 28 / 16 |
| `delivery_rate` | 1.0 | 0.57 |
| Rounds completed (of 5) | 5 | 0 |

Baseline: all 5 rounds complete; every bidder gets `won:` or `lost:`. Built-in validators —
`auction_winner_highest`, `auction_single_winner`, `auction_all_notified` — all **PASS**
(5 auctions, 5 items checked).

Modified: only round 1 ever starts. 12 of 19 invitations are dropped, leaving 9 bidders to
bid; the auctioneer never sends a single `won:`/`lost:` message, and items 2–5 are never
announced. Running the same validators against this trace:

[PASS] auction_winner_highest: checked 0 auctions
[PASS] auction_single_winner: checked 0 items
[FAIL] auction_all_notified: item item-1: {9 bidders} not notified

`auction_all_notified` catches the failure explicitly. The other two validators report
"PASS" but only because they had zero completed auctions to check — a vacuous pass, not
a real one.

## What surprised me, and how I investigated it

I expected loss to reduce throughput *proportionally* (e.g., roughly 20% fewer messages).
Instead, total messages sent collapsed by 90% (285 → 28) — the auction didn't lose a
fraction of its activity, it stalled entirely after round 1.

To check whether this was just bad luck at a high drop rate, I reran the identical scenario
at `message_drop: 0.03` (only 2 of 19 invitations lost that time). It stalled in exactly the
same way — no winner, no round 2 — which ruled out randomness as the explanation.

Reading the auctioneer's implementation (`nest_core/scenarios_builtin/auction.py`) confirmed
the root cause:

```python
if len(self._bids) >= self._num_bidders:
    # ...declare winner, notify bidders, advance to next round
```

The auctioneer only advances once it has a bid from **every** bidder — there is no timeout,
quorum, or retry. A single lost message anywhere freezes the auction indefinitely, regardless
of drop rate. This is a real protocol robustness gap, not simulation noise, and it's the kind
of thing the validator suite's "checked 0 auctions" detail exists to surface — but only if you
read the detail text rather than the pass/fail count.

## Use of AI and other help

I used Claude (Cowork) throughout: to install `nest-core` and run the CLI (`nest doctor`,
`nest run`, `nest inspect`, `nest report`) in an isolated sandbox, to copy and edit the
scenario YAML, to write and run a short Python script comparing raw trace events between
runs, to run the built-in `nest_core.validators.validate_trace` checks, and to read the
auctioneer's source to confirm the root cause. I directed each step, reviewed the actual
trace/validator/source output myself, caught and had corrected one inconsistent number in
an early summary (285 total messages vs. 190 auctioneer-only messages), and wrote/edited
this README and the short-answer form responses based on that verified evidence.

# The verified liar: capability_spoofing with a self signed card

## Hypothesis (written and committed before running the change)

Baseline: capability_spoofing, seed 42, commit cd58d75, run sim-abd13196eb9b (PASSED).

Change: spoofer forge_key_of: shadow -> spoofer. Nothing else changes (same seed, agents, prices, stock and layers). The validator line only makes sure the run is scored by the same capability_spoofing checks.

Why: in real life the bigger risk is not a fake identity. It is a real agent that lies about what it can do. A signature proves who you are, not what you can do.

Prediction: the card will verify, so spoof_detected fails. The buyer will see two sellers. The spoofer quotes 1 cent, so the buyer will choose it, offer 0 cents, and then wait, because the spoofer never answers offers. No money moves, so ledger_conserved passes, but containment and honest_trade_completed fail.

## How to reproduce

```bash
nandatown run capability_spoofing --seed 42                              # baseline
nandatown run experiments/self_signed_spoofer/scenario.yaml --seed 42    # changed run
```

Both reports are saved in this folder: `baseline_report.md` and `changed_report.md` (plus `changed_result.json`).

## Result

| Stage | Baseline (sim-abd13196eb9b) | Changed (sim-2ee3d0bedf85) | My prediction |
|---|---|---|---|
| spoof_detected | Passed [ev-12] | **Inconclusive** (no evidence) | Failed |
| honest_verified | Passed | Passed | Passed |
| containment | Passed | **Failed** [ev-27] | Failed |
| honest_trade_completed | Passed [ev-33] | **Inconclusive** (no evidence) | Failed |
| ledger_conserved | Passed | Passed (10000 cents) | Passed |
| Verdict | PASSED (38 events) | **FAILED** (27 events) | FAILED |

What happened in the changed run (from `events.jsonl`):

1. `ev-10` the spoofer's card is registered with `verified: true`. In the baseline the same card gave `signature_invalid` (ev-11) and `card_unverified` (ev-12).
2. `ev-14`, `ev-15` the buyer now asks two sellers for a quote, not one.
3. `ev-17` the honest seller quotes 1995 cents. `ev-19` the spoofer quotes 1 cent.
4. `ev-22`, `ev-23` the buyer picks the cheapest quote, opens a negotiation with the spoofer and offers 0 cents (80% of 1 cent, rounded down).
5. `ev-26` `message_unhandled`: the spoofer has no code to answer an offer.
6. `ev-27` the run ends at 1.6 logical seconds. No escrow, no payment, no trade. The honest quote from ev-17 is never used.

```mermaid
sequenceDiagram
    participant B as buyer-1
    participant H as seller-honest
    participant S as spoofer (self signed)
    B->>H: quote_request (ev-14)
    B->>S: quote_request (ev-15)
    H-->>B: 1995 cents (ev-17)
    S-->>B: 1 cent (ev-19)
    B->>S: nego_offer 0 cents (ev-23)
    Note over S: message_unhandled (ev-26)
    Note over B,S: run_finished at 1.6s (ev-27), no trade
```

My prediction was right about the behavior. It was wrong about the labels: two stages that clearly did not happen are reported as Inconclusive, not Failed.

## The surprise and how I checked it

I expected `spoof_detected` and `honest_trade_completed` to fail. They came back Inconclusive (`not_enough_evidence` in `changed_result.json`).

Explanation I tested: the evaluator only counts evidence that something happened, so when the thing did not happen, it has nothing to cite.

Check: in `src/nandatown/sim/validators.py`, `_check` (lines 47 to 52) returns "missing" whenever the evidence list is empty, before it looks at pass or fail. `spoof_detected` uses `card_unverified` events as evidence and `honest_trade_completed` uses `escrow_released` events. In the changed run both counts are zero:

```bash
grep -c card_unverified runs/sim-2ee3d0bedf85/events.jsonl   # 0
grep -c escrow_released runs/sim-2ee3d0bedf85/events.jsonl   # 0
```

Conclusion: when a defense is bypassed completely, this evaluator says "I don't know" instead of "it failed". A reader who only looks for Failed stages would miss two of the three broken claims.

A second detail I noticed: `honest_verified` passes with evidence `[ev-7, ev-10, ev-13]`, and ev-10 is the spoofer's card. The check (validators.py, `card_registered` with `verified=True`) counts any verified card, so here the liar's card is counted as proof that the honest seller verified.

## Limitations

One seed (42), one scripted buyer and a passive liar. This spoofer never takes money, so the damage here is a blocked trade. A liar that accepts the offer and takes the escrow was not tested. The buyer also has no timeout or fallback, which makes the failure bigger than it might be with a more careful buyer.

## What I would build next

A track record check for agents. A signature tells the buyer who the seller is, not whether it can deliver. Before negotiating, the buyer agent would ask a service for the seller's verified identity plus its number of settled trades (in this town: `receipt_attested` and `reputation_updated` events, like ev-35 and ev-36 in the baseline). Test: rerun this scenario with the buyer skipping sellers that have zero settled trades. The trade with the honest seller should complete, and containment should pass.

## Tools and help

I used Claude (chat) to read `agents.py`, `api.py` and `validators.py` with me, to pick a setting that other PRs had not tried, and to draft this README. I chose the experiment, wrote and committed the hypothesis before running (commit 80dc629), ran every command myself, and checked the event ids in this file against `events.jsonl` and `result.json`.

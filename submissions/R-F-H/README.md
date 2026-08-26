# Auction under one byzantine bidder: unanimity clearing halts the market

**Scenario:** built-in `auction` (1 auctioneer, 19 bidders, 5 rounds, seed 42)
**Change (exactly one):** added `byzantine_agents: 0.05` to the `failures` block (baseline: absent/0.0). With 20 agents this flips exactly one bidder into sending garbled payloads.

## Why this setting

I've spent a decade in market infrastructure (ETPs, custody, regulatory design). The question that interests me in agent markets isn't only whether messages arrive — it's how the clearing rule absorbs a *misbehaving participant*. Random loss tells you about fragility; a byzantine participant tells you about adversarial surface.

## Hypothesis (written before running)

The auctioneer ignores the one unparseable bid; each round clears among the 18 honest bidders at essentially unchanged prices. Modest participation loss, all 5 rounds complete, all 5 items sold.

## Result

| Metric (`nest inspect`) | Baseline | `byzantine_agents: 0.05` |
|---|---|---|
| Total events | 610 | **116** |
| Messages | 570 | **76** |
| Receive events | 285 | **38** |
| Rounds announced | 5 (item-1…item-5) | **1 (item-1 only)** |
| Items sold (`won:` events) | 5 (10 events) | **0** |
| Parseable bids received, round 1 | 19/19 | 18/19 |
| Garbled payloads | 0 | 1 (bidder-9) |

The hypothesis was wrong in an instructive way. The auctioneer's close condition waits for a valid bid from **every** registered bidder (`len(bids) >= num_bidders`, `auction.py` line 50) with no timeout. Bidder-9's single garbled bid never parses, the count sticks at 18/19, round 1 never closes, and rounds 2–5 are never announced. The market doesn't degrade — it halts.

## Investigation

1. **Trace:** counted bid receives after the round-1 announcement — 18 parseable plus one garbled payload from bidder-9; zero `won:` events; no round-2 announcement; total events collapse 610 → 116 and messages 570 → 76.
2. **Source:** read the auctioneer agent in `nest-core` and found the unanimity-based close condition at line 50, with no deadline.
3. **Robustness:** re-ran with `byzantine_agents: 0.10` (two byzantine bidders) — identical outcome (116 events, zero sales). The cliff is at one.
4. **Control:** is total collapse inherent to failure injection, or specific to this clearing rule? Ran `marketplace` with `message_drop: 0.05`: `sold:` events fell 532 → 348 but the market kept functioning. Bilateral pairs fail *independently*; unanimity clearing fails *systemically*.

## What I learned

In a market whose clearing rule requires unanimous participation, every participant holds a free, anonymous option to halt the entire market — no need to drop packets, win an auction, or spend a credit. One malformed message is a market-wide denial of service, and the trust layer records nothing against the attacker because the misbehavior never produces a scoreable interaction. Real venues strip this option from participants by clearing on the clock (batch windows / deadlines), not on the roll call. For agent markets, *liveness of the clearing rule under the worst participant* is the property worth testing.

## Reproduce

```bash
pip install "nest-core[plugins]"          # requires Python 3.12+
nest run auction                          # baseline → traces/auction.jsonl
nest scenarios cp auction ./auction_byzantine.yaml
# edit: name → auction_byzantine; add byzantine_agents: 0.05 under failures;
#       output trace → ./traces/auction_byzantine.jsonl
nest run ./auction_byzantine.yaml
nest inspect traces/auction.jsonl
nest inspect traces/auction_byzantine.jsonl
```

Seed 42 is fixed in the scenario, so results are deterministic. Both traces are included in this folder.

## AI and other help (disclosure)

Claude (Anthropic) assisted as a research and drafting partner: scoping the repo, reading built-in scenario source, helping identify the close condition after the halt appeared, and editing this README. I ran every command myself and personally inspected the traces. Other resources: NANDA Town Quickstart and scenario guide, `nest` CLI docs, and a skim of open course-repo PRs to follow the `submissions/` folder convention. No other human help.

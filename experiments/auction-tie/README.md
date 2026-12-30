# Auction Experiment: How Does NandaTown Resolve Tied Bids?

## Experiment Setup

- **Scenario:** `auction` (Lab mode)
- **NandaTown commit:** `cd58d758b902d5091d131b85603f1787ad692a11`
- **Releases:** `evaluator lab-0.2.6`, `nandatown 0.2.0`, `python 3.14.6`
- **Seed:** `42`
- **Modified scenario file:** `experiments/auction-tie/auction.yaml`

## Research Question

When two eligible bidders submit identical winning bids at different times in a sealed-bid auction, how does NandaTown determine the winner and ensure that only the winning bidder pays?

## Proposed Change

- **Changed setting (baseline → changed):** `bidder-x` `valuation_cents`: `700` → `900`
- **Held fixed:** `seed: 42`, `bidder-y` (`valuation_cents: 900`, `bid_delay: 1.2`), `bidder-x` (`bid_delay: 1.0`), `bidder-late` (`valuation_cents: 950`, `bid_delay: 6.0`), starting balances (`2000` cents each), auctioneer `close_after: 3.0`, and all default Lab protocol layers (`coordination: contractnet.v1`, `payments: ledger.v1`).

## Original Hypothesis

Before running the tied-bid scenario, I predicted that:

1. `bidder-x` will win the auction because it submits its bid earlier (`bid_delay: 1.0`) than `bidder-y` (`bid_delay: 1.2`).
2. `bidder-x` will make exactly one payment of 900 cents to the auctioneer and receive the item, while the losing bidders will incur no charges.

## Results

### Baseline Results

- **Run ID:** `sim-970a4b2f383b`
- **Seed:** `42`
- **Verdict:** `PASSED`
- **Duration:** `6.7` logical seconds (deterministic)
- **Events recorded:** `53` (`21` intents)
- **Validation stages:** `6/6` applicable stages passed (`announced`, `bidding`, `award`, `settlement`, `delivery`, `ledger_conserved`); `1` stage (`privacy`) marked `Not tested` (`no redaction declared by this scenario`).

| Event ID | Time (s) | Event Kind | Observation |
|---|---:|---|---|
| `ev-18` | 0.5 | `task_announced` | Auctioneer announced `print-001` (`rule: highest`) |
| `ev-27` | 1.7 | `bid_placed` | `bidder-x` submitted 700 cents |
| `ev-30` | 1.9 | `bid_placed` | `bidder-y` submitted 900 cents |
| `ev-31` | 3.5 | `task_awarded` | `bidder-y` won at 900 cents |
| `ev-37` | 3.6 | `payment_settled` | `bidder-y` paid `auctioneer` 900 cents |
| `ev-47` | 3.8 | `message_delivered` | Item delivered to `bidder-y` |
| `ev-52` | 6.7 | `bid_rejected` | Late bid of 950 cents rejected (`task closed`) |

In the baseline scenario, `bidder-y` won because it submitted the highest eligible bid. I compared the award (`ev-31`) and settlement (`ev-37`) records and confirmed that the recorded winner matched the payer (`bidder-y`), the recipient was `auctioneer`, and the payment amount matched the awarded 900 cents.

### Tied Bid Results

- **Run ID:** `sim-189b4b59fb52`
- **Seed:** `42`
- **Changed setting:** `bidder-x` `valuation_cents`: `700` → `900`
- **Verdict:** `PASSED`
- **Duration:** `6.7` logical seconds (deterministic)
- **Events recorded:** `53` (`21` intents)
- **Validation stages:** `6/6` applicable stages passed (`announced`, `bidding`, `award`, `settlement`, `delivery`, `ledger_conserved`); `1` stage (`privacy`) marked `Not tested` (`no redaction declared by this scenario`).

| Event ID | Time (s) | Event Kind | Observation |
|---|---:|---|---|
| `ev-18` | 0.5 | `task_announced` | Auctioneer announced `print-001` (`rule: highest`) |
| `ev-27` | 1.7 | `bid_placed` | `bidder-x` submitted 900 cents |
| `ev-30` | 1.9 | `bid_placed` | `bidder-y` submitted 900 cents |
| `ev-31` | 3.5 | `task_awarded` | `bidder-x` won at 900 cents |
| `ev-37` | 3.6 | `payment_settled` | `bidder-x` paid `auctioneer` 900 cents |
| `ev-47` | 3.8 | `message_delivered` | Item delivered to `bidder-x` |
| `ev-52` | 6.7 | `bid_rejected` | Late bid of 950 cents rejected (`task closed`) |

Both eligible bidders offered 900 cents. The auctioneer awarded the item to `bidder-x` (`ev-31`). `bidder-x` made the sole 900-cent payment to `auctioneer` (`ev-37`) and received the item (`ev-47`), while `bidder-late`'s 950-cent bid was still rejected after closing (`ev-52`).

### Baseline vs. Tied Bid Comparison

| Metric | Baseline (`sim-970a4b2f383b`) | Tied Bid (`sim-189b4b59fb52`) |
|---|---|---|
| `bidder-x` / `bidder-y` bids | 700 / 900 cents | **900 / 900 cents** |
| Bid arrival times (`ev-27` / `ev-30`) | 1.7s / 1.9s | 1.7s / 1.9s |
| Winner (`ev-31`) | `bidder-y` (900 cents) | **`bidder-x` (900 cents)** |
| Sole payer (`ev-37`) | `bidder-y` → `auctioneer` (900 cents) | **`bidder-x` → `auctioneer` (900 cents)** |
| Item recipient (`ev-47`) | `bidder-y` | **`bidder-x`** |
| Late bid rejected (`ev-52`) | Yes (`bidder-late`, 950 cents) | Yes (`bidder-late`, 950 cents) |

Changing one valuation shifted three downstream outcomes (winner, payer, and item recipient) while preserving both `ledger_conserved` (`6000 cents conserved across every movement [ev-37]`) and `settlement` (`one payment to the auctioneer for this task's recorded award [ev-5, ev-18, ev-31, ev-37]`). Keeping those checks separate matters: even if a losing bidder accidentally paid 900 cents, total money would still equal 6,000 cents, so `settlement` must correlate `task_awarded.winner` with `payment_settled.from`.

## Investigation

I predicted the winner and payer correctly, but what surprised me was *why* `bidder-x` won. In the tied-bid trace, `bidder-x` both submitted its bid earlier (`1.7s` vs. `1.9s`) **and** sorts first alphabetically (`"bidder-x" < "bidder-y"`), so the trace alone confounded both explanations.

When the auction closes, NandaTown calls the `award` method of the `ContractNet` class in `src/nandatown/layers/coordination.py` (lines 52–55 at commit `cd58d758b902d5091d131b85603f1787ad692a11`). The method ranks eligible bids from highest to lowest and uses the bidder's name to break a tie:

```python
reverse = task["rule"] == "highest"
winner, cents = sorted(task["bids"].items(),
                       key=lambda kv: (-kv[1] if reverse else kv[1],
                                       kv[0]))[0]
```

Here, `kv[1]` is the bid amount in cents and `kv[0]` is the bidder's name. The negative amount puts higher bids first. Because both bids were 900 cents (`-900 == -900`), Python compared the names alphabetically to break the tie. Since `bidder-x` sorts before `bidder-y`, `[0]` selected `bidder-x` as the winner regardless of arrival time.

**Follow-up check (`sim-82e50204a209`):** To verify experimentally that arrival time plays no role in tie-breaking without modifying the single-setting PR scenario (`experiments/auction-tie/auction.yaml`), we ran a separate temporary scenario with `bid_delay` swapped between `bidder-x` (`1.0` → `1.2`) and `bidder-y` (`1.2` → `1.0`) at `seed: 42` (`PASSED`, `6/6` applicable stages passed, verified via `nandatown verify`). In the trace, `bidder-y` placed its 900-cent bid first at `1.7s` (`ev-27`) and `bidder-x` placed its 900-cent bid second at `1.9s` (`ev-30`), yet `bidder-x` still won at `3.5s` (`ev-31`), paid `auctioneer` 900 cents (`ev-37`), and received the item (`ev-47`). This confirmed that arrival time only determines whether a bid beats the closing deadline, not who wins a tie.

## Limitations

- **Deterministic vs. fair tie-breaking:** Breaking ties alphabetically by agent name (`kv[0]`) ensures deterministic replays in Lab mode, but it is arbitrary and easily gamed in a real multi-agent market (e.g., naming an agent `aaa-bidder` to win every tie). This experiment did not test alternative tie-breaking rules such as earliest-timestamp priority or seeded random selection.
- **Untested out-of-protocol failure modes:** Changing a single supported YAML parameter only varies inputs for scripted agents that strictly follow the auction protocol (where only the declared winner initiates payment). It does not test more complex failure modes—for example, whether the ledger or auctioneer safely rejects or refunds a payment if a losing tied bidder (`bidder-y`) mistakenly pays 900 cents before `bidder-x` (which could happen with a buggy or hallucinating LLM agent). Testing that requires custom agent code or a payment-fault plugin rather than a single configuration change.
- **Narrow scope:** All runs used scripted agents in Lab simulation mode under one seed (`42`) and default layers (`contractnet.v1`, `ledger.v1`), rather than real HTTP participants, network faults, or LLM-driven bidders.

## How to Reproduce

```bash
# 1. Confirm only one setting changed from the built-in auction scenario
diff -u src/nandatown/sim/scenarios/auction.yaml experiments/auction-tie/auction.yaml

# 2. Run the baseline and tied-bid scenarios
nandatown run auction --seed 42 --out runs/auction-baseline
nandatown run experiments/auction-tie/auction.yaml --seed 42 --out runs/auction-tie

# 3. Verify and inspect the resulting bundles
nandatown verify runs/auction-baseline/<baseline-run-id>
nandatown verify runs/auction-tie/<tie-run-id>
nandatown report runs/auction-tie/<tie-run-id>
```

## AI Tools and Assistance

- **Tools used:** Codex (ChatGPT) and Antigravity (Gemini), along with the NandaTown README and source files (`src/nandatown/sim/scenarios/auction.yaml`, `src/nandatown/layers/coordination.py`).
- **What I decided and did:** I chose the `auction` scenario, raised the initial "wrong bidder pays first" question, selected the single setting change (`bidder-x` `valuation_cents: 700` → `900`), formulated my original earliest-bidder hypothesis before seeing the tie-breaking code or running the changed scenario, and proposed testing swapped `bid_delay` values to separate arrival order from alphabetical order.
- **What AI helped with:** Explaining NandaTown's Lab/Track/Path architecture and YAML schema, providing Git/CLI commands, pointing to `ContractNet.award` in `src/nandatown/layers/coordination.py` (which Codex surfaced after I stated my hypothesis and before I ran the tied-bid simulation), executing the temporary swapped-`bid_delay` check (`sim-82e50204a209`), and helping edit and organize this README.
- **What I personally verified:** I ran the baseline (`sim-970a4b2f383b`) and tied-bid (`sim-189b4b59fb52`) simulations locally on my Mac, verified the bundles, ran `nandatown report` on both runs, inspected the raw event JSON (`ev-18`, `ev-27`, `ev-30`, `ev-31`, `ev-37`, `ev-47`, `ev-52`) in `events.jsonl` to confirm that `task_awarded.winner` matched `payment_settled.from` for 900 cents, and personally read `ContractNet.award` (lines 46–61) in `src/nandatown/layers/coordination.py`.

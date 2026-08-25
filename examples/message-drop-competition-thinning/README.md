# Message Drop Experiment — NANDA Town

## Part A — Scenario: `marketplace`

The marketplace scenario runs 50 buyers and 50 sellers over 10 rounds each.
Buyers send price offers to randomly selected sellers; sellers accept or reject
based on a minimum price threshold and whether the product is still available.
Each (seller, product) pair is single-unit, first-come-first-served.

Baseline results (seed 42, 100 agents, 10,000 ticks):

| Metric | Value |
|---|---|
| deal_rate | 0.532 |
| delivery_rate | 1.000 |
| dropped_count | 0 |
| message_count | 2000 |
| Validators | ALL PASS |

## Part B — Experiment: `failures.message_drop: 0.05`

**Why I chose this:** Message drop simulates unreliable communication —
messages that never arrive, with no notification to the sender. I chose it
because it isolates a single infrastructure failure mode with a clean on/off
mechanism.

**Hypothesis:** Dropping 5% of messages would reduce both deal count and
deal rate, since buyers would have fewer successful negotiations.

**Results:**

| Metric | Baseline | Drop 5% |
|---|---|---|
| deal_rate | 0.532 | 0.599 |
| delivery_rate | 1.000 | 0.941 |
| dropped_count | 0 | 35 |
| message_count | 2000 | 1151 |
| Validators | ALL PASS | FAIL — 15 unanswered |

**The hypothesis was half wrong.** Deal count fell sharply (266 → 161 sales)
but deal rate rose (+6.65pp). These move in opposite directions for entirely
separate reasons.

## Investigation

Getting to a complete explanation required many rounds of analysis, each
closing a gap left by the previous one.

**Step 1 — Why does deal rate rise when deals are falling?**

Initial hypothesis: drops remove sends and deals proportionally, leaving
the rate flat. Wrong — the actual rate rose, not stayed flat.

**Step 2 — Identifying the mechanism**

Traced every dropped message to its downstream effect. Key finding: buyers
have no timeout or retry logic. One dropped message — whether the buyer's
outgoing bid or the seller's reply — freezes that buyer permanently for the
rest of the simulation. They never send again.

**Step 3 — Why does freezing push deal rate up?**

The marketplace uses first-come-first-served inventory: each (seller, product)
pair sells to whoever bids first. When a buyer freezes, their future bids
never arrive. In some cases, those bids would have beaten a competing buyer
who is still active. That competing buyer now wins a listing they would have
lost — converting a rejection into a sale.

**Step 4 — Exact quantification (verified transaction by transaction)**

Full transition table across all 500 baseline buyer-product pairs:

| Category | Count |
|---|---|
| Still sold (same outcome) | 141 |
| Still rejected (same outcome) | 108 |
| Flipped reject → sold | 20 |
| Flipped sold → reject | 0 |
| Unresolved — was a sale | 125 |
| Unresolved — was a rejection | 106 |
| **Total** | **500** |

The rate arithmetic breaks into two steps:

- Removing 231 unresolved pairs drops rate from 53.2% → 52.4% (those pairs
  had a 54.1% sold-share, above the population average, so their removal
  pulls the rate marginally down)
- Applying the 20 reject→sold flips raises rate from 52.4% → 59.9% (+7.43pp)
- Net: +6.65pp

**Step 5 — Why do flips only go one direction?**

Every flip happens because a frozen buyer would have won a listing. The buyer
who inherits it was previously losing to them. So every flip converts a
rejection into a sale — never the reverse. Zero sold→reject flips exist
by construction.

**Step 6 — Confirmed with 20% drop rate**

Running at `message_drop: 0.20` confirmed the pattern holds: deal count
collapses further, deal rate rises further, validators fail with more
unanswered buyers.

## What this means

Message drops don't just remove transactions — they remove buyers from all
future auctions they would have entered. In a first-come-first-served market,
this disproportionately converts contested-loser rejections into uncontested
wins, pushing the visible deal rate up even as the market shrinks dramatically.

A monitoring dashboard showing only deal rate would report the market as
healthier than baseline. The real signals are deal count (down 40%),
delivery rate (down 5.9pp), and the validator failure (15 buyers permanently
unanswered).

## What I'd investigate next

Whether a retry mechanism in the buyer agent would change the dynamic — the
framework has a `ctx.schedule` hook for timeouts that `BuyerAgent` never uses.
Adding retries would likely recover deal count but might change the competition
dynamics in unpredictable ways.

## AI assistance

I used Claude (Anthropic) throughout this investigation. The experiment
design, hypothesis, and all runs were mine. When the results were surprising
— deal rate rising while deal count fell — I challenged Claude repeatedly to
produce a clean, data-backed explanation, rejecting every answer that
contained speculation, "roughly," or unverified gaps. This took many rounds
of manually writing and running analysis scripts in my terminal, catching
and rejecting multiple wrong explanations along the way. Once the mechanism
was partially clear, I switched to Claude Code to run an autonomous
multi-step investigation, which produced the full 500-pair transaction
table and closed every remaining gap. The final explanation is entirely
grounded in trace data and simulator source code, verified against my own
outputs throughout.

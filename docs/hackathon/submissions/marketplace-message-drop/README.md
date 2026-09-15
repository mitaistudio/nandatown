# Marketplace under a 5 percent message drop

A one setting failure injection experiment on the built in `marketplace`
scenario. The only behavioral change is `failures.message_drop`, raised from
0.0 to 0.05. Everything here can be reproduced from this folder; see the
Reproduce section at the bottom.

## The market mechanism we observed first

Before changing anything I ran the baseline once and read the agent code in
`packages/nest-core/nest_core/scenarios_builtin/marketplace.py` to understand
what kind of market this actually is.

Fifty buyers and fifty sellers each start with 1000 credits. Trade is purely
bilateral. In every round, each buyer looks up sellers in the registry, picks
one at random, and offers a random price between 10 and 100 for the current
product label; the first round always offers exactly 50. The seller accepts
when the offer clears its own private minimum price, which ranges from 10 to
55 depending on the seller, and when it has not already sold that product
label to someone else. Acceptance sends back `sold`, refusal sends back
`reject`, the buyer pays on `sold`, files a trust report either way, and moves
on to the next round, up to ten rounds.

Two properties of this mechanism stood out from that reading, and both were
confirmed in the baseline trace.

**First, the same product trades at many different prices at the same time.**
There is no order book, no posted price, and no information that ever crosses
from one buyer and seller pair to another. Each pair negotiates in complete
isolation, and the offer itself is a private random draw. The consequence is
visible in the seed 42 baseline trace, where each product label sells in a
single round across many sellers at once:

| product | sales | mean price | std dev | min | max |
|---|---|---|---|---|---|
| product-0 | 27 | 50.0 | 0.0 | 50 | 50 |
| product-1 | 25 | 68.1 | 24.4 | 31 | 99 |
| product-2 | 24 | 60.9 | 24.7 | 17 | 99 |
| product-3 | 26 | 56.0 | 22.8 | 19 | 99 |
| product-4 | 30 | 64.8 | 21.5 | 13 | 99 |
| product-5 | 21 | 66.2 | 21.1 | 31 | 96 |
| product-6 | 30 | 61.6 | 24.5 | 14 | 98 |
| product-7 | 27 | 64.4 | 22.2 | 25 | 99 |
| product-8 | 28 | 66.9 | 23.3 | 16 | 100 |
| product-9 | 28 | 68.3 | 19.5 | 39 | 96 |

The identical good clears at 13 credits and at 99 credits in the same round.
The one exception proves the rule: product-0 shows zero dispersion only
because the first round price is hardcoded to 50 in the agent code. In
economic terms the law of one price fails completely, and it fails by
construction: this marketplace has no price discovery mechanism at all. We
treated this as the failing behavior worth probing.

**Second, a buyer that loses one message is dead forever.** A buyer only
advances to its next round when a reply actually arrives. Completing ten
rounds therefore requires roughly twenty consecutive successful deliveries:
ten buy requests traveling to sellers, and ten replies traveling back. Nothing
retries and nothing times out. Lose any single leg and that buyer waits
silently for the rest of the simulation.

Two smaller findings from the same code reading, recorded for honesty. The
setting `task.config.catalog_size: 200` that ships in the scenario YAML is
read by no code anywhere; only `task.config.rounds` is actually used, so we
left `catalog_size` untouched and did not build any claim on it. And the trust
layer records evidence but gates nothing here: buyers file reports about
sellers, while the only trust check in the code is sellers screening buyers,
about whom nobody ever files a report.

## What I changed and why

The baseline is the unmodified `scenarios/marketplace.yaml`. The variant,
`scenarios/marketplace_drop05.yaml`, is identical except that
`failures.message_drop` rises from 0.0 to 0.05, which makes every message
delivery fail independently with probability five percent. The file also
carries its own name and trace path so the baseline file stays untouched, but
the drop rate is the only setting that changes behavior.

I chose this setting because it strikes exactly the second weakness above.
If a buyer's survival requires twenty deliveries in a row, then a five
percent loss rate should not subtract five percent from outcomes. It should
compound: each round survives with probability 0.95 times 0.95, which is
0.9025, and ten rounds survive with probability 0.9025 to the tenth power,
which is about 0.36. The damage should therefore be an order of magnitude
larger than the loss rate suggests.

## Hypotheses, written down before running

**H1, robustness.** About 64 percent of buyers stall permanently. Expected
buy requests fall from 500 to about 330, and total messages from 2000 to
about 1250. The transport level metric `delivery_rate` still reads a healthy
0.95, and the per transaction metric `deal_rate` stays roughly flat, with the
direction genuinely ambiguous, because stalled buyers also stop competing for
products. The `marketplace_all_responded` validator fails, but it should count
only the buy requests that were dropped, missing the buyers whose replies
were dropped.

**H2, price formation, a preregistered null.** The price dispersion measured
above should not move at all. Dropping messages removes participants from the
market, but prices here are private random draws; there is no price
information traveling between pairs for the network to destroy. If dispersion
stays unchanged under failure, the pricing anomaly is structural to the
mechanism, not an artifact of network conditions.

## Results: 30 paired seeds, mean ± 95 percent confidence interval

Both configurations ran on the same 30 seeds, namely 42 and 1 through 29.
Full per run data is in `results.json`; the table is produced by
`experiment.py`.

| metric | baseline | drop05 | paired difference |
|---|---|---|---|
| buy requests | 500.00 ± 0.00 | 323.93 ± 10.73 | −176.07 ± 10.73 |
| sales | 265.07 ± 2.97 | 184.07 ± 6.02 | −81.00 ± 6.87 |
| rejects | 234.93 ± 2.97 | 123.20 ± 6.00 | −111.73 ± 5.37 |
| unanswered requests | 0.00 | 16.67 ± 1.14 | +16.67 ± 1.14 |
| messages | 2000.00 ± 0.00 | 1229.67 ± 45.83 | −770.33 ± 45.83 |
| dropped messages | 0.00 | 32.73 ± 1.71 | +32.73 ± 1.71 |
| stalled buyers, of 50 | 0.00 | 32.73 ± 1.71 | +32.73 ± 1.71 |
| mean rounds completed, of 10 | 10.00 | 5.82 ± 0.25 | −4.18 ± 0.25 |
| deal_rate | 0.53 ± 0.01 | 0.57 ± 0.01 | +0.04 ± 0.01 |
| delivery_rate | 1.00 | 0.95 ± 0.00 | −0.05 ± 0.00 |
| accepted price mean, products 1 to 9 | 65.17 ± 0.49 | 64.93 ± 0.75 | −0.24 ± 0.51 |
| accepted price std dev, products 1 to 9 | 21.97 ± 0.24 | 21.99 ± 0.38 | +0.02 ± 0.30 |

H1 was confirmed on every count. 65 percent of buyers stalled against a
prediction of 64; on average 17.3 of 50 buyers finished all ten rounds
against a predicted 17.9. All three validators pass in 30 of 30 baseline
seeds. Under drop, `marketplace_all_responded` fails in 30 of 30 seeds, while
the other two validators still pass; at seed 42 it reports exactly
"15 unanswered buy requests".

H2's null also held. Both price rows show paired differences whose intervals
straddle zero, and the per run dispersion ranges of the two conditions
overlap almost completely. Network failure moved every volume number and no
price number. The pricing failure of this marketplace is structural.

## What surprised us, and how each surprise was investigated

**The market's own success metric improved while the market collapsed.**
`deal_rate`, the fraction of buy requests that end in a sale, rose from 0.53
to 0.57, and it rose in every single one of the 30 seed pairs. To find out
why, I joined every `reject` in the seed 42 traces back to the buy offer that
caused it, which splits rejections into two causes. Rejections because the
offer was below the seller's minimum price stayed essentially flat, 21.8
percent of buys at baseline and 20.1 percent under drop, as expected for
independent random offers. Rejections because the seller had already sold
that product fell from 25.0 percent to 17.8 percent. The explanation is
contention relief: dead buyers stop competing for the same product labels, so
the surviving buyers succeed more often. A per transaction success rate can
improve precisely because participants are dying.

**Every dropped message killed exactly one buyer.** In all 60 runs, the
number of dropped messages equals the number of stalled buyers, exactly and
without exception; this can be checked per run in `results.json`. The reason
follows from the mechanism: a lost buy or a lost reply each kills the one
buyer waiting on it, and a dead buyer never sends or receives anything again,
so it can never be involved in a second drop. In a protocol with no retry,
the transport's drop counter is literally a death counter.

**The failing validator sees less than half of the damage.** At seed 42 the
drop run has 35 stalled buyers. Classifying each one against the drop events
in the trace: 15 stalled because their own buy request was dropped, and 20
stalled because the seller's reply was dropped on the way back. The validator
reported exactly 15 unanswered requests, matching the first group and
completely missing the second, because it works by pairing buy send events
with response send events, and a dropped reply was still sent. It detects 15
of 35 stalls, about 43 percent. A validator can correctly turn red while
badly underestimating how much is broken.

## Limits

All agents are tier 1 state machines on the zero latency in memory transport,
so virtual time stays at zero and a round is the meaningful unit of
simultaneity. Everything runs in a single process. The findings characterize
this reference mechanism, not any real market. The repo's own documentation
warns that validators are regression signals rather than proofs, and this
experiment is a worked, quantified example of that gap.

## Reproduce

```bash
uv sync

# full experiment, 2 conditions x 30 seeds, about 90 seconds
uv run python docs/hackathon/submissions/marketplace-message-drop/experiment.py

# or a single standard run of the variant
uv run nest run scenarios/marketplace_drop05.yaml
```

Runs are deterministic. Your seed 42 traces should hash to
`54c0870fbf7c2700...` for baseline and `29015428ffaaa4cb...` for drop05, with
full sha256 values in `results.json`. The same two traces ship in this folder
as `trace_seed42_baseline.jsonl.gz` and `trace_seed42_drop05.jsonl.gz`,
gzipped with mtime set to zero so the archives are byte reproducible.

## Tools and help

Built with Claude Code from Anthropic. It explored the codebase with me,
explained the simulator and validator internals against the actual source,
drafted `experiment.py` and the analyses, and ran the simulations under my
direction. The experimental choices came out of an iterative dialogue: I
questioned how the market mechanism works, which surfaced the varying price
observation and the unused `catalog_size` setting, then we preregistered the
predictions and demanded trace level evidence for every surprise. I ran the
experiment and inspected the outputs myself. No other tutorials, templates,
libraries beyond the repo's own stack, or human help.

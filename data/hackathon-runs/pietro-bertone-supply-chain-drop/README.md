# Supply chain under message loss: one knob, one prediction

## The change

One line, in `failures`:

message_drop: 0.0   ->   0.25

Everything else in `my_supply_chain.yaml` is the bundled `supply_chain`
scenario, unchanged: seed 42, 4 agents, 5 rounds of 3 items.

## Why this setting

`supply_chain` is a 4-stage chain (supplier, manufacturer, distributor,
retailer). The baseline shows 15 items and 60 messages, four per item, one per hop. That structure makes per-message loss compound in a way I could predict numerically before running anything, which is not true of `rounds` or `items_per_round`, where more of the same thing happens.

## Hypothesis, written before the run

An item completes only if all four of its hop messages survive. At p = 0.25 that is 0.75^4 = 0.316, so roughly 4.7 of 15 items should complete.

I also predicted total messages would fall well below 60 rather than staying at 60 with a quarter lost, because an agent that never receives an order never sends one.

## Result

Baseline, seed 42, p = 0.0:

```
send 60   receive 60   dropped 0
supplier 15/15  manufacturer 15/15  distributor 15/15  retailer 15/15
PASS supply_chain_pipeline - all hops present
PASS supply_chain_no_lost  - 15/15 materials delivered
```

Same seed, p = 0.25:

```
send 29   receive 17   dropped 12
supplier    sent 15  recv 3
manufacturer sent 6  recv 6
distributor  sent 5  recv 5
retailer     sent 3  recv 3
PASS supply_chain_pipeline - all hops present
FAIL supply_chain_no_lost  - 12 of 15 materials not delivered
     (round 1: 2 of 3; round 2: 1 of 3; rounds 3-5: 3 of 3)
```

The second prediction held. Total messages fell from 60 to 29, so the system did not lose a quarter of its work; it stopped generating most of it. Sends decline monotonically down the chain.

The first prediction was close but low: 3 delivered against a predicted 4.7.
With 15 items at p_complete = 0.316 the standard deviation is about 1.8, so a single run of 3 sits inside normal variation.

Two things the validators make visible that the summary does not:
`supply_chain_pipeline` still passes, so the chain's structure survives while its throughput collapses. And the losses cluster by round: 1 item delivered in round 1, 2 in round 2, none at all in rounds 3, 4 and 5.

## What surprised me, and what I did about it

At seed 42 the first hop lost 9 of 15 messages. That is a 60 percent realized loss rate against a nominal 25 percent drop probability, roughly three standard deviations high. I could not tell whether that was an unlucky draw or whether the drop probability was not being applied as documented.

I tested it by re-running the identical scenario at two other seeds, chosen before I saw any results, in a throwaway file so the submitted scenario keeps seed 42:

| seed | sends | received | dropped | delivered |
| ---- | ----- | -------- | ------- | --------- |
| 42   | 29    | 17       | 12      | 3 of 15   |
| 25   | 43    | 31       | 12      | 3 of 15   |
| 26   | 29    | 17       | 12      | 3 of 15   |

The per-hop pattern differs in every run. Seed 42 lost 9 messages on the first hop; seed 25 spread its losses evenly down the chain; seed 26 lost 7 then 5. So the randomness clearly changed between runs. The totals did not: exactly 12 drops and exactly 3 delivered items, three times.

Twelve drops and twelve undelivered items match by construction, since a
dropped message halts that item and so each failed item can absorb only one drop. That makes the constant 12 and the constant 3 the same observation.

Under independent per-message dropping I would expect the total to move between runs, particularly between the 29-send and 43-send runs. It did not. The repo README states that the simulator derives per-agent RNGs and a separate failure-injection RNG. One candidate explanation is that the scenario `seed` field reseeds agent behavior but not the failure-injection RNG, which would leave the drop decision sequence fixed across my three runs.

I am putting that forward as a hypothesis. Testing it
properly means reading the raw JSONL to check whether the same item indices fail in each run, and sweeping `message_drop` itself rather than the seed. I ran out of time before the submission deadline to do either.

## Honest limits of this write-up

Three runs is a small sample. The per-hop attribution above is inferred from per-agent send and receive counts, not parsed out of the raw trace. And`duration` reads 0.0 ticks in every run because the bundled `in_memory` transport delivers with zero latency, so nothing here says anything about timing.

## Tools and help

Claude (Opus) for orientation in an unfamiliar repo, for reviewing my
reasoning, and for terminal help. 
Every command was run on my own machine and every number above is from my own output.


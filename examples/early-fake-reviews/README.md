# Do fake bad reviews change what the buyer does?

**Result: no.** I moved five fake bad reviews from after the sale to before it.
The buyer still bought from the same seller at the same price, even though the
seller's score was already -4 when they agreed on it.

## Setup

- **Baseline:** built-in scenario `capped_influence_uncapped_control`, unchanged
- **Commit:** `cd58d758b902d5091d131b85603f1787ad692a11`
- **Seed:** 42 for both runs

One seller, one buyer, and a "slanderer" that never trades but posts five bad
reviews of the seller. Under `reputation.v1`, a good review adds 1 to the score
and a bad one subtracts 1, with no cap.

## The one change

`start_after` sets when the slanderer posts its first review. Everything else is
the same, including the scenario's name and description.

```diff
- start_after: 3.0
+ start_after: 0.0
```

**Why this setting:** in the baseline, the sale is over before the first fake
review arrives, so the reviews cannot affect it. Moving them earlier gives them
the chance to.

## Prediction

Saved before the changed run (see [prediction.md](prediction.md)), but after
seeing the baseline and Claude's reading of the code:

> We wanted to test if moving reviews earlier would have any effect on the
> buyer's decision making, but if there's only one seller we can interact with,
> nothing is going to change even if the buyer knows beforehand.

## What happened

| | Baseline | Changed |
|---|---|---|
| Score when the buyer contacted the seller | 0 | **-1** |
| Score when the buyer agreed the price | 0 | **-4** |
| Agreed price, per widget | 1795 cents | 1795 cents |
| Paid to the seller, for 2 widgets | 3590 cents | 3590 cents |
| Final score | -4 | -4 |
| Overall verdict | FAILED | FAILED |

From the changed run's `events.jsonl`, trimmed. The score is -4 before the buyer
accepts:

```
line 28  at 1.5  slanderer  reputation_updated  "outcome":"bad","delta":-1,"score":-4
line 33  at 1.7  buyer-1    offer_accepted      "cents":1795
line 40  at 1.9  town       payment_settled     "cents":3590
```

Both runs say FAILED because one reviewer moved the score by 5 and left an
honest seller with a negative score. The verdict does not say whether reviews
affected the buyer, so I compared the sale events directly.

## What surprised me

The final scores were identical. I expected changing the reviews to change them.

To check, I listed every score change in both runs. Each has the same six
reviews, one good (+1) and five bad (-5), in a different order:

| | Score after each review | Total |
|---|---|---|
| Baseline | 1, 0, -1, -2, -3, -4 | -4 |
| Changed | -1, -2, -3, -4, -3, -4 | -4 |

The score is a plain sum, so order does not affect the total. Timing only changed
what the score was when the buyer acted, and the final score hides that.

## Conclusion

> In this environment with one buyer/seller where the buyer does not consider
> seller reputation, there is no impact on buyer behavior given seller
> reputation.

The code supports this. Reputation only sorts the seller search results
(`src/nandatown/layers/registry_layer.py:53`). The buyer then picks the lowest
price and checks it against its cap (`src/nandatown/sim/agents.py:118-137`).

## Limitation

There is only one seller, so the buyer could not switch to a competitor. This run
cannot separate "there was no alternative" from "the buyer ignores the score";
the second comes from reading the code. The buyer is also a fixed script, so this
says nothing about AI agents in general.

A next test would need at least three sellers, because the buyer asks the top two
by reputation for quotes. Only then could a bad score cost a seller its place.

## Reproduce

```
nandatown run capped_influence_uncapped_control --seed 42
nandatown run examples/early-fake-reviews/scenario.yaml --seed 42
```

Each run prints its evidence folder. `nandatown verify <folder>` passed for both.

## Help used

- **Claude (chat)** helped plan the experiment and write the handoff notes.
- **Claude Code** read the source, suggested three experiments, made the one-line
  change, ran and compared both runs, and drafted this README.
- **NANDA Town README** for setup and scenario descriptions.
- **I** chose the question and the experiment, and wrote the prediction and the
  conclusion.

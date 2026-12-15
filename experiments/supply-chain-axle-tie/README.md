# Supply chain: how contract-net breaks a tied bid

**Scenario:** `supply_chain` (Lab), NANDA Town commit `cd58d75`
**One change:** `axle-2` `price_cents` 450 → 500, so both axle suppliers bid 500¢.
Everything else is unchanged (seed 42, wheel prices, faults, delays).

## Why this setting
In the baseline, the maker awards each part to the lowest bid. I wanted to see what
happens when two suppliers offer exactly the same price: how does the maker decide?

## Hypothesis (written before running)
The maker would be indifferent between the tied suppliers and pick one at random,
so different seeds could produce different winners.

## Evidence

| | Baseline (`sim-4877078aeb57`) | Tie (`sim-c74f0dd168ed`) |
|---|---|---|
| Axle bids | axle-1 500, axle-2 450 | axle-1 500, axle-2 500 |
| Axle winner | axle-2 (450¢) | **axle-1** (500¢) |
| Wheel winner | wheel-1 (300¢) | wheel-1 (300¢) |
| Maker's parts cost | 750¢ | 800¢ (+6.7%) |
| Cart assembled / customer paid | t=3.3 / t=3.4 | t=3.3 / t=3.4 |
| Checks | all 5 passed | all 5 passed |

Tie run, `events.jsonl` line 43:
`"winner":"axle-1","cents":500,"rule":"lowest","bids":{"axle-1":500,"axle-2":500}`

+6.7% = 50¢ more on 750¢ total parts spend.
Privacy was "not tested" in both runs.

## Investigation
To test whether the tie is random, I reran the tied scenario with seeds 1, 7, 13, 99
and 123. axle-1 won in all 6 runs (including seed 42).

The cause is in `src/nandatown/layers/coordination.py:53-55`: bids are sorted by
`(price, supplier name)`, so on a tie the alphabetically first name always wins.
My hypothesis was wrong. The tie-break is deterministic as it sorts suppliers alphabetically and axle-2 loses every tie
because of its name.

No validator flags this. 
Six seeds can't prove there is no randomness. So, I read the code to confirm the way winner is chosen.

## Reproduce
    nandatown run supply_chain
    nandatown run experiments/supply-chain-axle-tie/supply_chain_axle_tie.yaml
    for s in 1 7 13 99 123; do
      nandatown run experiments/supply-chain-axle-tie/supply_chain_axle_tie.yaml --seed $s
    done
    grep task_awarded runs/<run-id>/events.jsonl

## Tools and help
Claude Code (Claude Opus 5.5) explained the codebase. It also located the tie-break code
and helped draft this README. I chose the scenario, the tie idea and the hypothesis,
edited the YAML, ran every command, and checked line 43 and the sorting code myself.

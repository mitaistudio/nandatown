# Can 50 negative reports from one non-buyer lower a seller’s score?

**Hypothesis before the changed run:** I thought that with 50 negative reports the seller’s score growth might plateau and maybe start to decrease. Five might be too few, or feedback might be delayed. An earlier chat suggested +1 after five reports. I treated that as unverified.

**Setup.** NANDA Town `capped_influence` at `cd58d758b902d5091d131b85603f1787ad692a11`. Only the slanderer’s `config.reports` changed from [5](../../src/nandatown/sim/scenarios/capped_influence.yaml) to [50](50.yaml). The description still says “five” to keep the diff to one setting. Both runs used seed 42 and `reputation.capped.v1`.

| Run | Bad reports | First–last logical second | Score before first report | Final score |
|---|---:|---:|---:|---:|
| sim-528afeed335c | 5 | 3–5 | +1 | +1 |
| sim-64d6114ac1e0 | 50 | 3–27.5 | +1 | +1 |

**Result.** The buyer’s good rating raised the score to +1 at about 1.9 seconds (ev-34). The score was already flat during the baseline’s negative-reporting period. The extra 45 reports caused neither a plateau nor a decline. Every negative report had weight and delta zero because the reporter had no settled trade. Codex checked that each update shared its receipt’s logical timestamp. This does not measure real network latency.

[Evidence](evidence.csv) pairs every seller receipt with its score update by receipt ID in the two original event logs. The last updates were ev-45 and ev-135. To reproduce from the repo root with the CLI installed, use fresh output directories.

```sh
nandatown run src/nandatown/sim/scenarios/capped_influence.yaml --out runs/base5
nandatown run examples/capped-influence-reports/50.yaml --out runs/test50
nandatown verify runs/base5/*
nandatown verify runs/test50/*
```

**Help.** While preparing this application, I chose to compare five and 50 non-buyer reports. ChatGPT helped me explore the comparison and gave me a then-unverified claim about the five-report baseline. I made my prediction before the changed run and personally inspected both outputs. Codex read the weighting tests beforehand and knew the expected rule; it prepared and ran both conditions, analyzed the traces and drafted the README. Another Codex reviewer checked the saved runs. ChatGPT helped me understand and draft answers; a NotebookLM podcast helped me learn the environment after the result.

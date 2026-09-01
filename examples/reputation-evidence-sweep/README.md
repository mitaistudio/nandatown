# Reputation evidence sweep

How many trade rounds does the reputation scenario need before its observer
reliably identifies the four malicious agents?

## Experiment

I chose `task.config.rounds` to test how much evidence the observer needs to
identify malicious agents. It changes the number of interactions the observer
can learn from while keeping the agents and their behavior fixed. I changed it
from 5 to 15 and swept 2, 3, 5, 8, 10, 15 and 20 rounds across 100 seeds each.

The scenario has 16 honest traders, 4 malicious traders and 1 observer. Honest
traders report each completed trade. The observer adds 1 for a good report,
subtracts 2 for a bad report and broadcasts a warning when an agent's score
reaches -3. Malicious traders cheat half the time but never submit reports.

I expected five rounds to leave the observer with too little evidence to catch
all four malicious agents. More rounds should improve detection, but the
scoring rule should still let some malicious agents offset bad reports with
good deliveries.

Before running the sweep, I calculated the expected detection rate from the
scoring rule. An honest trader chooses one of 19 peers each round, and a report
about a malicious peer moves that peer's score by either +1 or -2. The model
computes the probability that this score reaches -3 at any point.

## Results

![Detection results across 2 to 20 rounds](detection_curve.png)

The measurements followed the prediction closely.

| Rounds | Measured agents warned | Predicted | Measured chance of warning all 4 | Predicted | Validator pass rate |
|------:|------------------------:|----------:|---------------------------------:|----------:|--------------------:|
| 2     | 0.78 | 0.76 | 0%  | 0.1% | 78% |
| 3     | 1.30 | 1.25 | 1%  | 1.0% | 79% |
| 5     | 2.03 | 2.01 | 7%  | 6.3% | 88% |
| 8     | 2.75 | 2.69 | 20% | 20.5% | 97% |
| 10    | 2.99 | 2.98 | 27% | 30.9% | 95% |
| 15    | 3.42 | 3.42 | 51% | 53.2% | 100% |
| 20    | 3.62 | 3.64 | 69% | 68.8% | 100% |

At five rounds, the observer warned about 2.03 of the four malicious agents on
average and warned about all four in 7% of runs. At fifteen rounds, those
numbers rose to 3.42 and 51%. No honest agent received a warning in any of the
700 runs.

The two committed seed-42 traces show why one before-and-after run is not
enough:

| | 5 rounds | 15 rounds |
|---|---------:|----------:|
| Messages | 620 | 1,740 |
| Good / bad reports about malicious agents | 8 / 10 | 23 / 29 |
| Malicious agents warned | 3 | 3 |
| Trades with an already-warned malicious agent | 2 | 34 |
| `reputation_scoring` | FAIL | PASS |
| `reputation_warnings` | PASS | PASS |

## Findings

The shipped scenario fails its own `reputation_scoring` validator at seed 42.
`malicious-3` cheats once, but the other party is `malicious-1`. Malicious
agents do not submit reports, so the observer never learns about that trade.
Four honest traders also trade with `malicious-3`, but it delivers honestly in
each case and finishes with a score of +4.

Warnings do not change behavior. The observer broadcasts them, but the trader
classes handle only `trade:`, `deliver:` and `cheat:` messages. At seed 42,
honest agents initiate 34 trades with already-warned malicious agents during
the fifteen-round run. The average reaches 39.5 such trades at twenty rounds.

The YAML also selects `trust: score_average`, but `reputation_factory` never
uses the selected plugin. The observer's +1/-2/-3 rule implements the actual
trust logic inside this scenario.

The validators check whether every visible cheat has a bad report and whether
every score at or below -3 produces a warning. They do not check whether all
malicious agents are identified or whether anyone acts on a warning. More
rounds therefore improve detection without fixing the trust mechanism.

## Reproduce

```bash
uv sync
uv run nest run reputation
uv run nest run examples/reputation-evidence-sweep/reputation_rounds15.yaml
uv run python examples/reputation-evidence-sweep/sweep.py --model-only
uv run python examples/reputation-evidence-sweep/sweep.py --seeds 100
uv run --extra harness python examples/reputation-evidence-sweep/plot_results.py
```

Each seed produces the same trace on every run. The committed seed-42 traces
match a fresh run byte for byte.

## AI use

I used Claude Code (Fable 5) to inspect the repository and existing class PRs,
build and run the sweep and draft the first write-up. I then used Codex to
review the source claims, create the chart and edit the final submission. I
chose the experiment, checked the numbers against the traces and made the final
edits.

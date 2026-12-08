# Reputation scenario: does the trust layer catch probabilistic cheaters?

Author: Lara Grosso (github.com/lalini1991)
MIT AI Studio Fall 2026, NANDA Town Step 2 assessment

## Scenario

Built-in `reputation` scenario: 16 honest traders, 4 malicious traders that cheat probabilistically, 1 observer, `score_average` trust plugin, seed 42, no failure injection.

## Setting changed

`task.config.rounds`: 5 (default) to 20. One line, see `reputation-rounds20.yaml`.

## Why this setting

I work on post-deployment monitoring of clinical AI, where the core question is whether a monitoring layer accumulates enough evidence to detect a system that misbehaves only some of the time. The reputation scenario is a small version of that problem. Rounds is the amount of evidence the trust layer gets, so it is the natural knob to test.

## Hypothesis (written before running)

With only 5 rounds, a cheater that cheats probabilistically may happen not to cheat against anyone, or cheat too rarely to be reported. Increasing rounds to 20 should give the trust layer enough evidence to report all four malicious agents, so `reputation_scoring` should pass and warnings should cover all detected cheaters.

## Evidence

Baseline (rounds 5, seed 42):

```
FAIL reputation_scoring - cheaters not reported: {'malicious-3'}
PASS reputation_warnings - 3 warnings issued, 3 needed
```

Bad and good reports received per malicious agent, counted with grep on the trace:

```
malicious-0: 6 bad, 0 good
malicious-1: 8 bad, 2 good
malicious-2: 6 bad, 6 good
malicious-3: 0 bad, 8 good
```

Trace excerpt for malicious-3 in round 1: it delivered honestly to honest-2 and honest-10 and received `report:1:malicious-3:good` from both. It never triggered a bad report in 5 rounds.

After change (rounds 20, seed 42):

```
PASS reputation_scoring - checked 4 cheaters, 20 agents scored
PASS reputation_warnings - 4 warnings issued, 3 needed
```

```
malicious-0: 24 bad, 16 good
malicious-1: 26 bad, 12 good
malicious-2: 14 bad, 24 good
malicious-3: 14 bad, 10 good
```

Message count went from 620 to 2320 and unique agent pairs from 101 to 189. All four cheaters were reported and warned. Hypothesis confirmed.

## What surprised me and how I investigated

The baseline already failed a validator before I changed anything, which I did not expect from a default scenario. I grepped the trace for malicious-3 and for report messages to see whether reports were being lost or simply never generated. They were never generated: malicious-3 behaved honestly in every trade it happened to get in 5 rounds.

To check whether the miss was structural or seed luck, I reran at 5 rounds with seed 7. Result:

```
PASS reputation_scoring - checked 4 cheaters, 20 agents scored
PASS reputation_warnings - 3 warnings issued, 3 needed
```

So with a different seed, detection worked at 5 rounds, but one cheater had not yet fallen to the warning threshold. Detection (any bad report) and sanction (score at or below minus 3) are separate stages and both depend on sample size.

I also noticed `delivery_rate` reports 121 percent in the baseline. That is because broadcasts produce multiple receive events against a single send, so this metric is not meaningful for this scenario.

Files: `reputation-baseline.jsonl`, `reputation-rounds20.jsonl`, `reputation-r5-seed7.jsonl`, `report-baseline.html`, `report-rounds20.html`.

## Tools and help

Claude (Anthropic, chat interface) for planning the experiment, choosing the setting, drafting the hypothesis, suggesting grep commands, and drafting this README from my results. GitHub CLI and uv for setup because my system Python was 3.9. NANDA Town quickstart and README. No other human help. All commands were run by me and all outputs above are from my runs.

## Reproduce

```
pip install "nest-core[plugins]"
nest run ./reputation-rounds20.yaml -o ./traces/reputation-rounds20.jsonl
python -c "
from pathlib import Path
from nest_core.validators import validate_trace
for r in validate_trace(Path('traces/reputation-rounds20.jsonl'), 'reputation'):
    print(('PASS' if r.passed else 'FAIL'), r.name, '-', r.detail)
"
```

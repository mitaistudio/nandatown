# Auction round-budget experiment

## Choice

I chose the built-in `auction` scenario because it combines coordination, repeated
agent-to-agent messaging, and a simple economic constraint: each bidder has a maximum
budget. The baseline has one auctioneer, 19 bidders, and five auction rounds.

I changed exactly one supported setting:

```yaml
task:
  config:
    rounds: 5  # baseline
```

to:

```yaml
task:
  config:
    rounds: 10  # experiment
```

The seed, agents, layers, failure settings, duration, and metrics stayed the same.

## Hypothesis before running

I expected ten rounds to create enough repeat winners that some bidders would exhaust
their budgets. If that happened, I expected to see zero-dollar bids and possibly a
zero-price winner, revealing an edge case that does not appear in the five-round
baseline. I also expected message and bid counts to roughly double.

## Evidence

Both runs used seed 42.

| Measure | Baseline (5 rounds) | Experiment (10 rounds) |
|---|---:|---:|
| Total trace events | 610 | 1,180 |
| Send events | 285 | 570 |
| Bids submitted | 95 | 190 |
| Zero-dollar bids | 0 | 0 |
| Winner notifications | 5 | 10 |
| Zero-price winner notifications | 0 | 0 |

All three auction validators passed in both runs:

- `auction_winner_highest`
- `auction_single_winner`
- `auction_all_notified`

## What surprised me and what I investigated

The activity doubled as expected, but budget exhaustion never appeared. The ten winners
were all different:

| Round | Winner | Price |
|---:|---|---:|
| 1 | bidder-9 | 148 |
| 2 | bidder-12 | 117 |
| 3 | bidder-17 | 127 |
| 4 | bidder-16 | 140 |
| 5 | bidder-4 | 150 |
| 6 | bidder-15 | 154 |
| 7 | bidder-6 | 166 |
| 8 | bidder-8 | 170 |
| 9 | bidder-5 | 184 |
| 10 | bidder-7 | 184 |

I checked the auction implementation to understand why. A bidder's spending increases
only after that bidder wins. Because no bidder won twice, the added rounds distributed
spending instead of concentrating it, and every bidder could still submit a positive
bid. The result does not show that longer auctions can never exhaust budgets; it shows
that ten rounds with seed 42 did not reach that condition.

The validator results also have a limited interpretation. They establish that the
observed highest bidder won, that each item had one winner, and that all bidders were
notified. They do not test whether a zero-price auction should be allowed or whether
the budget mechanism is economically realistic.

## Reproduce

From the repository root:

```bash
pip install "nest-core[plugins]"
nest doctor

nest run auction -o traces/auction_baseline.jsonl
nest run experiments/auction_round_budget/auction_rounds_10.yaml \
  -o traces/auction_rounds_10.jsonl

nest inspect traces/auction_baseline.jsonl
nest inspect traces/auction_rounds_10.jsonl
```

Validate either trace:

```bash
python -c "
from pathlib import Path
from nest_core.validators import validate_trace
for result in validate_trace(Path('traces/auction_rounds_10.jsonl'), 'auction'):
    print(('PASS' if result.passed else 'FAIL'), result.name, '-', result.detail)
"
```

Tier 1 runs are deterministic, so the same seed reproduces the same trace.

## AI and other help

I used ChatGPT Codex to help inspect the NANDA Town documentation and auction source,
review existing course submissions, create a reproducible GitHub Actions run, analyze
the generated traces, and draft this README. The hypothesis and all numerical claims
were checked against the actual workflow artifact and trace files. GitHub Actions was
used as the execution environment.

# Marketplace message loss: a 5% drop caused a 42% traffic decline

## Scenario and choice

I ran the built-in `marketplace` scenario as a baseline, then changed exactly one
supported setting:

```yaml
failures:
  message_drop: 0.05
```

The baseline value was `0.0`. I chose message dropping because a marketplace depends
on reliable buyer-seller communication, and 5% is enough to test resilience without
making the system obviously unusable.

## Hypothesis

Before running the experiment, I expected delivery to fall to roughly 95%, fewer
interactions to complete, and the all-requests-answered validator to fail. I expected
the no-double-sell and price-agreement safety properties to continue passing because
message loss should remove activity rather than create contradictory sales.

Both runs used 100 state-machine agents, seed 42, 10 rounds per buyer, and a maximum of
10,000 ticks.

## Results

| Measure | Baseline | 5% message drop | Change |
|---|---:|---:|---:|
| Message events | 2,000 | 1,151 | -42.5% |
| Sends | 1,000 | 593 | -40.7% |
| Receives | 1,000 | 558 | -44.2% |
| Delivery rate | 100.0% | 94.1% | -5.9 percentage points |
| Buy requests sent | 500 | 304 | -39.2% |
| Sales | 266 | 174 | -34.6% |
| Deal rate | 53.2% | 57.2% | +4.0 percentage points |
| Unique trading pairs | 467 | 286 | -38.8% |

The experiment directly recorded 35 drops: 15 buy requests, 13 `sold` responses, and
7 `reject` responses.

Validator results:

- PASS `marketplace_no_double_sell` - checked 174 sales
- FAIL `marketplace_all_responded` - 15 unanswered buy requests
- PASS `marketplace_price_agreement`

## Investigation

The surprising result was the amplification: 5% loss caused message traffic to fall by
42.5% and sales to fall by 34.6%. A buyer sends its next request only after receiving a
`sold` or `reject` response. If either the request or response is dropped, that buyer
stops progressing and never creates the remaining rounds. One early loss can therefore
remove many later interactions.

The deal rate also rose from 53.2% to 57.2% even as absolute sales fell from 266 to 174.
This is a denominator effect, not an improvement. Stalled buyers generated fewer later
attempts, so requests fell faster than deals. Absolute sales and participation better
represent the damage.

The response validator has a related limitation: it matches sent buy requests with sent
seller responses. A seller response that is sent and then dropped still counts as an
answer, so its 15 unanswered requests capture dropped buys but not every buyer that
failed to receive a response. The delivery-rate metric is needed to see both directions
of message loss. The scenario's `success_rate` is also a compatibility alias for
delivery rate, not marketplace deal success.

## Reproduction

From the repository root:

```bash
uv sync

uv run nest run marketplace \
  -o ./traces/marketplace-baseline.jsonl

uv run nest run \
  examples/marketplace-message-loss-cascade/marketplace-message-drop-05.yaml \
  -o ./traces/marketplace-message-drop-05.jsonl

uv run nest report ./traces/marketplace-baseline.jsonl \
  -o ./marketplace-baseline-report.html

uv run nest report ./traces/marketplace-message-drop-05.jsonl \
  -o ./marketplace-message-drop-05-report.html
```

## What I learned

A per-message failure rate does not imply a proportional reduction in system output.
The agent control flow determines whether failures stay local or cascade. I also learned
to inspect the numerator and denominator behind a rate: the deal rate looked healthier
while both participation and total sales collapsed.

## Use of AI and other help

I used OpenAI Codex to read the assignment and documentation, set up NANDA Town, create
and run the one-variable experiment, inspect trace events, execute validators, calculate
the comparison, investigate the agent and metric implementations, and prepare this PR.
I reviewed the configuration, raw traces, reports, validator output, and conclusions.

# Byzantine Agents Experiment — Marketplace Scenario

## Scenario
`marketplace` — 50 buyers and 50 sellers trading products, state-machine agents (Tier 1), seed 42, 10,000 ticks.

## Setting Changed
`failures.byzantine_agents: 0.0 → 0.1` (10% of agents send garbled payloads)

## Hypothesis
With 10% byzantine agents, I expected `marketplace_price_agreement` to fail (corrupt sellers confirming wrong prices) and possibly `marketplace_no_double_sell` to fail. I expected `marketplace_all_responded` to hold since byzantine agents still respond — just with bad data.

## Results

| Metric | Baseline | 10% Byzantine |
|---|---|---|
| Total events | 2,200 | 1,286 |
| Transactions | 1,000 | 543 (−46%) |
| Completed sales | 266 | 166 (−38%) |

| Validator | Baseline | 10% Byzantine |
|---|---|---|
| `marketplace_no_double_sell` | PASS | PASS |
| `marketplace_all_responded` | PASS | **FAIL** (3 unanswered) |
| `marketplace_price_agreement` | PASS | PASS |

## What Surprised Me
The hypothesis was wrong in both directions. `price_agreement` held — the framework rejected garbled payloads before they completed a transaction, so no bad prices were recorded. But `all_responded` failed, which I expected to hold.

Grepping the JSONL trace revealed exactly 3 sellers (seller-30, seller-35, seller-47) that each received a buy request and sent no reply. The bigger finding was the 46% volume collapse: byzantine sellers were aborting negotiations before a formal buy message was sent, making those failures invisible to the validator but devastating to throughput.

## What I Would Build Next
A seller reputation blacklist agent — a persistent observer that tracks unanswered and aborted negotiations and routes future buyers away from low-trust sellers. The experiment showed byzantine agents cause most damage through silent negotiation drops, not detectable data corruption. A blacklist agent would quarantine bad actors early, preserving throughput better than the existing `trust: score_average` layer, which reacts slowly to selective failures.

## AI Tools Used
Claude Code (claude-sonnet-4-6) was used to run the scenario, inspect traces, write the investigation script, and draft this README.

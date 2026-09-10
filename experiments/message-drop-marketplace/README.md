# Experiment: `failures.message_drop` on the `marketplace` scenario

## Setup

```bash
nest run marketplace                                    # baseline, message_drop: 0.0
nest run experiments/message-drop-marketplace/scenario.yaml  # message_drop: 0.05
```

`scenario.yaml` is `nest scenarios cp marketplace` with exactly one field
changed: `failures.message_drop` from `0.0` to `0.05` (the value the
quickstart itself suggests trying). Everything else — seed 42, 100
agents, 10 rounds, all 12 layers — is untouched.

## Choice and hypothesis

I picked `message_drop` because it's a network-layer failure that should
be orthogonal to the negotiation logic, so I expected a roughly
proportional effect: about 5% of messages lost, so `delivery_rate` around
0.95, `deal_rate` down a little, and the `marketplace_all_responded`
validator starting to fail since some buy requests would go unanswered.

## What happened

| metric | baseline | message_drop=0.05 |
|---|---|---|
| delivery_rate | 1.0000 | 0.9410 |
| deal_rate | 0.5320 | 0.5724 |
| message_count | 2000 | 1151 |
| correlation ids | 1000 | 593 |
| dropped_count | 0 | 35 |
| `marketplace_all_responded` | PASS | FAIL (15 unanswered) |

Full metrics and validator output for both runs: [results.txt](results.txt).

`delivery_rate` landed close to my prediction (0.941 vs. ~0.95 expected).
But `message_count` and the number of correlation threads fell far more
than a 5% loss would explain — total traffic nearly halved — while
`deal_rate` went up slightly rather than down.

## Investigation

Only 35 raw `dropped` events appear in the trace, but total buyer-initiated
requests fell from 500 (every buyer sending all 10 rounds) to 304, with
per-buyer counts ranging from 2 to 10 instead of a uniform 10. I picked one
buyer (`buyer-1`, only 2 of its 10 requests sent) and read its full event
history directly from the JSONL trace:

```
buyer-1 -> seller-25  buy   (delivered, sale confirmed)
buyer-1 -> seller-35  buy   (DROPPED)
buyer-1: stop                     <- the other 8 rounds never happen
```

The reference "state-machine" buyer brain only issues its next buy
request after the current one resolves, and it has no timeout or retry
for a message that never arrives. So a single dropped request doesn't
just cost that one round — it silently ends the buyer's entire session.
With 50 buyers and a 5% per-message drop rate, enough buyers get cut off
early that total traffic collapses much faster than `delivery_rate`
alone suggests, and `marketplace_all_responded` — which expects every
sent request to get a reply — fails for the requests stranded mid-flight.

The mild *rise* in `deal_rate` is consistent with this: buyers who got
cut off early are removed from the denominator along with their unresolved
attempts, and the remaining, shorter sample happens to skew slightly
toward success. It's a sampling artifact of the cutoff, not evidence that
drops help buyers close deals.

## Takeaway

`message_drop` is a stand-in for network unreliability, but its actual
blast radius depends on whether the agent brain retries or times out.
The bundled state-machine brain has neither, so this scenario is really
testing "what happens when an agent gives up after one lost message,"
not "what happens to a marketplace under a lossy network." A more
faithful failure-injection experiment would need a brain with retry/
timeout logic to isolate the two effects.

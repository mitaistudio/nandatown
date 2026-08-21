# Example: message-drop stress test on `marketplace`

Stress-tests the built-in `marketplace` scenario against a lossy transport by
changing exactly one field — `failures.message_drop` — from `0.0` to `0.25`,
and compares the two runs on `success_rate`, `mean_latency`, `message_count`,
`deal_rate`, `delivery_rate`, and the marketplace protocol validators.

## What was run

- **Baseline**: the built-in `marketplace` scenario, unmodified.
  ```
  uv run nest run marketplace -o examples/message-drop-stress/traces/baseline.jsonl
  ```
- **Modified**: [`scenario.yaml`](./scenario.yaml) in this directory — an exact
  copy of the built-in `marketplace` scenario (`nest scenarios cp marketplace
  ./scenario.yaml`) with only `failures.message_drop` changed, `0.0 -> 0.25`.
  Every other field (agent counts, layers, task config, duration, seed) is
  untouched.
  ```
  uv run nest run examples/message-drop-stress/scenario.yaml -o examples/message-drop-stress/traces/modified.jsonl
  ```
- Both runs used `seed: 42` (the scenario default — not overridden), so agent
  behavior and the buyer/seller matching sequence are identical between runs;
  the only difference is that 25% of sent messages are dropped in transit in
  the modified run.

## Hypothesis, before running anything

`message_drop` is applied independently per message, and a single deal in
this scenario requires several consecutive messages to land (`buy:` ->
`reject:`/counter-offers -> ... -> `sold:`). If each hop independently has a
25% chance of being dropped, the chance that *all* hops in a multi-message
negotiation succeed should fall off multiplicatively, not linearly, in the
number of hops. So the expectation going in was:

> `deal_rate` should drop by *substantially more* than 25% relative to
> baseline — compounding per-hop loss across a multi-message negotiation
> should look like non-linear amplification, not a straight 1:1 pass-through
> of the drop probability.

## What actually happened

| metric          | baseline | modified (message_drop=0.25) | change |
|------------------|---------:|------------------------------:|-------:|
| `success_rate`   | 1.0000   | 0.7674                        | -23.3% |
| `delivery_rate`  | 1.0000   | 0.7674                        | -23.3% |
| `deal_rate`      | 0.5320   | 0.4677                        | **-12.1% relative** |
| `mean_latency`   | 0.0000   | 0.0000                        | unchanged |
| `message_count`  | 2000     | 380                            | -81.0% |

(`success_rate` and `delivery_rate` are the same metric under two names in
this codebase — see `nest_core/metrics.py`. `mean_latency` reads 0.0 for both
runs because this scenario's `in_memory` transport does not attach per-hop
timing to trace events; it is not a message-drop effect.)

Validator results (`nest_core.validators.validate_trace(..., "marketplace")`):

| validator                      | baseline | modified |
|---------------------------------|:--------:|:--------:|
| `marketplace_no_double_sell`    | PASS (266 sales) | PASS (58 sales) |
| `marketplace_all_responded`     | PASS (500/500 answered) | **FAIL (33 unanswered)** |
| `marketplace_price_agreement`   | PASS | PASS |

Raw send-message breakdown (via a one-off scan of the trace, see below):

| prefix   | baseline sends | modified sends |
|----------|----------------:|----------------:|
| `buy:`   | 500 | 124 |
| `sold:`  | 266 | 58 |
| `reject:`| 234 | 33 |

`266 + 234 = 500` (baseline: every buy gets a sold or reject). `58 + 33 = 91`,
but `buy: = 124`, so `124 - 91 = 33` buy requests got no response at all —
exactly the 33 `marketplace_all_responded` flags as violations.

## Where this differs from the hypothesis

**`deal_rate` fell by *less* than the naive 25% pass-through, let alone the
"compounds to worse than 25%" prediction** (-12.1% relative, vs. an expected
double-digit-plus-compounding drop). That is the opposite of what was
expected going in.

Digging into why (via the raw send breakdown above, not visible from
`nest report` alone): `deal_rate` is defined in `nest_core/metrics.py` as
`sold_count / buy_count`, counted purely from **send events**, without
requiring that any of the intervening messages were actually delivered. It
is a conditional ratio: *of the negotiations that got as far as sending a
`buy:`, what fraction closed?* Under message drop, what actually collapses is
the number of negotiations that get that far in the first place — `buy:`
sends fell from 500 to 124 (-75%), because the reference agents give up
outright on an unanswered offer instead of retrying, so a single early drop
kills the whole negotiation before a `buy:` is even sent for later rounds.
Since both the numerator and denominator of `deal_rate` shrink together, the
*ratio* barely moves even though *overall marketplace throughput*
(`message_count`, -81%) and *whether requests get answered at all*
(`marketplace_all_responded`, PASS -> FAIL) both degrade far more sharply.

So the compounding effect predicted by the hypothesis is real, but it does
not show up in `deal_rate` — it shows up as attrition in raw activity
(`message_count`) and as a broken protocol invariant
(`marketplace_all_responded` failing, meaning some buyers are left hanging
forever with no `sold:`/`reject:` and no timeout/retry to recover). A
dashboard that only watches `deal_rate` would report a "mild -12%
regression" here and miss that a quarter of buy requests are going
unanswered and total marketplace activity has fallen by 81%.

## How this was investigated

1. `uv run nest inspect <trace>` on both traces first — this immediately
   showed `dropped: 50` events in the modified trace and a drop in total
   events (2200 -> 630) and sends (1000 -> 215), which is what prompted
   digging past the single `deal_rate` number reported by `nest report`.
2. `uv run nest report <trace> -m success_rate,mean_latency,message_count,deal_rate,delivery_rate`
   on both traces for the headline metric comparison (table above).
3. `nest_core.validators.validate_trace(Path(trace), "marketplace")` on both
   traces to check protocol-level correctness, not just aggregate rates —
   this is what surfaced the `marketplace_all_responded` FAIL that the
   metrics alone didn't explain.
4. A short inline Python scan of each `.jsonl` trace counting `send` events
   by message prefix (`buy:` / `sold:` / `reject:`) to reconstruct the
   numerator/denominator behind `deal_rate` and confirm the "unanswered buy
   requests" count from the validator matched `buy - (sold + reject)`
   exactly (33 in both cases) — this is what pinned down *why* `deal_rate`
   understated the damage.

## Reproduce

```bash
uv run nest doctor
uv run nest run marketplace -o examples/message-drop-stress/traces/baseline.jsonl
uv run nest run examples/message-drop-stress/scenario.yaml -o examples/message-drop-stress/traces/modified.jsonl
uv run nest inspect examples/message-drop-stress/traces/baseline.jsonl
uv run nest inspect examples/message-drop-stress/traces/modified.jsonl
uv run nest report examples/message-drop-stress/traces/baseline.jsonl -m success_rate,mean_latency,message_count,deal_rate,delivery_rate
uv run nest report examples/message-drop-stress/traces/modified.jsonl -m success_rate,mean_latency,message_count,deal_rate,delivery_rate
uv run python3 -c "
from pathlib import Path
from nest_core.validators import validate_trace
for label, path in [('baseline', 'examples/message-drop-stress/traces/baseline.jsonl'), ('modified', 'examples/message-drop-stress/traces/modified.jsonl')]:
    print(f'=== {label} ===')
    for r in validate_trace(Path(path), 'marketplace'):
        print(('PASS' if r.passed else 'FAIL'), r.name, '-', r.detail)
"
```

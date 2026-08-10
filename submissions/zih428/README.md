# Marketplace catalog size experiment

- **Author:** Harry Hu ([`zih428`](https://github.com/zih428))
- **Scenario:** `marketplace`
- **One setting changed:** `task.config.catalog_size`, from `200` to `20`
- **Seed:** `42`

## Choice and pre-run hypothesis

The built-in marketplace scenario and the scenario guide both expose
`catalog_size: 200`. I reduced it by 90% because catalog size should control
how much product variety buyers can access. I expected a smaller catalog to
create more competition for the same products. Since each seller refuses to
sell the same product twice, I predicted more rejections and a lower deal rate.
I expected request volume to stay close to 500 because `rounds` remained 10.

No other scenario setting was changed. The baseline was the bundled
`marketplace` scenario from `nest-core==0.1.4`.

## Evidence

The change had no observable effect. The baseline and modified runs produced
byte-identical traces.

| Evidence | Baseline (`200`) | Experiment (`20`) |
|---|---:|---:|
| Total events | 2,200 | 2,200 |
| Messages | 2,000 | 2,000 |
| Buy requests | 500 | 500 |
| Sales | 266 | 266 |
| Rejections | 234 | 234 |
| Deal rate | 0.5320 | 0.5320 |
| Delivery rate | 1.0000 | 1.0000 |
| Unique pairs | 467 | 467 |
| Trace SHA-256 | `54c0870f...e9d` | `54c0870f...e9d` |

All three validators passed in both runs:

- `marketplace_no_double_sell`: PASS, checked 266 sales
- `marketplace_all_responded`: PASS, all 500 requests answered
- `marketplace_price_agreement`: PASS

## What surprised me and how I investigated it

I expected catalog contention, so an exactly identical trace was surprising.
I first checked that the YAML really contained `catalog_size: 20`, then compared
the files with `cmp` and SHA-256 rather than relying only on rounded metrics. As
an extreme follow-up, I ran `catalog_size: 1`; that trace was also identical.

I then traced the configuration into
[`marketplace_factory`](../../packages/nest-core/nest_core/scenarios_builtin/marketplace.py).
The factory reads `rounds` but never reads `catalog_size`. `BuyerAgent` instead
constructs product IDs directly from its round counter (`product-0`,
`product-1`, and so on). Therefore the documented YAML field currently does
not influence the marketplace simulation.

This is a configuration-contract problem: the setting looks supported to a
scenario author but is behaviorally inert. A useful fix would either wire it
into product selection and add a regression test, or remove it from the default
scenario and guide until it is implemented.

## Reproduce

From the repository root, with `nest-core[plugins]==0.1.4` installed:

```bash
nest run marketplace -o /tmp/marketplace-baseline.jsonl
nest run submissions/zih428/marketplace_catalog_20.yaml \
  -o /tmp/marketplace-catalog-20.jsonl

nest inspect /tmp/marketplace-baseline.jsonl
nest inspect /tmp/marketplace-catalog-20.jsonl

cmp /tmp/marketplace-baseline.jsonl /tmp/marketplace-catalog-20.jsonl
shasum -a 256 /tmp/marketplace-baseline.jsonl \
  /tmp/marketplace-catalog-20.jsonl
```

Validator command:

```bash
python - <<'PY'
from pathlib import Path
from nest_core.validators import validate_trace

for path in (
    Path("/tmp/marketplace-baseline.jsonl"),
    Path("/tmp/marketplace-catalog-20.jsonl"),
):
    print(path.name)
    for result in validate_trace(path, "marketplace"):
        print("PASS" if result.passed else "FAIL", result.name, result.detail)
PY
```

## Use of AI and other help

I used OpenAI Codex to read the quickstart and scenario guide, configure the
local CLI path, execute the experiment, compare traces, inspect the relevant
source, check existing assessment PRs for accidental duplication, and help
draft this write-up. The hypothesis was recorded before the modified run, and
the evidence and reproduction commands are included above so the result can be
checked directly.

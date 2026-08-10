# A balanced partition still kills the Marketplace

- **Author:** Harry Hu ([`zih428`](https://github.com/zih428))
- **Scenario:** `marketplace`
- **One setting changed:** added `failures.network_partition.groups`
- **Seed:** `42`
- **Runtime:** `nest-core[plugins]==0.1.4`

## Choice and pre-run hypothesis

`network_partition.groups` is one of the three failure settings documented in
the [scenario guide](../../docs/writing-a-scenario.md#failure-injection) and is
enforced on every cross-group send by the simulator. I split the 100 agents
into two balanced groups:

- Group A: buyers 0-24 and sellers 0-24
- Group B: buyers 25-49 and sellers 25-49

Every field from the bundled Marketplace scenario remains unchanged except
this one failure setting. Because both partitions retain 25 buyers and 25
sellers, I expected local commerce to continue. However, the shared registry
returns sellers from both groups. I predicted that roughly half of initial
requests would target an unreachable remote seller. Since a buyer starts its
next round only after receiving `sold` or `reject`, each cross-partition choice
should permanently stall that buyer and make activity shrink across ten rounds.

## Evidence

| Evidence | Baseline | Balanced partition | Change |
|---|---:|---:|---:|
| Total events | 2,200 | 492 | -77.6% |
| Messages | 2,000 | 242 | -87.9% |
| Buy requests | 500 | 98 | -80.4% |
| Sales | 266 | 38 | -85.7% |
| Rejections | 234 | 10 | -95.7% |
| Dropped messages | 0 | 50 | +50 |
| Delivery rate | 1.0000 | 0.6575 | -34.3 pp |
| Deal rate | 0.5320 | 0.3878 | -14.4 pp |
| Unique pairs | 467 | 97 | -79.2% |
| Buyers completing 10 rounds | 50 | 0 | -50 |

Validator results separated liveness from safety:

| Validator | Baseline | Balanced partition |
|---|---|---|
| `marketplace_no_double_sell` | PASS (266 sales) | PASS (38 sales) |
| `marketplace_all_responded` | PASS (500/500) | **FAIL (50 unanswered)** |
| `marketplace_price_agreement` | PASS | PASS |

The modified trace is deterministic. A repeat produced the same SHA-256:
`9f3bc3da818c91d7c0987ecdaaccb01e8bb149bddf3edea391500ace008cf231`.

## Interesting finding and investigation

The surprising result was not that cross-partition traffic failed; it was that
a balanced split eventually stopped **every buyer**, even though each side had
25 reachable sellers. Only 50 messages were dropped, but those drops erased 402
future buy rounds and reduced message volume by 87.9%.

Trace analysis showed one terminal dropped request per buyer and no same-group
drops. Buyer activity contracted as follows:

| Buy round | Active buyers | Buyers stalled in this round |
|---:|---:|---:|
| 0 | 50 | 27 |
| 1 | 23 | 10 |
| 2 | 13 | 8 |
| 3 | 5 | 1 |
| 4 | 4 | 3 |
| 5 | 1 | 0 |
| 6 | 1 | 0 |
| 7 | 1 | 1 |

The source explains the amplification:

1. [Marketplace](../../packages/nest-core/nest_core/scenarios_builtin/marketplace.py)
   creates one shared registry instance containing all sellers.
2. [`InMemoryRegistry.lookup`](../../packages/nest-plugins-reference/nest_plugins_reference/registry/in_memory.py)
   returns every seller with the `sell` capability; it has no partition
   reachability signal.
3. The simulator drops a send when buyer and seller belong to different
   partition groups.
4. `BuyerAgent` has no timeout, retry, or alternate-seller path. It sends its
   next request only after a response, so one unreachable selection is terminal.

With 25 of 50 sellers remote, each round has about a 50% terminal risk. A buyer
survives all ten rounds with probability only `(1/2)^10`, or 0.0977%; across 50
buyers, the expected number of full survivors is about 0.049. Five diagnostic
seeds supported this mechanism: four stalled 50/50 buyers, and one stalled
49/50.

This is a cross-layer failure: discovery advertises agents that transport
cannot reach, while the application supplies no recovery. A resilient design
would make discovery partition-aware or add request timeouts, retries, and
alternate-seller selection.

## Reproduce

From the repository root:

```bash
nest doctor
nest run marketplace -o /tmp/marketplace-baseline.jsonl
nest run submissions/zih428/marketplace_balanced_partition.yaml \
  -o /tmp/marketplace-balanced-partition.jsonl

nest inspect /tmp/marketplace-baseline.jsonl
nest inspect /tmp/marketplace-balanced-partition.jsonl

nest report /tmp/marketplace-baseline.jsonl \
  -o /tmp/marketplace-baseline.html
nest report /tmp/marketplace-balanced-partition.jsonl \
  -o /tmp/marketplace-balanced-partition.html
```

Validator command:

```bash
python - <<'PY'
from pathlib import Path
from nest_core.validators import validate_trace

for path in (
    Path("/tmp/marketplace-baseline.jsonl"),
    Path("/tmp/marketplace-balanced-partition.jsonl"),
):
    print(path.name)
    for result in validate_trace(path, "marketplace"):
        print("PASS" if result.passed else "FAIL", result.name, result.detail)
PY
```

## Use of AI and other help

I used OpenAI Codex to read the quickstart and scenario guide, verify the
failure-injection path in source, design and execute the controlled experiment,
inspect traces and validators, calculate the round-by-round failure pattern,
check existing assessment PRs for duplication, and help draft this write-up.
The hypothesis was recorded before the modified run. The scenario and exact
reproduction commands are included so the core result can be checked directly.

# Marketplace under Byzantine agents

**Author:** [Zinnenlauf](https://github.com/Zinnenlauf)

**Built-in scenario:** `marketplace`

**Setting changed:** `failures.byzantine_agents`, from its baseline default of `0.0` to `0.10`. The seed remained `42`, and `failures.message_drop` remained `0.0`.

## Choice and hypothesis

The quickstart already demonstrated message loss, so I chose Byzantine agents to compare silence with corruption. Before running the experiment, I expected the success rate to fall well below 90%: a deal depends on multiple participants and messages, so I expected the effect to exceed the 10% Byzantine fraction. I expected affected deals to fail cleanly when their garbled payloads could not be parsed, without violating marketplace invariants.

## Evidence

Both runs used 100 state-machine agents, seed 42, 10 rounds, and zero message drop.

| Metric or event           | Baseline      | 10% Byzantine |
| ------------------------- | ------------- | ------------- |
| sends / receives          | 1,000 / 1,000 | 543 / 543     |
| total messages            | 2,000         | 1,086         |
| purchase requests (`buy`) | 500           | 273           |
| completed deals (`sold`)  | 266           | 166           |
| rejections (`reject`)     | 234           | 104           |
| unique buyer-seller pairs | 467           | 257           |
| deal rate                 | 53.20%        | 60.81%        |
| rejection rate            | 46.80%        | 38.10%        |
| delivery rate             | 100%          | 100%          |
| success rate              | 100%          | 100%          |
| dropped messages          | 0             | 0             |
| mean rounds to deal       | 1.0226        | 1.0241        |

Completed deals fell from 266 to 166, while recorded purchase requests fell even faster, from 500 to 273. This denominator change explains the apparently improved deal rate: `166 / 273 = 60.81%`, even though the modified run completed 100 fewer deals.

The marketplace validators reported the following results. The explanation after each
`marketplace_price_agreement` result is added here for clarity because the validator itself
returns no detail when that check passes.

```text
baseline:
PASS marketplace_no_double_sell - checked 266 sales
PASS marketplace_all_responded - all 500 requests answered
PASS marketplace_price_agreement - [all completed deals used valid offered prices]

10% Byzantine:
PASS marketplace_no_double_sell - checked 166 sales
FAIL marketplace_all_responded - 3 unanswered buy requests
PASS marketplace_price_agreement - [all completed deals used valid offered prices]
```

## Investigation

The unchanged 100% delivery and success rates surprised me. I inspected the raw JSONL rather than relying only on the aggregate report, counting message types and matching send/receive events by correlation ID. The Byzantine trace contained 38 corrupted receives from exactly 10 senders: three buyers and seven sellers. Every corrupted receive had a normal-looking send with the same correlation ID and byte size. Corruption therefore happened in transit: the message arrived, but its payload was garbled.

The three unanswered requests were the first requests from Byzantine `buyer-5`, `buyer-30`, and `buyer-40`. Their recipients received garbled bytes and could not respond. The seven Byzantine sellers produced another 35 corrupted responses, preventing affected buyers from continuing normally and helping explain the large reduction in later requests. This showed that the delivery metrics measure transport, not successful protocol participation.

## Reproduce

From the repository root:

```bash
nest run marketplace
nest run assessment/scenarios/marketplace_byzantine_agents_0.1.yaml

nest inspect traces/marketplace.jsonl
nest inspect traces/marketplace_byzantine_agents_0.1.jsonl
```

Validate either trace by replacing `TRACE` below:

```bash
TRACE=traces/marketplace.jsonl python -c "
import os
from pathlib import Path
from nest_core.validators import validate_trace
for result in validate_trace(Path(os.environ['TRACE']), 'marketplace'):
    print(('PASS' if result.passed else 'FAIL'), result.name, '-', result.detail)
"
```

## Use of AI and other help

I used Cursor as my IDE with Claude Code (Fable) and Codex (GPT-5.6-sol). I defined the experiment and requirements myself, made the YAML changes, and ran the scenarios. Claude Code helped structure the specification and review the implementation. Codex reviewed experimental control, inspected traces, verified metrics, and helped interpret and edit the write-up. I also consulted the NANDA Town quickstart, scenario guide, built-in marketplace template, NEST CLI reports, and JSONL traces. I received no human help.

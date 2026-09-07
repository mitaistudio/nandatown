# Supply chain: delivery versus confirmation under message loss

## Setting and hypothesis

I just changed failures.message_drop from 0.0 to 0.10 in Supply chain. My previous AI evaluation experience made me think of distinguishing task completion from confirmation. I expected fewer deliveries and potentially fewer supplier confirmations than retailer arrivals because acknowledgements could also be lost.

## Before and after

Before: 15 items arrived, 15 confirmations were received, and both validators passed.
After: 8 items arrived, but only 6 confirmations were received. 
The trace recorded 45 sends, 36 receives, and 9 drops. The pipeline validator passed; the no-lost validator failed, reporting 7 undelivered items. Dropped acknowledgements corr-38 and corr-41 explained the two missing confirmations.

## Surprise and investigation

I was surprised that the pipeline validator passed even though 7 items did not arrive. With Codex’s help, I checked the validator code and learned that it checks preceding send records for reported deliveries, not whether every item arrives.
I then investigated why 8 items arrived but only 6 confirmations reached the supplier. I inspected the trace and found two dropped acknowledgement messages, corr-38 and corr-41. Rerunning the scenario produced the same counts. This showed me that successful delivery and successful confirmation are different outcomes, and that a PASS must be interpreted according to what the validator actually checks.

## Tools and help

I used OpenAI Codex (GPT-6) to help choose the experiment, set up the environment, inspect code, interpret results,. I asked it to analyze with me and confirm my thought. I personally edited the YAML, fixed an indentation error, ran both scenarios and validators, and inspected dropped confirmations. Tools included Terminal, nano, Git, uv, Python, PyYAML, and nest-core with reference plugins. I used the official Quickstart, scenario guide, and built-in Supply chain template. No additional human help was used.

## What I would build next

I would build a reliable messaging service inspired by computer networks. It would use message IDs, acknowledgements, and timeout-based retries to recover from message loss automatically. Receivers would recognize duplicate IDs and resend acknowledgements without repeating completed actions. In this experiment, two deliveries succeeded but their confirmations were lost, so retries alone could cause duplicate work. I would test whether the service improves confirmed completion under message loss without creating duplicate deliveries.

## Evidence

The scenario changes only `failures.message_drop` from `0.0` to `0.10`; all other YAML settings are unchanged. See [scenario.yaml](scenario.yaml), [the pre-run hypothesis](hypothesis.md), [results.txt](results.txt), [baseline.jsonl](baseline.jsonl), and [drop10.jsonl](drop10.jsonl). The personal reruns match the included traces byte for byte. This is one fixed-seed simulation, not a general reliability estimate. The next-service idea is not implemented.

## Reproduce

From the repository root, with Python >=3.12 and uv installed:

```bash
uv sync --no-dev
.venv/bin/nest doctor
.venv/bin/nest run supply_chain -o /tmp/nanda-baseline.jsonl
.venv/bin/nest run experiments/shaojiayu-supply-chain/scenario.yaml -o /tmp/nanda-drop10.jsonl
.venv/bin/nest inspect /tmp/nanda-baseline.jsonl
.venv/bin/nest inspect /tmp/nanda-drop10.jsonl
```

Count events and run the stock validators:

```bash
.venv/bin/python - <<'PYCODE'
from collections import Counter
from pathlib import Path
import json
from nest_core.validators import validate_trace

for name in ['baseline', 'drop10']:
    path = Path('/tmp') / f'nanda-{name}.jsonl'
    events = [json.loads(line) for line in path.read_text().splitlines()]
    print(name)
    for stage in ['material', 'product', 'shipment', 'delivered']:
        print(stage, dict(Counter(
            event['kind'] for event in events
            if event.get('msg', '').startswith(stage + ':')
        )))
    for result in validate_trace(path, 'supply_chain'):
        print(result)
PYCODE
```

The modified no-lost FAIL is the experimental outcome, not an installation failure. [environment.txt](environment.txt) records the source commit and Python version used. No simulator or validator code was changed.

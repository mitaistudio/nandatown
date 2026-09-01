"""Sweep seeds 1-20: which agent goes byzantine, and what the validators say."""

import json
import subprocess
from collections import Counter
from pathlib import Path

from nest_core.validators import validate_trace

HERE = Path(__file__).parent
SCENARIO = HERE / "supply_chain_byzantine.yaml"
OUT = HERE / "sweep_tmp.jsonl"

tally: Counter[tuple[str, bool]] = Counter()
for seed in range(1, 21):
    subprocess.run(
        ["nest", "run", str(SCENARIO), "--seed", str(seed), "-o", str(OUT)],
        check=True,
        capture_output=True,
    )
    events = [json.loads(line) for line in OUT.read_text().splitlines()]
    garbled = sorted(
        {
            e["from"]
            for e in events
            if e["kind"] == "receive" and "�" in e.get("msg", "")
        }
    )
    who = garbled[0] if garbled else "none"
    passed = all(r.passed for r in validate_trace(OUT, "supply_chain"))
    tally[(who, passed)] += 1
    print(f"seed {seed:2d}  byzantine={who:16s} all_validators_pass={passed}")

OUT.unlink(missing_ok=True)
print()
for (who, passed), n in sorted(tally.items()):
    print(f"{n:2d}/20  byzantine={who:16s} all_validators_pass={passed}")

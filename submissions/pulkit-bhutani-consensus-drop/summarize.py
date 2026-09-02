# SPDX-License-Identifier: Apache-2.0
"""Round-by-round summary of a consensus trace.

Usage: uv run python submissions/pulkit-bhutani-consensus-drop/summarize.py traces/consensus.jsonl
"""

import json
import sys
from collections import Counter
from pathlib import Path

from nest_core.validators import validate_trace

path = Path(sys.argv[1])
kinds: Counter[str] = Counter()
per_round: Counter[tuple[str, str, str, str]] = Counter()

for line in path.read_text().splitlines():
    e = json.loads(line)
    kinds[e["kind"]] += 1
    if e["kind"] in ("send", "dropped"):
        parts = e["msg"].split(":")
        outcome = parts[2] if parts[0] != "propose" else ""
        per_round[(parts[1], parts[0], outcome, e["kind"])] += 1

print(f"== {path}")
print("event kinds:", dict(sorted(kinds.items())))
for (rnd, typ, outcome, kind), n in sorted(per_round.items()):
    print(f"  round {rnd:>2}  {typ:<8}{outcome:<10}{kind:<8}{n:>4}")
print("validators:")
for r in validate_trace(path, "consensus"):
    print("  ", "PASS" if r.passed else "FAIL", r.name, "-", r.detail)

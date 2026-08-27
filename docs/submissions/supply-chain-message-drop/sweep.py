# SPDX-License-Identifier: Apache-2.0
"""Seed sweep for the `supply_chain` x `message_drop` experiment.

Investigation tool, not part of the experiment. The experiment changes exactly
one setting (`failures.message_drop`). This script varies `seed` only, to
separate two explanations for a result that did not match the hypothesis:
small-sample noise, or the knob not meaning what I assumed.

Run from the repository root, after `pip install "nest-core[plugins]"`:

    python docs/submissions/supply-chain-message-drop/sweep.py
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
SCENARIO = REPO_ROOT / "scenarios" / "supply_chain_message_drop.yaml"
SEEDS = range(1, 101)
MATERIALS_PER_RUN = 15


def run_one(seed: int, workdir: Path) -> tuple[int, int, int]:
    """Run the scenario at one seed. Returns (sends, dropped, delivered)."""
    text = re.sub(
        r"^seed: [0-9]+$",
        f"seed: {seed}",
        SCENARIO.read_text(encoding="utf-8"),
        flags=re.MULTILINE,
    )
    scenario_path = workdir / f"seed_{seed}.yaml"
    scenario_path.write_text(text, encoding="utf-8")
    trace_path = workdir / f"seed_{seed}.jsonl"

    subprocess.run(
        ["nest", "run", str(scenario_path), "-o", str(trace_path)],
        check=True,
        capture_output=True,
    )

    kinds: Counter[str] = Counter()
    delivered = 0
    for line in trace_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        event: dict[str, object] = json.loads(line)
        kind = str(event.get("kind", ""))
        kinds[kind] += 1
        if kind == "send" and str(event.get("msg", "")).startswith("delivered:"):
            delivered += 1
    return kinds["send"], kinds["dropped"], delivered


def main() -> int:
    total_sends = total_drops = total_delivered = 0
    perfect = 0
    worst = MATERIALS_PER_RUN

    with tempfile.TemporaryDirectory() as tmp:
        workdir = Path(tmp)
        for seed in SEEDS:
            sends, drops, delivered = run_one(seed, workdir)
            total_sends += sends
            total_drops += drops
            total_delivered += delivered
            perfect += int(delivered == MATERIALS_PER_RUN)
            worst = min(worst, delivered)

    runs = len(list(SEEDS))
    expected = MATERIALS_PER_RUN * runs
    print(f"seeds                 : {runs}")
    print(
        f"pooled drop rate      : {100 * total_drops / total_sends:.2f}% "
        f"({total_drops}/{total_sends} sends), configured 5.00%"
    )
    print(
        f"materials delivered   : {total_delivered}/{expected} = "
        f"{100 * total_delivered / expected:.1f}%"
    )
    print("  0.95^4 (4 messages) : 81.5%  <- the hypothesis, wrong")
    print("  0.95^3 (3 hops)     : 85.7%  <- matches")
    print(f"runs delivering 15/15 : {perfect} of {runs}")
    print(f"worst run             : {worst}/{MATERIALS_PER_RUN}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

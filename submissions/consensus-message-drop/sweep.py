# SPDX-License-Identifier: Apache-2.0
"""Seed sweep for the consensus scenario under message_drop.

Runs the scenario across many seeds and classifies each run as committed,
aborted (all rounds voted down), or stalled (a round was proposed but the
leader never announced a result). Usage, from this directory:

    python sweep.py                 # 20 seeds at drop 0.0, 0.01, 0.05
    python sweep.py --seeds 100 --drops 0.01
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path

HERE = Path(__file__).parent
SCENARIO = HERE / "consensus_message_drop.yaml"


def run_one(seed: int, drop: float, out: Path) -> tuple[int, int, int, str]:
    """Run one seed and return (rounds_started, rounds_decided, dropped, outcome)."""
    text = SCENARIO.read_text()
    text = re.sub(r"^seed: \d+", f"seed: {seed}", text, flags=re.M)
    text = re.sub(r"^  message_drop: .*", f"  message_drop: {drop}", text, flags=re.M)
    text = re.sub(r"^  trace: .*", f"  trace: {out}", text, flags=re.M)
    tmp = HERE / "_sweep_tmp.yaml"
    tmp.write_text(text)
    subprocess.run(["nest", "run", str(tmp)], check=True, capture_output=True)

    started = decided = dropped = 0
    last_result = ""
    with out.open() as fh:
        for line in fh:
            event: dict[str, object] = json.loads(line)
            kind = str(event.get("kind"))
            msg = str(event.get("msg", ""))
            if kind == "dropped":
                dropped += 1
            if kind == "send" and event.get("to") == "follower-0":
                if msg.startswith("propose:"):
                    started += 1
                elif msg.startswith("result:"):
                    decided += 1
                    last_result = msg.split(":")[2]
    outcome = "STALLED" if started > decided else last_result
    return started, decided, dropped, outcome


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=20)
    parser.add_argument("--drops", type=float, nargs="+", default=[0.0, 0.01, 0.05])
    args = parser.parse_args()
    seeds: int = args.seeds
    drops: list[float] = args.drops

    trace_dir = HERE / "traces" / "sweep"
    trace_dir.mkdir(parents=True, exist_ok=True)

    for drop in drops:
        rows: list[tuple[int, int, int, int, str]] = []
        for seed in range(1, seeds + 1):
            out = trace_dir / f"d{drop}_s{seed}.jsonl"
            rows.append((seed, *run_one(seed, drop, out)))
        committed = sum(r[4] == "committed" for r in rows)
        aborted = sum(r[4] == "aborted" for r in rows)
        stalled = sum(r[4] == "STALLED" for r in rows)
        first_round_stall = sum(r[4] == "STALLED" and r[1] == 1 for r in rows)
        # One round is 19 proposals plus 19 votes. If any of those 38 messages
        # is dropped the leader never reaches 19 votes and never decides.
        expected = 1 - (1 - drop) ** 38
        print(
            f"drop={drop}: committed={committed} aborted_all_rounds={aborted} "
            f"stalled={stalled} of {seeds} seeds "
            f"(stalled in round 1: {first_round_stall}, "
            f"expected P(round 1 stalls)={expected:.3f})"
        )
        for seed, started, decided, dropped, outcome in rows:
            print(
                f"   seed={seed:3d} rounds_started={started} rounds_decided={decided} "
                f"dropped_msgs={dropped:2d} final={outcome}"
            )


if __name__ == "__main__":
    main()

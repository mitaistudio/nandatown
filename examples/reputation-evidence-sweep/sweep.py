# SPDX-License-Identifier: Apache-2.0
"""Detection-latency sweep for the reputation scenario.

Sweeps task.config.rounds and measures how many of the 4 known cheaters the
observer actually warns about, comparing the empirical detection curve against
an exact first-passage model of the +1/-2 scoring walk.

Example::

    uv run python examples/reputation-evidence-sweep/sweep.py --model-only
    uv run python examples/reputation-evidence-sweep/sweep.py --seeds 100
"""

from __future__ import annotations

import argparse
import asyncio
import csv
import json
import math
import tempfile
from collections import defaultdict
from pathlib import Path
from typing import Any

from nest_core.runner import ScenarioRunner
from nest_core.scenario import ScenarioConfig
from nest_core.validators import validate_trace

ROUNDS_LEVELS = [2, 3, 5, 8, 10, 15, 20]
HONEST_COUNT = 16
MALICIOUS_COUNT = 4
PEER_COUNT = 19  # each trader picks among the other 20 traders minus itself
CHEAT_P = 0.5
WARN_THRESHOLD = -3


def detection_prob(n: int) -> float:
    """P(the +1/-2 score walk crosses the warning threshold within n reports).

    Each honest-initiated trade on a cheater yields +1 with probability 0.5
    (delivered, good report) or -2 with probability 0.5 (cheated, bad report).

    Example::

        p = detection_prob(4)
    """
    alive: dict[int, float] = {0: 1.0}
    caught = 0.0
    for _ in range(n):
        nxt: dict[int, float] = defaultdict(float)
        for score, p in alive.items():
            for step, sp in ((1, 1 - CHEAT_P), (-2, CHEAT_P)):
                new = score + step
                if new <= WARN_THRESHOLD:
                    caught += p * sp
                else:
                    nxt[new] += p * sp
        alive = dict(nxt)
    return caught


def predicted_detection(rounds: int) -> tuple[float, float]:
    """(P(one given cheater detected), P(all 4 detected)) for a rounds level.

    Observations per cheater are Binomial(16 * rounds, 1/19); the all-4 figure
    assumes the four walks are independent, which is approximate.

    Example::

        per_agent, all_four = predicted_detection(5)
    """
    trials = HONEST_COUNT * rounds
    p = 1 / PEER_COUNT
    per_agent = sum(
        math.comb(trials, k) * p**k * (1 - p) ** (trials - k) * detection_prob(k)
        for k in range(trials + 1)
    )
    return per_agent, per_agent**MALICIOUS_COUNT


def scenario_dict(rounds: int, seed: int, trace: Path) -> dict[str, Any]:
    """Scenario config matching scenarios/reputation.yaml with rounds overridden.

    Example::

        cfg = ScenarioConfig.from_dict(scenario_dict(15, 42, Path("t.jsonl")))
    """
    return {
        "name": "reputation",
        "seed": seed,
        "agents": {
            "count": 21,
            "roles": [
                {"name": "honest", "count": 16},
                {"name": "malicious", "count": 4},
                {"name": "observer", "count": 1},
            ],
        },
        "task": {"type": "reputation", "config": {"rounds": rounds, "malicious_fraction": 0.2}},
        "failures": {"message_drop": 0.0},
        "duration": "ticks: 10000",
        "metrics": ["success_rate", "message_count", "agent_count"],
        "output": {"trace": str(trace)},
    }


def analyze_trace(trace: Path) -> dict[str, Any]:
    """Extract detection outcomes from one reputation trace.

    Example::

        row = analyze_trace(Path("traces/reputation.jsonl"))
    """
    events = [json.loads(line) for line in trace.read_text().splitlines()]
    warned_at: dict[str, int] = {}
    honest_trades_on_malicious = 0
    good_reports = 0
    bad_reports = 0
    post_warning_honest_trades = 0

    for idx, ev in enumerate(events):
        msg = ev.get("msg", "")
        kind = ev.get("kind")
        if kind == "broadcast" and msg.startswith("warning:"):
            warned_at.setdefault(msg.split(":")[2], idx)
        elif kind == "send" and msg.startswith("trade:") and ev["agent"].startswith("honest-"):
            target = ev.get("to", "")
            if target.startswith("malicious-"):
                honest_trades_on_malicious += 1
                if target in warned_at:
                    post_warning_honest_trades += 1
        elif kind == "send" and msg.startswith("report:"):
            if msg.split(":")[3] == "good":
                good_reports += 1
            else:
                bad_reports += 1

    validators = validate_trace(trace, "reputation")
    return {
        "detected": len(warned_at),
        "warned": " ".join(sorted(warned_at)),
        "honest_trades_on_malicious": honest_trades_on_malicious,
        "good_reports": good_reports,
        "bad_reports": bad_reports,
        "post_warning_honest_trades": post_warning_honest_trades,
        "validators_pass": all(r.passed for r in validators),
        "honest_warned": any(a.startswith("honest-") for a in warned_at),
    }


def run_one(rounds: int, seed: int, trace: Path) -> dict[str, Any]:
    """Run one deterministic simulation and analyze its trace.

    Example::

        row = run_one(rounds=5, seed=42, trace=Path("t.jsonl"))
    """
    config = ScenarioConfig.from_dict(scenario_dict(rounds, seed, trace))
    runner = ScenarioRunner(config)
    asyncio.run(runner.run())
    row = analyze_trace(trace)
    row["message_count"] = runner.metrics.get("message_count", 0.0)
    return row


def print_model_table() -> None:
    """Print the analytical predictions for each rounds level.

    Example::

        print_model_table()
    """
    print("rounds  E[reports/cheater]  P(cheater detected)  E[detected of 4]  P(all 4)")
    for rounds in ROUNDS_LEVELS:
        per_agent, all_four = predicted_detection(rounds)
        expected_reports = HONEST_COUNT * rounds / PEER_COUNT
        print(
            f"{rounds:>6}  {expected_reports:>18.2f}  {per_agent:>19.3f}"
            f"  {per_agent * MALICIOUS_COUNT:>16.2f}  {all_four:>8.3f}"
        )


def main() -> None:
    """Run the sweep and write results.csv next to this script.

    Example::

        main()
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, default=100, help="seeds per rounds level")
    parser.add_argument("--model-only", action="store_true", help="print predictions and exit")
    args = parser.parse_args()

    print_model_table()
    if args.model_only:
        return

    out = Path(__file__).parent / "results.csv"
    fields = [
        "rounds",
        "seed",
        "detected",
        "warned",
        "honest_trades_on_malicious",
        "good_reports",
        "bad_reports",
        "post_warning_honest_trades",
        "validators_pass",
        "honest_warned",
        "message_count",
    ]
    summary: dict[int, list[dict[str, Any]]] = defaultdict(list)
    with tempfile.TemporaryDirectory() as tmp, out.open("w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        for rounds in ROUNDS_LEVELS:
            for seed in range(args.seeds):
                trace = Path(tmp) / f"r{rounds}-s{seed}.jsonl"
                row = run_one(rounds, seed, trace)
                row.update(rounds=rounds, seed=seed)
                writer.writerow(row)
                summary[rounds].append(row)

    print(
        "\nrounds  mean detected  P(all 4)  model E[det]  model P(all 4)"
        "  post-warn trades  validators"
    )
    for rounds in ROUNDS_LEVELS:
        rows = summary[rounds]
        mean_det = sum(r["detected"] for r in rows) / len(rows)
        all_four = sum(1 for r in rows if r["detected"] == MALICIOUS_COUNT) / len(rows)
        post_warn = sum(r["post_warning_honest_trades"] for r in rows) / len(rows)
        val_ok = sum(1 for r in rows if r["validators_pass"]) / len(rows)
        per_agent, model_all = predicted_detection(rounds)
        print(
            f"{rounds:>6}  {mean_det:>13.2f}  {all_four:>8.2f}  {per_agent * 4:>12.2f}"
            f"  {model_all:>14.3f}  {post_warn:>16.1f}  {val_ok:>10.0%}"
        )
    print(f"\nwrote {out}")


if __name__ == "__main__":
    main()

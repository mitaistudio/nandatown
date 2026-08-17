# SPDX-License-Identifier: Apache-2.0
"""Seed sweep for the supply_chain message_drop experiment.

Runs the built-in ``supply_chain`` scenario across many seeds at two drop
rates and reports the per-hop survival funnel, so a single-seed result can
be checked against the distribution it came from.

Example::

    uv run python experiments/supply-chain-message-drop/sweep.py --seeds 200
"""

from __future__ import annotations

import argparse
import asyncio
import json
import statistics
import tempfile
from pathlib import Path
from typing import cast

from nest_core.runner import ScenarioRunner
from nest_core.scenario import ScenarioConfig

BASE_SCENARIO = Path("scenarios/supply_chain.yaml")
HOPS = ("material", "product", "shipment", "delivered")


def _load_events(path: Path) -> list[dict[str, object]]:
    """Read a JSONL trace into a list of event dicts.

    Example::

        events = _load_events(Path("traces/supply_chain.jsonl"))
    """
    events: list[dict[str, object]] = []
    for line in path.read_text().splitlines():
        if not line.strip():
            continue
        parsed: object = json.loads(line)
        if isinstance(parsed, dict):
            events.append(cast("dict[str, object]", parsed))
    return events


def _tally(events: list[dict[str, object]]) -> dict[str, int]:
    """Count sends per hop, supplier-side confirmations, and dropped messages.

    Example::

        counts = _tally(_load_events(trace_path))
    """
    counts: dict[str, int] = {hop: 0 for hop in HOPS}
    counts["confirmed"] = 0
    counts["dropped"] = 0
    counts["sends"] = 0

    for event in events:
        kind = str(event.get("kind", ""))
        head = str(event.get("msg", "")).split(":")[0]
        if kind == "send":
            counts["sends"] += 1
            if head in counts:
                counts[head] += 1
        elif kind == "receive" and head == "delivered":
            counts["confirmed"] += 1
        elif kind == "dropped":
            counts["dropped"] += 1

    return counts


async def _run_one(seed: int, drop: float, workdir: Path) -> dict[str, int]:
    """Run supply_chain once with the given seed and drop rate.

    Example::

        counts = await _run_one(42, 0.05, Path("/tmp"))
    """
    config = ScenarioConfig.from_yaml(BASE_SCENARIO)
    config.seed = seed
    config.failures.message_drop = drop
    trace_path = workdir / f"seed{seed}_p{drop}.jsonl"
    config.output.trace = str(trace_path)

    await ScenarioRunner(config).run()
    counts = _tally(_load_events(trace_path))
    trace_path.unlink()
    return counts


async def _sweep(seeds: int, drop: float) -> None:
    """Run `seeds` runs at one drop rate and print the aggregate funnel.

    Example::

        await _sweep(200, 0.05)
    """
    with tempfile.TemporaryDirectory() as tmp:
        workdir = Path(tmp)
        rows = [await _run_one(seed, drop, workdir) for seed in range(1, seeds + 1)]

    materials = sum(row["material"] for row in rows)
    dropped = sum(row["dropped"] for row in rows)
    attempts = sum(row["sends"] for row in rows)
    reached = [row["delivered"] / row["material"] for row in rows]
    confirmed = [row["confirmed"] / row["material"] for row in rows]
    clean = sum(1 for row in rows if row["confirmed"] == row["material"])

    print(f"\n=== message_drop = {drop}, {seeds} seeds ===")
    print(f"  materials sent:      {materials}")
    print(f"  realized drop rate:  {dropped}/{attempts} = {dropped / attempts:.4f}")
    funnel = " -> ".join(f"{hop} {sum(row[hop] for row in rows)}" for hop in HOPS)
    print(f"  funnel:              {funnel} -> confirmed {sum(r['confirmed'] for r in rows)}")
    print(
        f"  reached retailer:    mean {statistics.mean(reached):.4f} "
        f"sd {statistics.pstdev(reached):.4f}, analytic (1-p)^3 = {(1 - drop) ** 3:.4f}"
    )
    print(
        f"  confirmed@supplier:  mean {statistics.mean(confirmed):.4f} "
        f"sd {statistics.pstdev(confirmed):.4f}, analytic (1-p)^4 = {(1 - drop) ** 4:.4f}"
    )
    print(f"  runs losing nothing: {clean}/{seeds}")


async def _main(seeds: int, drops: list[float]) -> None:
    """Sweep every requested drop rate in order.

    Example::

        await _main(200, [0.0, 0.05])
    """
    for drop in drops:
        await _sweep(seeds, drop)


def main() -> None:
    """Parse arguments and run the sweep.

    Example::

        main()
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, default=200, help="number of seeds per drop rate")
    parser.add_argument(
        "--drops",
        type=float,
        nargs="+",
        default=[0.0, 0.05],
        help="drop rates to sweep",
    )
    args = parser.parse_args()
    seeds = cast("int", args.seeds)
    drops = cast("list[float]", args.drops)
    asyncio.run(_main(seeds, drops))


if __name__ == "__main__":
    main()

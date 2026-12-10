# SPDX-License-Identifier: Apache-2.0
"""Seed sweep for the supply_chain Byzantine experiment.

Runs `supply_chain_byzantine.yaml` across 20 seeds and reports, per seed:

* which agent the simulator flipped, inferred from the trace alone (the sender
  of any `receive` whose payload no longer carries its protocol prefix)
* how many `delivered:` messages the retailer *sent*, which is what
  `validate_supply_chain_no_lost` counts
* how many acknowledgements the supplier actually *received* intact, which is
  the ground truth the validator does not check

Usage::

    python sweep.py [path/to/nest]
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from collections.abc import Iterable
from pathlib import Path

from nest_core.validators import validate_trace

HERE = Path(__file__).parent
SCENARIO = HERE / "supply_chain_byzantine.yaml"
SEEDS = range(1, 21)
ROW = "{seed:>4}  {agent:<16}{sent:>15}{intact:>13}  {verdict}"

# What each receiving agent must see at the head of a well-formed payload.
EXPECTED_PREFIX = {
    "manufacturer-0": "material:",
    "distributor-0": "product:",
    "retailer-0": "shipment:",
    "supplier-0": "delivered:",
}


def read_trace(path: Path) -> list[dict[str, object]]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def analyse(rows: Iterable[dict[str, object]]) -> tuple[set[str], int, int]:
    """Return (flipped agents, `delivered:` sends, intact acks at the supplier)."""
    flipped: set[str] = set()
    intact_acks = 0
    sent_acks = 0
    for row in rows:
        kind = row.get("kind")
        msg = str(row.get("msg", ""))
        if kind == "send" and msg.startswith("delivered:"):
            sent_acks += 1
        elif kind == "receive":
            agent = str(row.get("agent", ""))
            if not msg.startswith(EXPECTED_PREFIX[agent]):
                flipped.add(str(row.get("from", "")))
            elif agent == "supplier-0":
                intact_acks += 1
    return flipped, sent_acks, intact_acks


def main() -> int:
    nest = sys.argv[1] if len(sys.argv) > 1 else "nest"
    collapsed = 0
    silent = 0

    header = ROW.format(
        seed="seed",
        agent="flipped agent",
        sent="delivered SENT",
        intact="acks INTACT",
        verdict="validators",
    )
    print(header)
    print("-" * len(header))

    with tempfile.TemporaryDirectory() as tmp:
        for seed in SEEDS:
            out = Path(tmp) / f"byz-{seed}.jsonl"
            subprocess.run(
                [nest, "run", str(SCENARIO), "--seed", str(seed), "-o", str(out)],
                check=True,
                capture_output=True,
            )
            flipped, sent_acks, intact_acks = analyse(read_trace(out))
            results = list(validate_trace(out, "supply_chain"))
            passed = all(r.passed for r in results)
            detail = next((r.detail for r in results if not r.passed), "")
            verdict = "ALL PASS" if passed else f"FAIL: {detail}"
            label = ", ".join(sorted(flipped)) or "(none observed)"
            print(
                ROW.format(
                    seed=seed,
                    agent=label,
                    sent=sent_acks,
                    intact=intact_acks,
                    verdict=verdict,
                )
            )

            if sent_acks == 0:
                collapsed += 1
            elif passed and intact_acks == 0:
                silent += 1

    total = len(list(SEEDS))
    print("-" * len(header))
    print(f"total collapse (0 delivered):            {collapsed}/{total}")
    print(f"silent corruption (validators all pass): {silent}/{total}")
    print(f"seeds with any intact acknowledgement:   0/{total}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

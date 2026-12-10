# SPDX-License-Identifier: Apache-2.0
"""Paired-seed experiment: does a 5% message drop break the marketplace?

Treatment = one supported setting: ``failures.message_drop`` 0.0
(scenarios/marketplace.yaml) vs 0.05 (scenarios/marketplace_drop05.yaml).
Both configs run once per seed over the same 30 seeds (paired design).

Outcomes:
  H1 (robustness): volumes, stalled buyers, unanswered requests,
      deal_rate vs delivery_rate, validator pass/fail.
  H2 (price formation, pre-registered null): accepted-price dispersion for
      identical products should NOT move — prices are private random draws,
      so packet loss cannot destroy information that was never transmitted.

Usage (from the repo root)::

    uv run python docs/hackathon/submissions/marketplace-message-drop/experiment.py

Writes ``results.json`` and two gzipped seed-42 traces next to this file.
Raw traces land in ``traces/experiment/`` (gitignored).
"""

from __future__ import annotations

import asyncio
import gzip
import hashlib
import json
import math
import statistics
from collections import Counter
from pathlib import Path
from typing import Any

from nest_core.runner import ScenarioRunner
from nest_core.scenario import ScenarioConfig
from nest_core.validators import validate_trace

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
TRACE_DIR = REPO / "traces" / "experiment"
# 30 seeds; 42 first (the shipped default, also used for the deep-dive forensics).
SEEDS: tuple[int, ...] = (42, *range(1, 30))
CONDITIONS: dict[str, str] = {
    "baseline": "scenarios/marketplace.yaml",
    "drop05": "scenarios/marketplace_drop05.yaml",
}
T_CRIT_DF29 = 2.045  # two-sided 95% t critical value for df = 29 (n = 30)


def _events(path: Path) -> list[dict[str, Any]]:
    """Parse a JSONL trace."""
    out: list[dict[str, Any]] = []
    with path.open() as f:
        for line in f:
            if line.strip():
                out.append(json.loads(line))
    return out


def _body(ev: dict[str, Any]) -> str:
    """Payload text without the signature suffix (same convention as nest_core)."""
    return str(ev.get("msg", "")).rsplit("|sig:", 1)[0]


def run_stats(events: list[dict[str, Any]], rounds: int) -> dict[str, float]:
    """Outcome numbers for one run, read straight from its trace."""
    buys = solds = rejects = sends = receives = dropped = 0
    responses_recv: Counter[str] = Counter()  # buyer -> responses received = rounds completed
    buyers: set[str] = set()
    prices: list[int] = []  # accepted prices; product-0 excluded (its price is hardcoded to 50)
    for ev in events:
        kind = ev.get("kind", "")
        if kind == "dropped":
            dropped += 1
            continue
        if kind not in ("send", "receive"):
            continue
        body = _body(ev)
        if kind == "send":
            sends += 1
            if body.startswith("buy:"):
                buys += 1
                buyers.add(str(ev.get("agent", "")))
            elif body.startswith("sold:"):
                solds += 1
                parts = body.split(":")
                if len(parts) >= 3 and parts[1] != "product-0":
                    prices.append(int(parts[2]))
            elif body.startswith("reject:"):
                rejects += 1
        else:
            receives += 1
            if body.startswith(("sold:", "reject:")):
                responses_recv[str(ev.get("agent", ""))] += 1
    stalled = sum(1 for b in buyers if responses_recv[b] < rounds)
    mean_rounds = sum(responses_recv[b] for b in buyers) / len(buyers) if buyers else 0.0
    return {
        "buys": float(buys),
        "solds": float(solds),
        "rejects": float(rejects),
        "unanswered": float(buys - solds - rejects),
        "messages": float(sends + receives),
        "dropped": float(dropped),
        "stalled_buyers": float(stalled),
        "mean_rounds": mean_rounds,
        "deal_rate": solds / buys if buys else 0.0,
        "delivery_rate": receives / sends if sends else 0.0,
        "price_mean": statistics.mean(prices) if prices else 0.0,
        "price_sd": statistics.stdev(prices) if len(prices) > 1 else 0.0,
    }


def stall_forensics(events: list[dict[str, Any]], rounds: int) -> dict[str, int]:
    """Classify each stalled buyer: awaited response dropped, own buy dropped, or other."""
    responses_recv: Counter[str] = Counter()
    buyers: set[str] = set()
    buy_dropped_from: set[str] = set()
    resp_dropped_to: set[str] = set()
    for ev in events:
        kind = ev.get("kind", "")
        if kind == "send" and _body(ev).startswith("buy:"):
            buyers.add(str(ev.get("agent", "")))
        elif kind == "receive" and _body(ev).startswith(("sold:", "reject:")):
            responses_recv[str(ev.get("agent", ""))] += 1
        elif kind == "dropped":
            if _body(ev).startswith("buy:"):
                buy_dropped_from.add(str(ev.get("from", "")))
            else:
                resp_dropped_to.add(str(ev.get("agent", "")))
    tally = {"response_dropped": 0, "buy_dropped": 0, "other": 0}
    for b in buyers:
        if responses_recv[b] >= rounds:
            continue
        if b in resp_dropped_to:
            tally["response_dropped"] += 1
        elif b in buy_dropped_from:
            tally["buy_dropped"] += 1
        else:
            tally["other"] += 1
    return tally


def per_product_prices(events: list[dict[str, Any]]) -> dict[str, dict[str, float]]:
    """Accepted-price stats per product label (law-of-one-price check)."""
    by_product: dict[str, list[int]] = {}
    for ev in events:
        if ev.get("kind") != "send":
            continue
        body = _body(ev)
        if body.startswith("sold:"):
            parts = body.split(":")
            if len(parts) >= 3:
                by_product.setdefault(parts[1], []).append(int(parts[2]))
    out: dict[str, dict[str, float]] = {}
    for product in sorted(by_product, key=lambda p: int(p.split("-")[1])):
        v = by_product[product]
        out[product] = {
            "n": float(len(v)),
            "mean": statistics.mean(v),
            "sd": statistics.stdev(v) if len(v) > 1 else 0.0,
            "min": float(min(v)),
            "max": float(max(v)),
        }
    return out


def ci(values: list[float]) -> tuple[float, float]:
    """(mean, 95% CI half-width), t-based; assumes n == len(SEEDS)."""
    m = statistics.mean(values)
    if len(values) < 2:
        return m, 0.0
    return m, T_CRIT_DF29 * statistics.stdev(values) / math.sqrt(len(values))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def gzip_deterministic(src: Path, dst: Path) -> None:
    """Gzip with mtime=0 and no filename so the archive is byte-reproducible."""
    with dst.open("wb") as f, gzip.GzipFile(fileobj=f, mode="wb", mtime=0) as gz:
        gz.write(src.read_bytes())


async def run_one(rel_yaml: str, seed: int, trace: Path) -> Path:
    cfg = ScenarioConfig.from_yaml(REPO / rel_yaml)
    cfg.seed = seed
    cfg.output.trace = str(trace)
    cfg.metrics = []  # metrics are computed here, not by the runner
    await ScenarioRunner(cfg).run()
    return trace


async def main() -> None:
    assert len(SEEDS) == 30, "T_CRIT_DF29 is hardcoded for n = 30 seeds"
    TRACE_DIR.mkdir(parents=True, exist_ok=True)
    rounds = 10  # task.config.rounds in both YAMLs

    per_run: dict[str, list[dict[str, float]]] = {c: [] for c in CONDITIONS}
    validator_failed_seeds: dict[str, Counter[str]] = {c: Counter() for c in CONDITIONS}
    seed42: dict[str, Any] = {}

    print(f"Running {len(CONDITIONS)} conditions x {len(SEEDS)} seeds ...")
    for cond, rel_yaml in CONDITIONS.items():
        for seed in SEEDS:
            trace = TRACE_DIR / f"{cond}_seed{seed}.jsonl"
            await run_one(rel_yaml, seed, trace)
            events = _events(trace)
            per_run[cond].append({"seed": float(seed), **run_stats(events, rounds)})
            for r in validate_trace(trace, "marketplace"):
                if not r.passed:
                    validator_failed_seeds[cond][r.name] += 1
                    if seed == 42:
                        seed42.setdefault(f"validator_detail_{cond}", []).append(
                            f"{r.name}: {r.detail}"
                        )
            if seed == 42:
                seed42[f"per_product_prices_{cond}"] = per_product_prices(events)
                seed42[f"trace_sha256_{cond}"] = sha256(trace)
                gzip_deterministic(trace, HERE / f"trace_seed42_{cond}.jsonl.gz")
                if cond == "drop05":
                    seed42["stall_forensics_drop05"] = stall_forensics(events, rounds)
        print(f"  {cond}: done")

    metric_names = [k for k in per_run["baseline"][0] if k != "seed"]
    summary: dict[str, dict[str, list[float]]] = {}
    for name in metric_names:
        base = [r[name] for r in per_run["baseline"]]
        drop = [r[name] for r in per_run["drop05"]]
        diff = [d - b for b, d in zip(base, drop, strict=True)]
        summary[name] = {
            "baseline": list(ci(base)),
            "drop05": list(ci(drop)),
            "paired_diff": list(ci(diff)),
        }

    results: dict[str, Any] = {
        "design": {
            "conditions": CONDITIONS,
            "seeds": list(SEEDS),
            "n": len(SEEDS),
            "ci": "mean +/- t(0.975, df=29) * sd / sqrt(30)",
        },
        "summary": summary,
        "validator_failed_seeds": {c: dict(v) for c, v in validator_failed_seeds.items()},
        "seed42": seed42,
        "per_run": per_run,
    }
    (HERE / "results.json").write_text(json.dumps(results, indent=1) + "\n")

    print(f"\n{'metric':<16}{'baseline':>18}{'drop05':>18}{'paired diff':>18}")
    for name in metric_names:
        s = summary[name]
        cells = "".join(
            f"{m:>11.2f} ±{hw:5.2f}"
            for m, hw in (s[c] for c in ("baseline", "drop05", "paired_diff"))
        )
        print(f"{name:<16}{cells}")
    print(
        f"\nvalidator failed seeds (of {len(SEEDS)}): "
        f"{ {c: dict(v) for c, v in validator_failed_seeds.items()} }"
    )
    print(f"seed-42 stall forensics (drop05): {seed42.get('stall_forensics_drop05')}")
    print(f"\nWrote {HERE / 'results.json'} and seed-42 traces (.jsonl.gz)")


if __name__ == "__main__":
    asyncio.run(main())

# sweep.py — sweep message_drop across values x seeds and measure end-to-end delivery.
# Run:  python sweep.py
#
# The question: as we raise the PER-HOP drop probability, how does end-to-end
# delivery fall? Two rival models:
#   Model A (independent drops): delivery = (1-p)^hops  -> smooth, convex.
#   Model B (stall/feedback):    a drop stalls the stage -> worse than (1-p)^hops,
#                                 lumpy, clustered in later rounds.
# We run every (drop, seed), count how many units reach the retailer, and compare.

import asyncio
import csv
import json
from collections import defaultdict
from pathlib import Path

from nest_core.builtin_scenarios import builtin_path
from nest_core.scenario import ScenarioConfig
from nest_core.runner import ScenarioRunner

DROPS = [0.00, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30]   # the one knob we vary
SEEDS = [42, 43, 44, 45, 46]                         # repeats, to separate signal from luck
HOPS  = 3                                            # supplier->manufacturer->distributor->retailer
TMP   = "traces/_sweep_tmp.jsonl"                    # scratch trace, overwritten each run


def delivered_by_round(trace_path):
    """A 'delivered:<round>:...' send means one unit survived all the way to the retailer."""
    by_round = defaultdict(int)
    for line in Path(trace_path).read_text().splitlines():
        if not line.strip():
            continue
        ev = json.loads(line)
        if ev.get("kind") == "send" and str(ev.get("msg", "")).startswith("delivered:"):
            rnd = int(ev["msg"].split(":")[1])
            by_round[rnd] += 1
    return by_round


def run_one(drop, seed):
    cfg = ScenarioConfig.from_yaml(builtin_path("supply_chain"))
    cfg.seed = seed
    cfg.failures.message_drop = drop
    cfg.output.trace = TMP
    cfg.metrics = []                        # we parse the trace ourselves; skip metric computation
    asyncio.run(ScenarioRunner(cfg).run())
    return delivered_by_round(TMP)


def main():
    base = ScenarioConfig.from_yaml(builtin_path("supply_chain"))
    tcfg = getattr(base.task, "config", {}) or {}
    ipr = int(tcfg.get("items_per_round", 3))
    rounds = int(tcfg.get("rounds", 5))
    total = ipr * rounds

    rows = []                                           # CSV: one row per (drop, seed)
    agg = {}                                            # drop -> [delivered totals]
    per_round = defaultdict(lambda: defaultdict(list))  # drop -> round -> [counts]

    for drop in DROPS:
        totals = []
        for seed in SEEDS:
            by_round = run_one(drop, seed)
            delivered = sum(by_round.values())
            totals.append(delivered)
            rows.append({"drop": drop, "seed": seed, "delivered": delivered, "total": total})
            for r in range(1, rounds + 1):
                per_round[drop][r].append(by_round.get(r, 0))
        agg[drop] = totals

    # ---- Table 1: delivery vs drop, observed vs naive (1-p)^3 ----
    print(f"\nSupply-chain delivery vs message_drop   (total={total} units, {len(SEEDS)} seeds each)\n")
    print(f"{'drop':>5} | {'mean deliv':>11} | {'deliv%':>6} | {'(1-p)^3':>7} | {'passed':>6} | {'range%':>9}")
    print("-" * 64)
    for drop in DROPS:
        totals = agg[drop]
        mean = sum(totals) / len(totals)
        pct = 100 * mean / total
        naive = 100 * ((1 - drop) ** HOPS)
        passes = sum(1 for t in totals if t == total)
        lo, hi = 100 * min(totals) / total, 100 * max(totals) / total
        print(f"{drop:>5.2f} | {mean:>7.1f}/{total:<3} | {pct:>5.1f}% | {naive:>6.1f}% | {passes}/{len(SEEDS):<4} | {lo:>3.0f}..{hi:<3.0f}")

    # ---- Tiny ASCII chart: # = observed, . = naive prediction ----
    print("\ndelivery %  0" + "-" * 50 + "100")
    for drop in DROPS:
        obs = 100 * (sum(agg[drop]) / len(agg[drop])) / total
        nai = 100 * ((1 - drop) ** HOPS)
        bar = [" "] * 51
        bar[min(50, round(nai / 2))] = "."
        bar[min(50, round(obs / 2))] = "#"
        print(f"  p={drop:<4} |" + "".join(bar) + f"|  obs={obs:>3.0f}%  naive={nai:>3.0f}%")
    print("  legend:  # observed (mean)   . naive (1-p)^3")

    # ---- Table 2: per-round delivery % (does loss cluster in LATER rounds?) ----
    print(f"\nPer-round delivery %  (mean across seeds, {ipr} units/round)")
    hdr = "  drop |" + "".join(f"  r{r}  " for r in range(1, rounds + 1))
    print(hdr + "\n  " + "-" * (len(hdr) - 2))
    for drop in DROPS:
        cells = "".join(f" {100 * (sum(per_round[drop][r]) / len(per_round[drop][r])) / ipr:>3.0f}%" for r in range(1, rounds + 1))
        print(f"  {drop:>4.2f} |{cells}")

    with open("sweep_results.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["drop", "seed", "delivered", "total"])
        w.writeheader()
        w.writerows(rows)
    print(f"\nWrote {len(rows)} rows to sweep_results.csv  (for the chart in the next step).")


if __name__ == "__main__":
    main()

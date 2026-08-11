"""Seed sweep for the supply_chain message_drop experiment (MAS.665 assessment).

Runs the modified scenario at seeds 1-10, saves one trace per seed,
and writes a summary CSV. The simulator is deterministic, so results
are reproducible byte for byte.
"""
import json
import re
import subprocess
from pathlib import Path

BASE_YAML = Path("supply_chain_drop10.yaml")
OUT_DIR = Path("traces")
OUT_DIR.mkdir(exist_ok=True)

rows = []
for seed in range(1, 11):
    trace_path = OUT_DIR / f"sweep_seed{seed}.jsonl"
    y = BASE_YAML.read_text()
    y = re.sub(r"^seed: .*$", f"seed: {seed}", y, flags=re.M)
    y = re.sub(r"^(\s*trace): .*$", rf"\1: ./{trace_path}", y, flags=re.M)
    sweep_yaml = Path("sweep_tmp.yaml")
    sweep_yaml.write_text(y)

    subprocess.run(["nest", "run", str(sweep_yaml)], check=True, capture_output=True)

    evs = [json.loads(line) for line in trace_path.open()]
    sends = sum(1 for e in evs if e["kind"] == "send")
    drops = sum(1 for e in evs if e["kind"] == "dropped")
    arrivals = sum(1 for e in evs if e["kind"] == "receive" and e["agent"] == "retailer-0")
    rows.append((seed, sends, drops, arrivals))
    print(f"seed {seed}: {drops}/{sends} dropped, retailer received {arrivals}/15")

mean_arrivals = sum(r[3] for r in rows) / len(rows)
print(f"mean arrivals: {mean_arrivals:.1f}/15 ({mean_arrivals/15:.1%})")

summary = Path("seed_sweep_summary.csv")
with summary.open("w") as f:
    f.write("seed,sends,drops,retailer_arrivals\n")
    for r in rows:
        f.write(",".join(map(str, r)) + "\n")
print(f"wrote {summary}")

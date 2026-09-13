# SPDX-License-Identifier: Apache-2.0
"""Test the deadlock model: P(round 1 tallies) = (1-d)^38.

Leader requires votes from ALL 19 followers before tallying. Round 1 needs
19 propose + 19 vote messages delivered = 38 independent survivals.
If round 1 never tallies, the leader never re-proposes -> permanent stall.
"""
from __future__ import annotations
import json, subprocess
from pathlib import Path
from analyze import summary

NEST = str(Path("../.venv/Scripts/nest.exe").resolve())
BASE = Path("base.yaml").read_text()
OUT = Path("drop_out"); OUT.mkdir(exist_ok=True)
TR = Path("drop_traces"); TR.mkdir(exist_ok=True)
DROPS = [0.0, 0.005, 0.01, 0.02, 0.05, 0.10]
SEEDS = range(1, 61)

rows = []
for d in DROPS:
    tallied = 0; n = 0
    for s in SEEDS:
        tag = f"d{str(d).replace('.','')}_s{s}"
        y = (BASE.replace("seed: 42", f"seed: {s}")
                 .replace("message_drop: 0.0", f"message_drop: {d}")
                 .replace("./traces/consensus.jsonl", f"./{TR}/{tag}.jsonl"))
        yp = OUT / f"{tag}.yaml"; yp.write_text(y)
        p = subprocess.run([NEST, "run", str(yp)], capture_output=True, text=True, timeout=120)
        tp = TR / f"{tag}.jsonl"
        if p.returncode != 0 or not tp.exists():
            continue
        sm = summary(tp); n += 1
        if sm["rounds_tallied"] > 0:
            tallied += 1
    obs = tallied / n if n else 0.0
    pred = (1 - d) ** 38
    rows.append({"drop": d, "n": n, "observed_tally_rate": obs, "predicted_(1-d)^38": pred})
    print(f"drop={d:<6} n={n:<3} observed={obs:.3f}  predicted={pred:.3f}", flush=True)

Path("dropsweep.json").write_text(json.dumps(rows, indent=1))
print("WROTE dropsweep.json")

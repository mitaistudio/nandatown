# SPDX-License-Identifier: Apache-2.0
"""Sweep seeds x quorum, record commit outcomes."""
from __future__ import annotations
import json, subprocess, sys
from pathlib import Path
from analyze import summary

NEST = str(Path("../.venv/Scripts/nest.exe").resolve())
BASE = Path("base.yaml").read_text()
OUT = Path("sweep_out"); OUT.mkdir(exist_ok=True)
TR = Path("sweep_traces"); TR.mkdir(exist_ok=True)

def run(quorum: float, seed: int, drop: float):
    tag = f"q{str(quorum).replace('.','')}_s{seed}_d{str(drop).replace('.','')}"
    y = (BASE
         .replace("quorum: 0.667", f"quorum: {quorum}")
         .replace("seed: 42", f"seed: {seed}")
         .replace("message_drop: 0.0", f"message_drop: {drop}")
         .replace("./traces/consensus.jsonl", f"./{TR}/{tag}.jsonl"))
    yp = OUT / f"{tag}.yaml"; yp.write_text(y)
    p = subprocess.run([NEST, "run", str(yp)], capture_output=True, text=True, timeout=120)
    tp = TR / f"{tag}.jsonl"
    if p.returncode != 0 or not tp.exists():
        return {"quorum": quorum, "seed": seed, "drop": drop, "error": p.stderr[-300:] or "no trace"}
    s = summary(tp)
    return {"quorum": quorum, "seed": seed, "drop": drop,
            "committed": s["committed"], "commit_round": s["commit_round"],
            "rounds_tallied": s["rounds_tallied"],
            "accepts": [v[1] for v in s["detail"].values()]}

if __name__ == "__main__":
    drop = float(sys.argv[1]) if len(sys.argv) > 1 else 0.0
    seeds = range(1, 101)
    res = []
    for q in (0.667, 0.8):
        for s in seeds:
            res.append(run(q, s, drop))
        done = [r for r in res if r["quorum"] == q and "committed" in r]
        rate = sum(r["committed"] for r in done) / len(done) if done else 0
        print(f"quorum={q} drop={drop}: commit rate {rate:.3f}  (n={len(done)})", flush=True)
    Path(f"sweep_drop{str(drop).replace('.','')}.json").write_text(json.dumps(res, indent=1))
    print("WROTE", f"sweep_drop{str(drop).replace('.','')}.json")

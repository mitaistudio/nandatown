# SPDX-License-Identifier: Apache-2.0
"""Sweep message_drop rates on the auction scenario. Run from the repo root."""

import json
import os
import subprocess

DROP_RATES = [0.005, 0.01, 0.02, 0.05, 0.25]
SEEDS = range(1, 11)

os.makedirs("experiments/sweep", exist_ok=True)
base = open("scenarios/auction.yaml").read()

for p in DROP_RATES:
    completed = 0
    drops = sends = 0
    for seed in SEEDS:
        y = (
            base.replace("message_drop: 0.0", f"message_drop: {p}")
            .replace("seed: 42", f"seed: {seed}")
            .replace("name: auction", f"name: sweep_{p}_{seed}")
            .replace(
                "trace: ./traces/auction.jsonl",
                f"trace: ./traces/sweep_{p}_{seed}.jsonl",
            )
        )
        path = f"experiments/sweep/s_{p}_{seed}.yaml"
        open(path, "w").write(y)
        subprocess.run(["uv", "run", "nest", "run", path], capture_output=True)

        events = [json.loads(line) for line in open(f"./traces/sweep_{p}_{seed}.jsonl")]
        won = sum(1 for e in events if e["kind"] == "send" and e["msg"].startswith("won"))
        sends += sum(1 for e in events if e["kind"] == "send")
        drops += sum(1 for e in events if e["kind"] == "dropped")
        if won == 5:
            completed += 1

    rate = drops / sends if sends else 0.0
    print(f"drop={p}: {completed}/10 seeds finished all 5 rounds, realized drop rate {rate:.3f}")

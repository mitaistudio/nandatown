# SPDX-License-Identifier: Apache-2.0
"""Extract per-round consensus outcomes from a NEST trace."""
from __future__ import annotations
import json, sys, re
from pathlib import Path

def rounds(trace: Path):
    """Return {round: (result, accepts, total)} from leader 'result:' messages."""
    out = {}
    for line in trace.read_text().splitlines():
        if not line.strip():
            continue
        e = json.loads(line)
        if e.get("kind") != "send":
            continue
        m = re.match(r"result:(\d+):(\w+):(\d+)/(\d+)", e.get("msg", ""))
        if m:
            out[int(m.group(1))] = (m.group(2), int(m.group(3)), int(m.group(4)))
    return out

def summary(trace: Path):
    r = rounds(trace)
    committed = any(v[0] == "committed" for v in r.values())
    return {
        "rounds_tallied": len(r),
        "committed": committed,
        "commit_round": next((k for k, v in sorted(r.items()) if v[0] == "committed"), None),
        "detail": {k: v for k, v in sorted(r.items())},
    }

if __name__ == "__main__":
    for p in sys.argv[1:]:
        s = summary(Path(p))
        print(f"--- {p} ---")
        print(f"  rounds tallied : {s['rounds_tallied']}")
        print(f"  committed      : {s['committed']}  (round {s['commit_round']})")
        for k, (res, a, t) in s["detail"].items():
            print(f"    round {k}: {res:9s} {a}/{t} accepts = {a/t:.3f}")

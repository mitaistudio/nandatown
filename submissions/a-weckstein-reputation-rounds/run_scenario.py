#!/usr/bin/env python3
"""
MAS.665 AI Studio step 2 assignment
Nanda Town scenario
Authors: Andrew Weckstein & Claude Opus 5

Run a scenario, summarise it, validate it, and write an HTML report.
Set SCENARIO / RULES / LABEL below, then:

    python run_scenario.py

Requires nest-core: pip install "nest-core[plugins]"  (Python 3.12+)
Use whichever interpreter has it installed, e.g. .venv/bin/python.
"""

import subprocess
import sys
from pathlib import Path

from nest_core.validators import validate_trace

# ---- custom configs -------------------------------------------------------
SCENARIO = "reputation_r20.yaml"  # "reputation" for built-in default; "reputation_r20.yaml" for changed config
RULES = "reputation"     # validator rule set
LABEL = "test_r20"        # label so runs don't overwrite each other; "baseline" or "test_r20"
# ---------------------------------------------------------------------------

BASE = Path(__file__).resolve().parent  # the folder this script lives in

results = BASE  # outputs land next to this script
trace = results / f"{RULES}_{LABEL}.jsonl"
report = results / f"{RULES}_{LABEL}.html"

# A scenario given as a path is relative to this script's folder, not to whatever
# directory you launched this from. Built-in names pass through unchanged.
scenario = BASE / SCENARIO if SCENARIO.endswith((".yaml", ".yml")) else SCENARIO


def nest(*args) -> None:
    """Run the nest CLI, raising if it fails.

    Invoked through the interpreter running this script, so it works on any
    machine with nest-core installed -- no hard-coded path to a virtualenv.
    """
    sys.stdout.flush()  # keep our prints in order with the CLI's output
    subprocess.run([sys.executable, "-m", "nest_core.cli", *args], check=True)


# -o overrides the output path in the YAML, to avoid clobbering original trace
nest("run", scenario, "-o", trace)
nest("inspect", trace)

for r in validate_trace(trace, RULES):
    print("PASS" if r.passed else "FAIL", r.name, "-", r.detail)

nest("report", trace, "-o", report)
print(f"report: {report}")

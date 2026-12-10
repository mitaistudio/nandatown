"""
MAS.665 AI Studio step 2 assignment
Nanda Town `reputation` scenario: P(validators pass) vs task.config.rounds.

Runs the real simulator for rounds k=1..20 over N seeds, prints the pass rates, and plots
them against a closed-form model derived from the scenario rules (see
reputation_doc_catch_model.md). Needs `nest-core[plugins]` and `matplotlib`.

    python reputation_investigate_pass_probability.py        # ~15 s, writes reputation_investigate_pass_probability.png
"""

import asyncio
import math
import tempfile
from importlib.resources import files
from pathlib import Path

import matplotlib
from nest_core.plugins import PluginRegistry
from nest_core.runner import ScenarioRunner
from nest_core.scenario import ScenarioConfig
from nest_core.validators import validate_trace

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

# ---- custom configs -------------------------------------------------------
ROUNDS = range(1, 21)
N_SEEDS = 100       # seeds per value of rounds; sampling noise is about +/-0.05 at this size
# ---------------------------------------------------------------------------

# Default-parameter constants, from the scenario rules (reputation.py):
H, M = 16, 4        # honest traders, malicious traders
Q = 0.5 / 19        # one trade -> a cheat by one given cheater: picked w.p. 1/19, coin w.p. 1/2


def p_pass(R: int) -> float:
    """P(reputation_scoring passes) = P(no cheater cheated *only* in front of other cheaters).

    A cheater fails the check if none of the 16R honest-initiated trades caught it cheating
    AND at least one of the 3R trades from the other cheaters did. Inclusion-exclusion over
    the 4 cheaters, since one trade can land on only one of them.
    """
    def unwitnessed(s):  # P(each of s given cheaters receives >= 1 cheat from a malicious initiator)
        return sum(math.comb(s, t) * (-1) ** t * (1 - (t - 1) * Q) ** (R * t) * (1 - t * Q) ** (R * (M - t))
                   for t in range(s + 1))
    return 1 - sum((-1) ** (s + 1) * math.comb(M, s) * (1 - s * Q) ** (H * R) * unwitnessed(s)
                   for s in range(1, M + 1))


# The unmodified built-in scenario (what `nest run reputation` uses); only `rounds` and `seed` vary.
base = ScenarioConfig.from_yaml(str(files("nest_core") / "scenarios_builtin" / "yaml" / "reputation.yaml"))
registry, rows = PluginRegistry(), []
with tempfile.TemporaryDirectory() as tmp:
    trace = Path(tmp) / "trace.jsonl"
    for R in ROUNDS:
        passed = {"reputation_scoring": 0, "reputation_warnings": 0}
        for seed in range(N_SEEDS):
            cfg = base.model_copy(deep=True)
            cfg.seed, cfg.output.trace, cfg.metrics = seed, str(trace), []
            cfg.task.config["rounds"] = R
            asyncio.run(ScenarioRunner(cfg, registry=registry).run())
            for r in validate_trace(trace, "reputation"):
                passed[r.name] += r.passed
        rows.append((R, passed["reputation_scoring"] / N_SEEDS, passed["reputation_warnings"] / N_SEEDS))
        print(f"rounds={R:2d}  scoring={rows[-1][1]:.2f}  warnings={rows[-1][2]:.2f}  model={p_pass(R):.3f}")

R = [r[0] for r in rows]
fig, ax = plt.subplots(figsize=(7, 4.2))
ax.plot(R, [p_pass(r) for r in R], "--", color="#2a78d6", lw=2, label="check 1 - exact model (analytically)")
ax.plot(R, [r[1] for r in rows], "o", color="#2a78d6", ms=6, label=f"check 1 - simulated ({N_SEEDS} seeds)")
ax.plot(R, [r[2] for r in rows], "-o", color="#eb6834", lw=2, ms=6, label=f"check 2 - simulated ({N_SEEDS} seeds)")
ax.set(xlabel="task.config.rounds", ylabel="P(validation check passes)", ylim=(0, 1.03), xticks=range(0, 21, 5))
fig.suptitle("Validation check pass/fail probabilities vs. number of rounds", x=0.01, ha="left", fontsize=12)
ax.set_title("reputation scenario, default settings  ·  check 1 = reputation_scoring  ·  check 2 = reputation_warnings",
             loc="left", fontsize=8.5, color="#52514e")
ax.grid(color="#e4e3df"); ax.set_axisbelow(True); ax.legend(frameon=False, loc="lower right")
for side in ("top", "right"):
    ax.spines[side].set_visible(False)
out = Path(__file__).with_name("reputation_investigate_pass_probability.png")
fig.tight_layout(); fig.savefig(out, dpi=150); print("wrote", out)

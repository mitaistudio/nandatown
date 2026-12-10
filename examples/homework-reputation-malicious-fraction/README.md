# Homework: `reputation` scenario — does `malicious_fraction` do anything?

MIT AI Studio / NANDA Town quickstart assignment. Submitted by Akshat Goel
(akshatg7@mit.edu).

## Part A — Running a built-in scenario

```bash
pip install "nest-core[plugins]"
nest doctor          # 7/7 checks passed
nest scenarios list   # auction, consensus, marketplace, reputation, shell_marketplace, supply_chain, voting
nest run reputation
```

I picked **`reputation`**: 16 honest traders, 4 malicious traders, and 1
observer (21 agents total). Honest agents always deliver on trades and
report the outcome to the observer; malicious agents cheat on a coin flip
(`ctx.rng.random() > 0.5`); the observer keeps a running score per agent
(+1 for a good report, −2 for a bad one) and broadcasts a `warning` once an
agent's score drops to ≤ −3.

Baseline run (`seed: 42`, the shipped default):

```
Total events: 665   Messages: 620   Agents: 21   Duration: 0.0 ticks
```

```python
from pathlib import Path
from nest_core.validators import validate_trace
for r in validate_trace(Path("traces/reputation.jsonl"), "reputation"):
    print(("PASS" if r.passed else "FAIL"), r.name, "-", r.detail)
```

```
FAIL reputation_scoring - cheaters not reported: {'malicious-3'}
PASS reputation_warnings - 3 warnings issued, 3 needed
```

Already interesting before touching any config: with the *default* settings
one malicious agent (`malicious-3`) gets lucky enough (or is simply never
the counterparty when it cheats) that it's never reported, so the
`reputation_scoring` validator fails out of the box. `reputation_warnings`
still passes because the 3 agents that *are* caught cross the −3 threshold
correctly. That gap — "detection isn't universal even with an honest
majority" — is what motivated the experiment below.

## Part B — Experiment: `task.config.malicious_fraction`

**File:** [`reputation_experiment.yaml`](./reputation_experiment.yaml) — a
copy of the built-in `reputation` scenario (`nest scenarios cp reputation .`)
with exactly one line changed:

```diff
   task:
     type: reputation
     config:
       rounds: 5
-      malicious_fraction: 0.2
+      malicious_fraction: 0.6
```

Nothing else — same seed (42), same `roles:` block, same `failures:`,
same duration.

### Hypothesis

`reputation.yaml`'s `task.config` exposes `malicious_fraction`, and the
scenario's factory (`packages/nest-core/nest_core/scenarios_builtin/reputation.py:154`)
literally computes `malicious_count = max(1, int(trader_count * malicious_fraction))`.
Tripling the fraction (0.2 → 0.6) should turn 4 of the 20 traders malicious
into 12 of 20. I expected: far more `cheat:` messages, more `bad` reports
reaching the observer, more agents crossing the −3 warning threshold, and
the already-failing `reputation_scoring` validator to fail *harder* (more
undetected cheaters, since more malicious agents means more chances for one
to slip through by luck).

### Result: no change at all

```bash
nest run examples/homework-reputation-malicious-fraction/reputation_experiment.yaml
diff traces/reputation.jsonl traces/reputation_experiment.jsonl   # -> identical, exit 0
```

Event counts, message counts, per-agent send/receive tallies, and the
validator output are **byte-for-byte identical** to the baseline:

```
FAIL reputation_scoring - cheaters not reported: {'malicious-3'}
PASS reputation_warnings - 3 warnings issued, 3 needed
```

Still exactly 4 malicious agents (`malicious-0..3`), not 12.

### Investigation

I expected a knob that changes a probability/count to actually change the
run. It didn't, so I read the factory
([`reputation.py:137-183`](../../packages/nest-core/nest_core/scenarios_builtin/reputation.py)):

```python
trader_count = config.agents.count - 1
malicious_count = max(1, int(trader_count * malicious_fraction))
honest_count = trader_count - malicious_count

if config.agents.roles:                     # <-- this branch wins
    for role in config.agents.roles:
        if role.name == "honest":
            honest_count = role.count
        elif role.name == "malicious":
            malicious_count = role.count
```

`malicious_fraction` **only takes effect when the scenario has no explicit
`agents.roles` list.** The shipped `reputation.yaml` (and my copy of it)
*does* set `roles: [honest: 16, malicious: 4]`, so that block runs last and
silently overwrites whatever `malicious_fraction` computed. The setting is
"supported" (it's read, it's type-checked, it's documented nowhere as
inert) but it's dead code for every scenario that ships with an explicit
`roles:` block — which is all of them, including the one this homework
copies from.

I confirmed this by calling the factory directly, once with the scenario as
shipped and once with `roles` stripped out, everything else identical
(`malicious_fraction: 0.6` in both):

```python
from nest_core.scenario import ScenarioConfig
from nest_core.scenarios_builtin.reputation import reputation_factory

cfg = ScenarioConfig.from_yaml("reputation_experiment.yaml")
agents = reputation_factory(cfg, {})
print(len([a for a in agents if str(a).startswith("malicious")]))  # 4

cfg.agents.roles = None
agents2 = reputation_factory(cfg, {})
print(len([a for a in agents2 if str(a).startswith("malicious")]))  # 12
```

```
WITH roles list, malicious_fraction=0.6    -> 4 malicious agents
WITHOUT roles list, malicious_fraction=0.6 -> 12 malicious agents
```

That's the smoking gun: the fraction math is correct (`int(20 * 0.6) =
12`), it's just unreachable once `roles` is set. So the "surprising"
result is a genuine gotcha for anyone using this scenario as a template —
if you want `malicious_fraction` to actually control the adversary
population, you must delete the `roles:` block rather than just editing
the fraction. Worth a docs note or a validation warning upstream (e.g.
`ScenarioConfig` could warn when both `roles` and a role-derived
`task.config` fraction are set and disagree).

## Part C — What's in this PR

- [`reputation_experiment.yaml`](./reputation_experiment.yaml) — the
  one-line-changed scenario copy described above.
- This README — choice, hypothesis, evidence, and root-cause
  investigation.

### Reproduce it

```bash
git clone https://github.com/projnanda/nandatown.git
cd nandatown
pip install "nest-core[plugins]"
nest run reputation
nest run examples/homework-reputation-malicious-fraction/reputation_experiment.yaml
diff traces/reputation.jsonl traces/reputation_experiment.jsonl   # identical
```

### AI assistance disclosure

I used Claude Code (Anthropic) to: locate the `nandatown` repo, install
and run the scenarios, write and edit the experiment YAML, and read
`reputation.py` to trace why `malicious_fraction` had no effect. The
hypothesis, the choice of scenario/setting, and the interpretation of the
result are mine; Claude ran the commands and pointed me at the exact lines
in the factory function that explain the override behavior.

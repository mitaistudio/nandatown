# Reputation Scenario Experiment

**Scenario:** `reputation` (16 honest, 4 malicious, 1 observer)

**Setting changed:** `task.config.malicious_fraction`, from `0.2` (default) to `0.5`

**Hypothesis:** Increasing the fraction of malicious agents would degrade the observer's ability to detect bad actors, likely non-linearly — reputation/trust systems often hold up fine until malicious density crosses a threshold, then success_rate drops sharply.

**Result:** No change. The baseline run and the modified run produced byte-identical trace files, confirmed with `diff traces/reputation.jsonl traces/my_reputation.jsonl` (no output). Every metric matched exactly: success_rate (1.2143), delivery_rate (121.4%), message_count (620), and per-agent sends/receives.

**Investigation:** I read the scenario source (`nest_core/scenarios_builtin/reputation.py`) to find out why. `reputation_factory` computes `malicious_count` from `malicious_fraction`, but if `agents.roles` is also set in the YAML (which it is by default: 16/4/1), that block unconditionally overwrites the fraction-derived counts. Since `roles` was present in both my baseline and modified configs, `malicious_fraction` was calculated and then silently discarded both times.

**Takeaway:** This is a config-precedence issue, not a rounding or edge-case bug — two settings both claim to control malicious agent count, with no validation or warning when both are supplied. To actually vary malicious density, `agents.roles` counts must be edited directly, since `roles` always wins when present.

**Tools/help used:** Claude (web chat) — used to read NANDA Town docs, plan the experiment, interpret trace/report output, and help draft this README. All commands were run locally by me; the root cause was confirmed by reading the actual source code.

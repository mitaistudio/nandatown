# Experiment: `malicious_fraction` is silently overridden by `agents.roles`

## What I changed and why

Changed `task.config.malicious_fraction` in the built-in `reputation` scenario from 0.2 to 0.5. Nothing else, including `seed: 42`.

I chose this because the scenario declares its malicious population twice: `agents.roles` explicitly creates 4 malicious agents, and `malicious_fraction: 0.2` restates the same 4/20 ratio. Two fields asserting the same fact raised the question of which one the code actually uses.

## Hypothesis

Written before running - see `HYPOTHESIS.md`. I predicted no effect, on the grounds that `roles` drives agent creation and `malicious_fraction` is redundant.

## Result

The traces are byte-identical.

    MD5 (traces/reputation.jsonl) = 6026a4e464ad1a3680ad0d8727e302c1
    MD5 (traces/mal50.jsonl)      = 6026a4e464ad1a3680ad0d8727e302c1

Both runs: 665 events, 620 messages, 283 correlation IDs, 21 agents, identical per-agent send counts.

## Investigation

The prediction was right but the reason was not. `grep -rn "malicious_fraction" nest_core/` shows the field is read, in `scenarios_builtin/reputation.py`:

- line 149: `malicious_fraction = task_config.get("malicious_fraction", 0.2)`
- line 154: `malicious_count = max(1, int(trader_count * malicious_fraction))`

Lines 156-161 then unconditionally overwrite it:

    if config.agents.roles:
        for role in config.agents.roles:
            if role.name == "honest":
                honest_count = role.count
            elif role.name == "malicious":
                malicious_count = role.count

The shipped scenario always defines `roles`, so the computed value is discarded every time. No warning is emitted.

## Confirming the mechanism

`noroles.yaml` is identical to `my.yaml` with the `roles` block removed. With `malicious_fraction: 0.5` and no roles, the fraction takes effect:

    MD5 (traces/reputation.jsonl) = 6026a4e464ad1a3680ad0d8727e302c1
    MD5 (traces/noroles.jsonl)    = 790eaaccdcf8c3fea7a93c0e657d7cd0

Honest agents now run 0-9 instead of 0-15, i.e. `int(20 * 0.5)` = 10 malicious and 10 honest. Traffic drops from 620 to 560 messages and 665 to 605 events, consistent with malicious agents sending fewer messages than honest ones. `unique_pairs` stays at 101 - same topology, less traffic.

## Why this matters

A user tuning `malicious_fraction` gets a byte-identical run and no signal that the value was ignored. For a simulator meant to test how agents behave under declared conditions, a config field that is parsed, used in a real calculation, and then silently discarded is a quiet correctness problem. Either `roles` should take precedence explicitly with a warning, or the two should be reconciled at validation time.

## Files

- `HYPOTHESIS.md` - prediction, written before the run
- `baseline.yaml` - unmodified scenario
- `my.yaml` - `malicious_fraction: 0.5`, roles intact
- `noroles.yaml` - `malicious_fraction: 0.5`, roles removed
- `traces/` - all three trace files
- `*.html` - NEST reports for each run

## AI and other help

I used Claude to decide which setting to change, interpret the trace comparisons. I used Claude Code for git and file organization. I ran every scenario and inspected every output myself, and read the relevant nest_core source directly to find the override.

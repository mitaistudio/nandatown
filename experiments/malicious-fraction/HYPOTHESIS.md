# Hypothesis

I am changing `task.config.malicious_fraction` in the reputation scenario from 0.2 to 0.5, leaving everything else including `seed: 42` untouched.

I expect the run to be unchanged. The scenario declares its malicious population twice: `agents.roles` explicitly creates 4 malicious agents, and `malicious_fraction: 0.2` restates the same 4/20 ratio. The baseline trace confirms that `roles` is what drives agent creation - it produced exactly malicious-0 through malicious-3. My reading is that `malicious_fraction` is redundant with `roles` and is not consulted at runtime, so raising it should have no effect.

Baseline to compare against: 620 messages, 101 unique pairs, 283 correlation IDs, 665 total events, malicious agents sending 9-11 messages against honest agents sending 11-17.

I would be wrong if message counts, unique pairs, or the malicious-versus-honest send distribution shift. That would mean the field governs agent behavior - how often malicious agents defect, or how the observer scores them - rather than population size, in which case `roles` and `malicious_fraction` are answering two different questions rather than the same one twice.

## Result: confirmed

`traces/reputation.jsonl` (malicious_fraction=0.2) and `traces/mal50.jsonl` (malicious_fraction=0.5) are identical event sequences once timestamps are stripped: same 665 events, same 21 starts/stops, 280 sends, 340 receives, 3 broadcasts, and the same four malicious agents (`malicious-0` through `malicious-3`) with the same per-agent send counts (9-11 vs honest 11-17). Raising `malicious_fraction` from 0.2 to 0.5 while `roles` stayed fixed had zero effect on the run.

`traces/noroles.jsonl` (roles removed, malicious_fraction=0.5, 20 agents) produced 10 malicious agents out of 20 - exactly the stated fraction. So `malicious_fraction` is not dead code: it does drive population size, but only when `roles` doesn't already specify it explicitly. When both are present, `roles` wins and `malicious_fraction` is silently ignored rather than validated against it or erroring on the mismatch.

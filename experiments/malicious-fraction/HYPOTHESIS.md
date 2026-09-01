# Hypothesis

I am changing `task.config.malicious_fraction` in the reputation scenario from 0.2 to 0.5, leaving everything else including `seed: 42` untouched.

I expect the run to be unchanged. The scenario declares its malicious population twice: `agents.roles` explicitly creates 4 malicious agents, and `malicious_fraction: 0.2` restates the same 4/20 ratio. The baseline trace confirms that `roles` is what drives agent creation - it produced exactly malicious-0 through malicious-3. My reading is that `malicious_fraction` is redundant with `roles` and is not consulted at runtime, so raising it should have no effect.

Baseline to compare against: 620 messages, 101 unique pairs, 283 correlation IDs, 665 total events, malicious agents sending 9-11 messages against honest agents sending 11-17.

I would be wrong if message counts, unique pairs, or the malicious-versus-honest send distribution shift. That would mean the field governs agent behavior - how often malicious agents defect, or how the observer scores them - rather than population size, in which case `roles` and `malicious_fraction` are answering two different questions rather than the same one twice.

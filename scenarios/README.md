Experiment: Does the number of auction rounds affect outcomes?

Scenario: auction

Setting changed: task.config.rounds — from 5 (baseline) to 1 and 20

Hypothesis: I expected that fewer rounds would cause deals to fail because agents wouldn't have enough time to negotiate. I also expected more rounds to produce more unique interactions between agents — more rounds, more connections.

Results:

Rounds 1 — success_rate: 1.0 — message_count: 114 — unique_pairs: 19
Rounds 5 (baseline) — success_rate: 1.0 — message_count: 570 — unique_pairs: 19
Rounds 20 — success_rate: 1.0 — message_count: 2,280 — unique_pairs: 19

Finding: The hypothesis was wrong on both counts. Success rate stayed at 1.0 across all three configurations — even a single round was enough to complete the auction successfully. Unique pairs also stayed constant at 19 — more rounds did not create new connections between agents. The only thing that changed was message_count, which scaled exactly linearly with rounds.

Surprising finding: The agents solve the auction in round 1 and then repeat the same behavior for every additional round with no added value. This suggests the round parameter only controls how many times agents communicate, not whether they succeed or who they interact with.

Use of AI: Used Claude help me through the simulation and stressing my design of the experiment.
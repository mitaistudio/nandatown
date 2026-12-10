# Reputation under message loss — NANDA Town assessment

**Author:** Elena Zoita (MIT Sloan MBA 2027)
**Scenario:** reputation (16 honest, 4 malicious, 1 observer)
**Setting changed:** `failures.message_drop` 0.0 → 0.3 (exactly one setting)

## Hypothesis
I changed failures.message_drop from 0.0 to 0.3 in order to test how well trust works on a network that is lossy, as the reputation system depends on the agents observing and reporting each other. I assumed that by dropping 30% of messages activity would be somewhat reduced and a few more cheaters would escape detection due to bad behaviour being lost before reaching the observer.

## What I ran
- `nest run reputation` (baseline)
- copied the scenario, changed `failures.message_drop` to 0.3, re-ran it
- ran the built-in `reputation` validators on both traces

## What happened before and after
In the baseline scenario, there were 665 events, 620 messages and 283 correlation IDs. The reputation check passed, with 3 warnings issued of 3 needed, while the scoring check failed with one cheater unreported. In the changed scenario, there were 124 events, 60 messages and 41 correlation IDs, plus 22 dropped events. The warnings check passed, but with 0 issued of 0 needed, and the scoring check failed again, with a different unreported cheater. So the 30% change led to a 90% change in completed messages and only 41 full interactions, indicating the relation is non-linear.

## What surprised me
The 30% drop reducing messages with 90% was surprising, but I've realised it is because of the protocol being multi-step, so one dropped message leads to a whole conversation being dropped, with failures compounding. Secondly, the reputation validator still passed, but that is because 0 warnings were needed, meaning that there were too little interactions to be able to judge anyone. So by dropping messages, the system actually stops accumulating sufficient evidence for reputation to be built upon, while the check remains more of a formality rather than an actual marker of honest agents.

## What I'd build next
Following on the above findings, I would build a validator that flags "formal" passes - meaning it would warn when a check passed only because of the limited number of interactions available.

## Tools / help
I used NANDA Town and the built-in validators, with the environment set up via uv. I also used Claude (Opus 4.8 on High) as a thinking partner to better understand the structure, the available experiments, interpret the traces and validator outputs. I chose the experiment, ran the commands, inspected the output and did the write-ups.

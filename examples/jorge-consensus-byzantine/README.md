# NANDA Town experiment: byzantine agents in consensus

## Scenario
`consensus` (1 leader, 19 followers, quorum-based voting, quorum = 0.667)

## What I changed
`failures.byzantine_agents`: 0.0 → 0.35

## Why I chose it
Consensus requires 2/3 of followers to agree, which by BFT theory means the
protocol should only tolerate up to about a third of the agents misbehaving
before it breaks. 0.35 sits just past that threshold, so it's a meaningful
test of where the protocol's safety margin actually is.

## Hypothesis (written before running)
I expected some fraction of followers to be flagged byzantine and have their
outgoing votes corrupted in transit. Since the leader's code waits for all 19
followers to respond before deciding a round, I predicted the round would
never reach a decision (neither committed nor aborted), rather than reaching
a decision with too few accepts.

## What happened

**Baseline** (`byzantine_agents: 0.0`): 382 events, 342 messages, 1 round
committed. Validators: `consensus_agreement`, `consensus_validity`,
`consensus_no_conflict` all PASS on 1 checked round.

**Modified** (`byzantine_agents: 0.35`): 116 events, 76 messages, 0 rounds
committed. Same three validators all report PASS, but on **0** checked
rounds.

## What surprised me, and how I investigated it
The modified run's validators all say PASS, which looks like success at a
glance, but it's a vacuous pass: PASS because there were 0 rounds to check,
not because consensus worked. That's the opposite of what PASS means in the
baseline.

To understand why 0 rounds committed, I inspected the raw JSONL trace
directly. 7 of 19 followers (follower-1, 4, 7, 9, 11, 12, 13) were flagged
byzantine. Each received the proposal cleanly and sent a vote, but that vote
arrived at the leader corrupted (e.g. `\u0011jM\ufffd\ufffd3...` instead of
`vote:1:accept`). The leader's code silently discards anything that doesn't
parse as `vote:<round>:<choice>`, so only 12 of 19 votes were ever counted.
Since the leader waits for all 19 before deciding, round 1 never resolved,
and no round 2 was ever proposed.

## Tools and help used
Claude (chat, for reasoning through the mechanism and drafting this
writeup), Claude Code (to read the `nest_core` source — specifically
`sim/simulator.py` and `scenarios_builtin/consensus.py` — and to run and
compare both scenario traces), and the NANDA Town quickstart and
writing-a-scenario docs in this repo.

## What I'd build next for NANDA Town
A retry-with-backoff coordination layer for the leader role: instead of
waiting indefinitely for all followers, timeout after N ticks, discard
non-responders from that round's tally, and re-propose with the remaining
set. Right now a single corrupted vote can stall consensus forever, which
doesn't reflect how real leader-based systems degrade.

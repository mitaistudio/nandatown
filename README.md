# Consensus Experiment: Message Drop

## Scenario
Consensus

## What I changed and why
I looked at the code for the consensus scenario and saw that followers vote "yes" about 70% of the time no matter what, and you need about 67% yes votes to pass. That's a close margin. I changed `message_drop` from 0 to 0.15, meaning 15% of messages get lost. My guess was that with votes already close to the pass/fail line, losing some of them would make it harder to reach agreement, so it would take more rounds to succeed, or fail more often, compared to the baseline where it passed immediately.

## What happened
Before, with no dropped messages, the simulation ran 382 events, sent 342 messages, and reached agreement right away in round 1. All 3 checks (agreement, validity, no conflicts) passed.

After turning on 15% message drops, only 98 events happened, way fewer, and agreement was never reached in any of the 5 rounds. I looked at the code and found the reason: the leader waits to hear back from every single follower before deciding anything. If even one vote gets lost, the leader just waits forever, since there's no timeout or backup plan. With 19 followers and a 15% drop rate, losing at least one vote is almost guaranteed, so the whole thing froze.

## What surprised me and how I investigated
Two things surprised me. First, the checks still said "PASS" even though nothing was ever agreed on. That seemed like a good sign at first, but it just meant there was nothing to fail, since no decision was ever made. Second, I noticed every single event in the data was time stamped at 0, which made speed related numbers like latency show as 0 too. I double checked this by printing out several events from the middle of the file, and the timestamps were still 0. That looked broken at first, but turned out to be a separate issue with how the tool records time, unrelated to my experiment. So I based my comparison on whether agreement was reached, not on the broken speed numbers.

## Tools and help used
I used Claude Code as a coding assistant throughout. It helped me install the tool, write terminal commands to run the simulation and check results, and explain the underlying code so I could understand why things were happening. I made the actual decisions myself: which setting to change, what to predict, and how to interpret the results, including catching that the "all passed" result after my change wasn't actually a good sign. I also used the official quickstart guide from the course's GitHub repo.

## What I'd build next
I'd add a timeout to the leader's waiting logic. If it doesn't hear from everyone within a certain time, it should either move forward with the votes it has or try again, instead of waiting forever. Right now, a single lost message can freeze the whole process, which isn't realistic for real world networks where messages get lost all the time. This would make the system more resilient and would let the built in checks actually mean something, instead of just "passing" by default because nothing happened.
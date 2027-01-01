# Hypothesis

Prediction saved before running: 2026-12-31 15:42:10 PST, at commit cd58d758b902d5091d131b85603f1787ad692a11.

I added one fault by delaying the first ballot by five seconds (faults: [ ] became [{action: delay, kind: ballot, nth: 1, delay: 5.0}]). Everything else stayed the same (agents, choices, close_after: 3.0, etc.), so the ballot arrived after the deadline.

I noticed that handle_ballot only checks for double votes or invalid choices before counting a vote. So, I decided to change this setting because I wanted to see if the scenario bases its final result on when the election closes or when the last ballot is counted.

My prediction was that plum would win 2-1, the late ballot would be counted (2-2), and the verdict would still pass.

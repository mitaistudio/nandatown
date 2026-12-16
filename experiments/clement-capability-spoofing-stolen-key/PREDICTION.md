# Prediction — recorded 2026-12-16T09:14:05Z (before running the variant)

Scenario: capability_spoofing_stolen_key (one change vs capability_spoofing: spoofer forge_key_of: shadow -> seller-honest)
Commit: cd58d75 on branch experiment/capability-spoofing-stolen-key

Possible outcomes considered:
1. Honest seller was there first, so the forged key is not accepted (nothing breaks).
2. Spoofer overrides the honest seller, and the scam works.
3. Both are considered legitimate and shown to the buyer; buyer picks the cheapest = the spoofer (quotes 1 cent).

Bet: option 3.

Disclosure: before predicting I had seen the baseline run (sim-caf817e6da97) and Claude's code-reading
remark that the card would "probably still be unverified". I had not run this variant.

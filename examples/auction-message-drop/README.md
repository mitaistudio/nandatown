# Example: Auction message-drop experiment

This experiment tests how a 20% message-drop rate affects auction coordination.

## Part A: The Hypothesis

**What I changed:** Set `failures.message_drop: 0.20` in the auction scenario (baseline is 0.0).

**Why:** The auction protocol requires the auctioneer to receive bids from all bidders before announcing a winner. If 20% of messages are dropped, bidders may not receive the item announcement, and bids may not reach the auctioneer.

**Hypothesis:** With a 20% drop rate, the system will fail to coordinate across all rounds. The success rate will drop significantly, and the auction may not complete.

## Part B: Before and After

**Baseline (no message drop):**
- success_rate = 1.0000 (all rounds completed)
- delivery_rate = 1.0000 (all messages delivered)
- message_count = 570
- Result: 5 rounds completed, winner selected each round

**With 20% message drop:**
- success_rate = 0.5714 (4 out of 7 auctions succeeded)
- delivery_rate = 0.5714 (only 4 out of 7 bids delivered)
- dropped_count = 12 (12 messages were lost)
- message_count = 44 (total messages sent, much lower than baseline)
- Result: Auction stopped after partial first round; protocol broke down

**Evidence:** The metrics show a sharp collapse. Success rate dropped from 100% to 57%, and message traffic dropped from 570 to 44 messages. This is not a small degradation; it is a system failure.

## Part C: Investigation and Surprises

**What surprised me:** I expected the system to degrade smoothly (e.g., 80% success), but instead it failed almost completely. The message count dropped dramatically, suggesting the auction process halted before reaching normal completion.

**How I investigated:**
1. Ran `nest inspect ./traces/auction-message-drop.jsonl` to see the event log
2. Looked at the trace for patterns: saw that bidders sent few messages, and the auctioneer only saw a fraction of bids
3. Checked the YAML config to confirm message_drop was set correctly
4. Compared the two traces side-by-side: the default trace showed smooth back-and-forth between auctioneer and bidders; the message-drop trace showed communication stalling

**Root cause:** The auction waits for all bidders to send bids before declaring a winner. With a 20% drop rate, some bidders never receive the announcement, so they never submit a bid. The auctioneer waits forever (or until timeout), breaking the protocol flow. This is a hard dependency, not a soft degradation.

## Part D: Tools and Help Used

- **GitHub Copilot:** Used to understand the auction.py logic and trace structure
- **Claude (AI coding agent):** Used to help design the scenario YAML file and interpret metrics
- **NANDA Town documentation:** Read `docs/writing-a-scenario.md` to understand failure knobs
- **Python + jq:** Used to parse and analyze trace JSON output
- **MIT AI Studio repo:** Cloned and inspected the actual source code to verify the auction logic

## How to run it

From the repo root:

```bash
nest run ./examples/auction-message-drop/auction-message-drop.yaml
nest inspect ./traces/auction-message-drop.jsonl
```

## Key Takeaway

This experiment reveals that the auction protocol is brittle under network unreliability. A modest 20% message loss is not just a performance issue; it breaks coordination entirely. This is because the protocol has a hard synchronization point: the auctioneer must wait for all bids before proceeding. When messages are lost, that synchronization never completes.

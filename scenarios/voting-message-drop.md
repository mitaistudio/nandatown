Voting Scenario: Message-Drop Experiment

Hypothesis
I followed the lead of the example for the marketplace scenario and chose to change the “message-drop” parameter by 5% in the voting scenario, since I’m just starting out in this world. I honestly wasn’t sure what to expect because I wasn’t familiar with the concept of message-dropping, but thought it might lead to a linear reduction, or perhaps something compounding with each message drop—a 5-15% drop in reliability.
Experiment
I first ran the scenario with no message drops as a baseline (message_drop: 0.0, seed 42), then twice ran a variation with a 5% message-drop rate on two different seeds.
The baseline completed with 185 sends and 185 receives, with no dropped messages. The subsequent rounds dropped 2 and 1 messages, respectively.
In spite of a  delivery rate in line with my expectations (~94%), the  consequences were much more dramatic than I expected—the overall number of messages fell from  185 messages to 34 messages, and 32 on the second pass.
Examining the trace, I found that even a single dropped message seemed to prevent the scenario from  delivering a voting result or playing out through five rounds, so the process was simply truncated after Round 1.
I wasn’t sure this was anywhere near large enough a sample size to reveal the mechanisms in play, but since I am not yet sure how to automate/batch process a more thorough test, redesign, I decided to leave it there. If you were designing a more fully-realized voting scenario, you’d want to build in some kind of contingency for the possibility of dropped messages—a shorthand for anything that can go wrong (undelivered ballot, improperly filled in ballot, ballot from ineligibile voter) and exclude a vote from the final tally.

AI Assistance

I used ChatGPT to talk me through the process: to get my bearings with the Nandatown install, to figure out how to interpret the trace and modify the scenario. I’ve learned from my very modest previous experiments in vibe-coding that getting the set up right matters a lot and that  you need to move in small steps and thoroughly kick the tires of any plan before you execute, because it can be hard to unravel a mistake once you get going.

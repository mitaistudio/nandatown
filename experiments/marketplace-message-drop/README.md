# Marketplace — message drop experiment

## Choice and hypothesis
I changed `failures.message_drop` in the marketplace scenario from 0.0 to
0.05, which drops 5% of messages between buyers and sellers. I picked this
setting because the NANDA Town quickstart doc specifically suggests trying
it, so it felt like a safe, well-supported place to start as I was still
getting familiar with the system. Before running it, my hypothesis was that
a small number of deals would fail because a buyer or seller missed a
message they needed, so I expected metrics like completed deals to drop by
roughly the same 5%, with most of the exchange otherwise unaffected.

## Evidence
Baseline (message_drop 0.0): 1000 total messages sent, 1000 received, 1000
completed buyer-seller negotiations (correlation IDs), 0 drops. Changed run
(message_drop 0.05): only 593 messages sent, 558 received, 593 completed
negotiations, and 35 explicit drops recorded in the trace. The raw drop
rate matched what I set — 35 out of 593 sends, about 6%. But completed
negotiations fell from 1000 to 593, a 41% drop, far more than the 5%
setting alone would suggest. Both traces used the same seed (42), so agent
behavior itself was identical; only the message-drop probability differed.
I confirmed these numbers with `nest inspect` on both trace files rather
than relying on the report summary alone.

## Investigation
I expected the effect to roughly match the 5% drop rate, but completed
negotiations fell 41% instead. To understand why, I had Claude Code read
the marketplace scenario's source file. It turned out the negotiation
logic is strictly reactive: a buyer sends one request, and only after
receiving a reply does it advance to the next round and send again.
There's no retry or timeout anywhere in the code. So a single dropped
message doesn't just lose that message — it silently ends a buyer's entire
remaining negotiation, since nothing prompts it to try again. With up to
10 rounds per buyer and a 5% drop chance each round, most buyers hit a
drop before finishing, which explains the outsized effect. I also noticed
the scenario declares an `alternating_offers` negotiation layer that the
code never calls — it uses its own hardcoded logic instead, so that config
field does nothing.

## Tools and help used
I used Claude (Cowork) to plan the exercise, walk me through setup
(forking, SSH keys, installing nest-core), and help interpret trace/inspect
output. I used Claude Code locally to run terminal commands, edit the
scenario YAML, and — most importantly — read the marketplace scenario's
source code to explain why the drop rate caused a bigger-than-expected
effect. I followed the official NANDA Town quickstart.md and
writing-a-scenario.md docs for the CLI commands and config schema. All
commands were run and inspected by me; Claude helped me understand and
word the results, not fabricate them.

File 1 — filename: assessment/README_assessment.md

# Marketplace scenario: rounds 10 to 7

**Author:** Elizabeth Alarcon
**Scenario:** `marketplace`
**Setting changed:** `task.config.rounds`, `10` to `7`

## What the scenario is

The marketplace scenario simulates 50 buyers and 50 sellers trading goods.
Each buyer is allowed a certain number of tries ("rounds") to buy something.
On each try, it picks a random seller and offers a price. The seller either
says yes (a sale) or no (a rejection). The buyer keeps trying, up to its
limit.

The default setting lets each buyer try up to 10 times. I lowered that to 7,
so each buyer gets fewer tries.

## Hypothesis

Before running anything, I guessed that most buyers already succeed (or
give up) well before their 10th try, so cutting the limit to 7 wouldn't
change how many deals get made. What I didn't know was just how many 
rounds it took for a deal to close. However, from 10 to 7 rounds, I 
expected the deal rate to stay about the same.

## Evidence

| | baseline (10 tries) | experiment (
|---|---|---|
| events | 2200 | 1600 |
| messages | 2000 | 1400 |
| deal rate | 53.2% | 52.3% |
| rejection rate | 46.8% | 47.7% |
| delivery rate | 100% | 100% |
| all checks passed? | yes | yes |

"Deal rate" is the share of buying attempts that ended in a sale.
"Delivery rate" just means every messa(nothing
got lost). "Checks passed" means
the simulation still followed its own same item
twice, and every offer got a response.

My hypothesis held up: the deal rate barely moved, from 53.2% to 52.3%,
well under 1 percentage point. Cutting10 to 7
did not make buyers noticeably worse at closing deals.

What I didn't expect: the total number of messages sent dropped by 30%
(2000 to 1400), and so did the number rings.
Since the deal rate held steady, I didn't think anything else would move.

## Investigation

I asked Claude to help me figure out why the message count dropped so
much if deal-making itself wasn't real

The answer turned out to be simple oncred "rounds" as one buyer and one seller
going back and forth haggling over a price multiple times before settling. 
Instead, each "round" is really just one more attempt, where thseller, gets 
a yes or no, and theneither stops or tries again with a different random 
seller. There's no haggling between the same pair,so every attempt starts
fresh.

That explains the numbers exactly: 50 tempts in
the original run. 50 buyers x 7 tries = 350 attempts in mine. 350 is 70%
of 500 — a 30% drop, which matches they. It's
just fewer attempts being made overall, not buyers or sellers behaving
differently.

It also explains why the deal rate barg how
often an attempt succeeds, not how many deals happen in total. Giving
buyers fewer attempts doesn't change ttempt —
it just means fewer rolls of the dice.

**Takeaway:** my guess about the deal rate turned out right, and for the
reason I expected — deals really do cl average,
in just 1 round), so cutting the limit from 10 to 7 barely mattered. What
I hadn't realized was that "rounds" al: not
just how quickly one deal gets settled, but how many separate attempts a
buyer gets at the market overall. Thated the
30% drop in messages, and it's a separate effect from the deal-rate
question I originally asked.

## Use of AI

I used Claude Code throughout this task, since I'm not technical and don't 
know Python. Claude ran the commands, and explained the results. When I asked why the message
count had dropped, Claude read the actual code behind the scenario to find
the real answer instead of guessing.

My role: which scenario to explore, which setting to
change, how big a change to make, my hypothesis before running it, and
deciding that the message-count drop was worth investigating further.

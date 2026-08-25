# Auction message-drop experiment

I used the built-in Auction scenario to test what happens when messages are
unreliable. I first ran the original scenario as a base case. I then copied the
scenario, changed only the message-drop setting from 0% to 10%, and ran it again
with the same five rounds, 19 bidders, and seed of 42.

## What I completed

- Ran and inspected the original Auction scenario.
- Created a base-case YAML and a 10% message-drop YAML.
- Recorded the trace and generated an HTML report for each run.
- Ran the three Auction validators on both traces.
- Compared the report metrics and counted additional auction-flow events.
- Inspected the dropped messages and the auctioneer logic to understand why the
  first auction did not complete.

| Run | `failures.message_drop` |
|---|---:|
| Base case | 0.00 |
| Message-drop experiment | 0.10 |

## Which setting did you change, why did you choose it, and what was your hypothesis before running it?

I chose to change the message-drop rate to 10% to see measurable effects on
communication flows. I expected delivery to be near, but not exactly, 90%
because of randomness and the finite number of messages. I also expected more
disruption to the auction flow: fewer bids reaching the auctioneer because of
upstream and downstream communication disruption, incomplete result
notifications because messages might not arrive or some bidders might not
participate, and a risk that the highest submitted bid would not be considered
because that bid might never arrive.

## What happened before and after the change?

The baseline sent and received 285 messages, achieved 100% delivery, completed
all five auctions, received all 95 expected bids, and delivered all 95 result
notifications. All validators passed and checked five auctions or items. With
10% message drop, only 34 messages were sent and 28 were received. Six messages
were dropped, producing 82.35% delivery. `auction_all_notified` failed, while
two validators passed but checked zero auctions or items. The trace showed that
four announcements and two bids were lost. Only 15 bids were sent, and 13
reached the auctioneer. The first auction did not complete, so no results were
issued and the following auctions did not start.

The complete comparison is in
[`results/auction-comparison.txt`](results/auction-comparison.txt).

## What surprised you or did not work as expected, and how did you investigate it?

I expected disruption, but not the auction flow to stop during the first round
or delivery to fall to 82.35%. Because only 34 messages were attempted, six
random drops produced a rate below the approximate 90% expectation. I was also
surprised that two correctness validators passed while checking zero auctions
or items. I inspected the dropped JSONL events and found that four bidders
missed the announcement and two bids never reached the auctioneer. I then used
a custom analyzer made with Codex to compare event counts and inspected
`AuctioneerAgent.on_message`. The auctioneer requires all 19 bids and has no
retry or timeout. After receiving only 13, it could not progress.

## What tools and help did you use?

I used Codex as a coding and learning assistant, PowerShell to run and check
commands, and Visual Studio to review inputs and outputs. My strategy was to
compare the two runs, extract key events from the trace, and inspect the
scenario logic to find the cause of the incomplete auction. Codex provided
plain-language explanations, helped inspect JSONL events and source code, and
created a transparent Python analyzer and comparison table. I personally ran
both scenarios, reports, validators, and the analyzer.

## What service or agent would you build next for NANDA Town, and why?

I would build an auction completion monitor. It would check whether every
expected bidder received the announcement, returned a bid, and received the
final result. If something was missing, it would identify the stalled round and
where communication stopped. This experiment showed that correctness
validators can pass when zero auctions finish, so a separate completion check
would make this type of failure easier to detect and understand.

## What this folder contains

| File or folder | Description |
|---|---|
| `README.md` | Summary of the experiment, evidence, and investigation |
| `scenarios/` | The base-case and 10% message-drop YAML configuration files |
| `traces/` | The raw JSONL event record produced by each run |
| `reports/` | The HTML report generated from each trace |
| `results/` | Validator output, analyzer output, and the comparison table |
| `analyze_auction.py` | Python script used to count auction-specific events in a trace |

## How to reproduce the experiment

From this folder, with NEST installed, run:

```powershell
nest run .\scenarios\auction-base-case.yaml
nest report .\traces\auction-base-case.jsonl -o .\reports\auction-base-case-report.html
python .\analyze_auction.py .\traces\auction-base-case.jsonl

nest run .\scenarios\auction-message-drop-10.yaml
nest report .\traces\auction-message-drop-10.jsonl -o .\reports\auction-message-drop-10-report.html
python .\analyze_auction.py .\traces\auction-message-drop-10.jsonl
```

The validator command is:

```powershell
python -c "from pathlib import Path; from nest_core.validators import validate_trace; [print(('PASS' if r.passed else 'FAIL'), r.name, '-', r.detail) for r in validate_trace(Path('traces/auction-base-case.jsonl'), 'auction')]"
```

Replace `auction-base-case.jsonl` with `auction-message-drop-10.jsonl` to check
the experimental trace.

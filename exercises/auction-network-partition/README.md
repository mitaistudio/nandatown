# Auction Under a Network Partition

## TL;DR

I tested whether an auction would continue with fewer participants when half of
its bidders were separated from the auctioneer. I expected fewer bids and a
possibly lower winning price. Instead, nine connected bidders submitted valid
bids, but the auction produced no winner because the auctioneer waited for all
19 bidders. The partition exposed a liveness failure and two validators passed
despite zero completed auctions.

## How I used AI

I used OpenAI Codex as an interactive guide to read and explain the NANDA Town
documentation, compare the built-in scenarios and their baselines, and identify
supported variables. I formed the network-partition hypothesis myself, then
used Codex to validate that it was testable, run the experiment, answer questions
about the results, inspect the trace and relevant implementation, and
pressure-test my interpretation.

## Experiment and hypothesis

I changed exactly one supported setting: `failures.network_partition`. The
auctioneer and bidders 0–8 were placed in one group; bidders 9–18 were placed in
another. The seed, agents, five rounds, and all other settings stayed unchanged.

My hypothesis was that the isolated bidders would not participate, but the
auction would continue with nine bidders and potentially produce a lower winning
price. I also expected the notification validator to fail.

## Evidence

| Result | Baseline | Partition |
|---|---:|---:|
| Completed auctions | 5 | 0 |
| Bids submitted | 95 | 9 |
| Message events | 570 | 46 |
| Dropped messages | 0 | 10 |
| Winners announced | 5 | 0 |

The auctioneer sent the first announcement to all 19 bidders. Ten announcements
were blocked by the partition, while nine connected bidders returned valid bids.
The highest connected bid was 127, but no winner was announced and round two
never began.

## Investigation and learning

The auctioneer only selects a winner after receiving every configured bid:

```python
if len(self._bids) >= self._num_bidders:
```

It expected 19 bids and had no timeout, quorum, or mechanism for excluding
unreachable bidders, so it waited indefinitely.

The validators reported:

```text
PASS auction_winner_highest - checked 0 auctions
PASS auction_single_winner - checked 0 items
FAIL auction_all_notified
```

The two passes were vacuous: there was no incorrect winner because there was no
winner. I learned that safety checks alone do not establish liveness, and that a
64.29% message-delivery rate can conceal a 0% task-completion rate.

## Reproduce

```bash
nest run auction -o ./traces/auction-baseline.jsonl
nest run ./exercises/auction-network-partition/auction.yaml \
  -o ./traces/auction-partition.jsonl
nest inspect ./traces/auction-partition.jsonl
```


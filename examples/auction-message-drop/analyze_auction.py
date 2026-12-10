# SPDX-License-Identifier: Apache-2.0
"""Summarize auction-specific evidence from a NANDA Town JSONL trace."""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path


def message_body(event: dict) -> str:
    """Return the readable message without its simulation signature."""
    return str(event.get("msg", "")).rsplit("|sig:", 1)[0]


def message_type(event: dict) -> str:
    """Return auction, bid, won, lost, or another message prefix."""
    return message_body(event).split(":", 1)[0]


def percentage(numerator: int, denominator: int) -> str:
    if denominator == 0:
        return "N/A"
    return f"{100 * numerator / denominator:.2f}%"


def load_events(path: Path) -> list[dict]:
    return [
        json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()
    ]


def parse_bid(event: dict) -> tuple[str, str, int] | None:
    parts = message_body(event).split(":")
    if len(parts) < 3 or parts[0] != "bid":
        return None
    bidder = str(event.get("agent" if event.get("kind") == "send" else "from", ""))
    try:
        return parts[1], bidder, int(parts[2])
    except ValueError:
        return None


def analyze(path: Path, planned_auctions: int, bidders: int) -> None:
    events = load_events(path)
    event_counts = Counter(str(event.get("kind", "")) for event in events)
    sends = event_counts["send"]
    receives = event_counts["receive"]

    types_by_event = {
        kind: Counter(
            message_type(event)
            for event in events
            if event.get("kind") == kind and event.get("msg")
        )
        for kind in ("send", "receive", "dropped")
    }

    announced_items = {
        message_body(event).split(":")[1]
        for event in events
        if event.get("kind") == "send" and message_type(event) == "auction"
    }

    winners: dict[str, tuple[str, int]] = {}
    for event in events:
        if event.get("kind") != "send" or message_type(event) != "won":
            continue
        parts = message_body(event).split(":")
        if len(parts) >= 3:
            winners[parts[1]] = (str(event.get("to", "")), int(parts[2]))

    notifications_received: dict[str, set[str]] = defaultdict(set)
    for event in events:
        if event.get("kind") != "receive" or message_type(event) not in {"won", "lost"}:
            continue
        parts = message_body(event).split(":")
        if len(parts) >= 2:
            notifications_received[parts[1]].add(str(event.get("agent", "")))

    bids_sent: dict[str, list[tuple[str, int]]] = defaultdict(list)
    bids_received: dict[str, list[tuple[str, int]]] = defaultdict(list)
    for event in events:
        if event.get("kind") not in {"send", "receive"}:
            continue
        parsed = parse_bid(event)
        if parsed is None:
            continue
        item, bidder, amount = parsed
        target = bids_sent if event.get("kind") == "send" else bids_received
        target[item].append((bidder, amount))

    completed = len(winners)
    expected_bids = planned_auctions * bidders
    result_notifications_received = (
        types_by_event["receive"]["won"] + types_by_event["receive"]["lost"]
    )
    expected_result_notifications = completed * bidders
    planned_result_notifications = planned_auctions * bidders
    fully_notified = sum(len(notifications_received[item]) == bidders for item in winners)

    highest_sent_correct = 0
    highest_received_correct = 0
    for item, (_winner, winning_amount) in winners.items():
        sent = bids_sent.get(item, [])
        received = bids_received.get(item, [])
        if sent and winning_amount == max(amount for _, amount in sent):
            highest_sent_correct += 1
        if received and winning_amount == max(amount for _, amount in received):
            highest_received_correct += 1

    print(f"Auction trace: {path}")
    print("=" * 60)
    print("Communication")
    print(f"  messages sent:                 {sends}")
    print(f"  messages received:             {receives}")
    print(f"  messages dropped:              {event_counts['dropped']}")
    print(f"  delivery rate:                 {percentage(receives, sends)}")
    print("  dropped by type:")
    for name, count in sorted(types_by_event["dropped"].items()):
        print(f"    {name:12s} {count}")

    print("\nParticipation and completion")
    print(f"  auctions planned:              {planned_auctions}")
    print(f"  auctions announced:            {len(announced_items)}")
    print(f"  bids expected:                 {expected_bids}")
    print(f"  bids sent:                     {types_by_event['send']['bid']}")
    print(f"  bids received by auctioneer:   {types_by_event['receive']['bid']}")
    print(
        "  planned bid coverage:          "
        f"{percentage(types_by_event['receive']['bid'], expected_bids)}"
    )
    print(f"  auctions completed:            {completed}")
    print(f"  auction completion rate:       {percentage(completed, planned_auctions)}")

    print("\nResult notification")
    notifications_sent = types_by_event["send"]["won"] + types_by_event["send"]["lost"]
    print(f"  result notifications sent:     {notifications_sent}")
    print(f"  result notifications received: {result_notifications_received}")
    print(f"  planned result notifications:  {planned_result_notifications}")
    print(
        "  planned notification coverage: "
        f"{percentage(result_notifications_received, planned_result_notifications)}"
    )
    print(f"  expected after completion:     {expected_result_notifications}")
    print(
        "  notification delivery:         "
        f"{percentage(result_notifications_received, expected_result_notifications)}"
    )
    print(f"  fully notified auctions:       {fully_notified}")

    print("\nWinner correctness")
    print(f"  winners declared:              {completed}")
    print(
        "  highest sent bid won:           "
        + (f"{highest_sent_correct}/{completed}" if completed else "N/A")
    )
    print(
        "  highest received bid won:       "
        + (f"{highest_received_correct}/{completed}" if completed else "N/A")
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Calculate auction-specific measures from a NANDA Town trace."
    )
    parser.add_argument("trace", type=Path, help="Path to an auction JSONL trace")
    parser.add_argument("--rounds", type=int, default=5, help="Planned auction rounds")
    parser.add_argument("--bidders", type=int, default=19, help="Configured bidders")
    args = parser.parse_args()
    analyze(args.trace, args.rounds, args.bidders)


if __name__ == "__main__":
    main()

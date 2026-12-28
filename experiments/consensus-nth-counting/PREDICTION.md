# Prediction (written and committed before running the changed scenario)

## The one change

In the built-in `consensus` scenario, the second fault's `nth` goes from `2` to `3`.
Nothing else changes.

```yaml
  - action: drop
    kind: prepare_ack
    nth: 3   # was 2
```

## Why this setting

The baseline YAML reads as "drop the 1st and the 2nd `prepare_ack`". When I
inspected the baseline's `events.jsonl`, the dropped acks were from acceptor-1
and acceptor-3, the 1st and the **3rd** acks sent, not the 2nd.

Reading `src/nandatown/layers/transport.py` (`_match`), each fault rule keeps
its own counter, and the loop returns at the first rule that matches. Rule 1
claims ack #1, so rule 2 never counts it. Rule 2's "2nd" is therefore the 3rd
ack overall. I want to test whether that reading is right, because it changes
what a scenario author actually asked for.

## Two competing predictions

| Reading of `nth` | Which acks get dropped | Expected outcome |
|---|---|---|
| Global ("the 3rd prepare_ack sent") | #1 and #3, the same as the baseline actually drops | Identical to baseline: retry in round 2, **PASSED**, about 3.5 logical seconds |
| Per-rule counter (what the code says) | #1, then rule 2 waits for ack #4 | Round 1 delivers acks #2 and #3, a quorum of 2. The proposer commits with **no retry**, ack #4 is never sent, and the second fault never fires |

I expect the per-rule reading. If so:

- `quorum_commit`: pass, since there are 2 distinct acks.
- `agreement`: pass, since all 3 acceptors commit v42.
- `fault_recovered`: **fail**, because the validator requires a `proposal_retry`
  and more `prepare` messages than acceptors. Neither will happen.
- Overall verdict: **FAILED**, even though consensus finishes *faster*
  (roughly 1.5 logical seconds sooner) and is arguably healthier.

## What would surprise me

- A PASSED verdict, which would mean my reading of `_match` is wrong.
- Any change to `agreement` or `quorum_commit`.
- A second `message_dropped` event.

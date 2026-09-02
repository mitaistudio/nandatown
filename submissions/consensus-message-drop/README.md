# Consensus under message drop: the leader stalls instead of aborting

MIT AI Studio course task. One built-in scenario, one setting changed, and what the trace showed.

## What I ran

I picked the `consensus` scenario: one leader proposes a value, 19 followers vote, and the leader commits the value if at least two thirds accept, otherwise it re-proposes for up to five rounds. I chose it because quorum voting is the piece of a multi-agent system I would least like to see fail quietly, and the failure knobs in the scenario file map directly onto the thing I wanted to test.

Baseline, seed 42, no failures:

```
nest run consensus
```

The leader took three rounds to commit. Round 1 was voted down at 12 of 19 accepts (12/19 is 63%, just under the 66.7% quorum), round 2 was voted down at 11 of 19, and round 3 committed at 13 of 19. All three validators passed: `consensus_agreement`, `consensus_validity`, `consensus_no_conflict`, each reporting "checked 1 committed rounds". The trace is in `evidence/consensus_baseline.jsonl`.

## The one change

`failures.message_drop` from `0.0` to `0.05`, in `consensus_message_drop.yaml`. Nothing else differs from the built-in file.

Why this knob: a 5% drop rate is the quickstart's own suggestion for the marketplace scenario, and it is a realistic number for a lossy network, so it felt like the right first stress test for a voting protocol rather than something exotic like a partition.

My hypothesis before running: quorum would get a little harder to reach. With 5% of votes missing, I expected the leader to need one or two more rounds on average and maybe to hit the five round limit and abort more often. I expected the validators to keep passing because a dropped accept vote can only make quorum harder, never easier.

## What actually happened

```
nest run consensus_message_drop.yaml
nest inspect traces/consensus_message_drop.jsonl
```

The run finished with 3 `dropped` events, 36 sends, 33 receives, and no `result:` message at all. The leader sent its 19 proposals and then went silent. Looking at the dropped events in `evidence/consensus_message_drop.jsonl`, two of the 19 proposals never reached their followers (follower-13 and follower-17) and one vote from follower-16 was lost on the way back. The leader received 16 votes and stopped there.

The validators still reported PASS on all three checks, this time with the detail "checked 0 committed rounds". Same seed, same summary format, nothing in the output says the protocol never decided anything.

So the protocol did not get slower. It stopped. That was the surprise.

## Investigation

First I read `packages/nest-core/nest_core/scenarios_builtin/consensus.py`. The leader's `on_message` handler has an early return:

```python
if len(self._votes[rnd]) < self._num_followers:
    return
```

The leader only tallies a round after it has heard from every follower. There is no timeout and no "decide on what you have" path. A round has 19 proposals out and 19 votes back, so if any one of those 38 messages is dropped, that round can never reach 19 votes, and because the leader only starts a new round after tallying the current one, the whole run freezes. The `duration: "ticks: 10000"` budget never comes into play because no agent has anything left to do.

Second, I wanted to know whether seed 42 was unlucky or whether this is the normal outcome. If a round dies whenever any of its 38 messages is dropped, the chance of a first round stall should be `1 - (1 - p)^38`, which is about 32% at p = 0.01 and about 86% at p = 0.05. `sweep.py` runs the scenario over many seeds and counts runs where a round was proposed but never decided.

Results (`sweep_20_seeds.txt`, `sweep_100_seeds_drop01.txt`):

| message_drop | seeds | committed | stalled | stalled in round 1 | predicted round 1 stall |
|---|---|---|---|---|---|
| 0.00 | 20 | 20 | 0 | 0 | 0% |
| 0.01 | 20 | 9 | 11 | 8 | 32% |
| 0.01 | 100 | 54 | 46 | 35 | 32% |
| 0.05 | 20 | 2 | 18 | 17 | 86% |

The 100 seed run at 1% landed at 35 first round stalls against a predicted 32, so the back of the envelope holds. The runs that committed despite drops are worth a look (seed 3 at 5%, seeds 8 and 11 at 1%): in every one of them the dropped messages were `result:` announcements, which are sent after the leader has already decided, so they cost nothing. Every run where a proposal or a vote was dropped stalled. There was not a single case of "aborted after five rounds" in any sweep, because a run never survives long enough to use its rounds.

Two things I would flag for the course maintainers, both small. The consensus validators are vacuously true on a stalled trace, so a liveness check (every proposed round eventually gets a result) would make the PASS output mean more. And the leader's all-or-nothing vote gate is the kind of detail a real protocol handles with a timeout; the scenario is honest that it is "a simplified voting protocol, not a full BFT implementation", and this is a good concrete illustration of why that caveat matters.

## What is in this folder

`consensus_message_drop.yaml` is the scenario (built-in consensus with `message_drop: 0.05`). `sweep.py` is the seed sweep, about 80 lines, runs with `python sweep.py` from this directory once `nest` is on your path. The two `sweep_*.txt` files are its output. `evidence/` holds the baseline and changed traces for seed 42.

## Tools and help

I worked with Claude (Anthropic's Cowork mode) as a pair. It ran the install and the scenario commands, wrote the first draft of `sweep.py`, and pulled the message counts out of the traces. The choice of scenario and knob, the hypothesis, the decision to read the leader source when the result made no sense, and the decision to test the `1 - (1-p)^38` prediction with a larger seed sweep were mine. Documentation used: `docs/quickstart.md`, `docs/writing-a-scenario.md`, `CONTRIBUTING.md`, and the `consensus.py` source. No other libraries beyond `nest-core[plugins]`.

## What I would build next

A `liveness` validator plus a `decision_timeout` option for the consensus leader, so a scenario can express "decide on the votes you have after N ticks" and the report can say when a protocol went quiet. Every failure knob in `failures:` is a way to lose messages, and right now the most common result of losing one is silence that looks like success.

# Marketplace: does a corrupted reply fail differently than a lost one?

**Scenario:** `byzantine.yaml` (built-in `marketplace`, one setting changed)
**Setting changed:** `failures.byzantine_agents`: `0.0` → `0.05`

---

## Choice

I first ran the quickstart's suggested experiment — `failures.message_drop` from `0.0` to `0.05` — to learn the tooling. That surfaced something I didn't expect: **a single lost message stalls a buyer permanently.** Buyers who lost one message sent an average of 4.4 requests instead of 10, while every unaffected buyer completed all 10. There is no timeout and no retry.

But that experiment can't explain *why* they stall. Is it the **silence** — nothing ever arrives — or is it any **input the agent can't handle**?

`byzantine_agents` separates those cleanly. A Byzantine agent still sends, so a message *does* arrive; it's just not valid. I used `0.05` to match the drop rate exactly: same 5% dial, different failure mode.

## Hypothesis (written before running)

If stalling is caused by silence, Byzantine agents should **not** stall their counterparties — messages keep arriving, so buyers keep trading. I expected total messages near the baseline **1,000**, well above the drop run's **593**, with bad trades appearing as rejections rather than as missing traffic.

**Falsifier:** if volume collapsed toward ~593, agents stall on *anything* unexpected, not just silence.

## Evidence

| | Baseline | Drop 5% | **Byzantine 5%** |
|---|---|---|---|
| Messages sent | 1,000 | 593 | **720** |
| Messages delivered | 1,000 | 558 | **720** |
| Delivery rate | 100% | 94.1% | **100%** |
| Messages lost | 0 | 35 | **0** |
| Buyers stalled | 0 | 35 | **24 / 50** |
| Throughput vs baseline | 100% | 59% | **72%** |

## Investigation

**The hypothesis was wrong.** Throughput fell to 720 and 24 of 50 buyers stalled.

The decisive detail is that **not one message was lost** — delivery was 100%. Every stalled buyer *had* received a reply. It simply wasn't a usable one.

**So the stall trigger is not silence; it is the absence of a valid response.** Silence and garbage are indistinguishable to these agents — both cause the same permanent hang. This is a broader fragility than the drop experiment revealed, and it means a timeout alone would not fix it: you also need validation with an explicit error path.

To confirm the mechanism rather than infer it, I traced each stalled buyer's last counterparty. They point to exactly **five sellers** — `seller-3`, `seller-26`, `seller-35`, `seller-46`, `seller-47` — precisely `0.05 × 100 = 5` agents. `seller-3` alone stalled 10 buyers: one bad actor disabled 20% of the buyer population.

Two secondary observations:

- **Concentrated failure was more survivable than distributed failure.** Byzantine 5% cost less throughput than random 5% loss (72% vs 59%), because Byzantine damage is confined to buyers who happen to contact one of five fixed bad sellers, whereas random drops threaten everyone.
- **The trust layer did not help.** The scenario runs `trust: score_average`, yet 24 buyers walked into five known-bad sellers and hung. No reputation signal propagated fast enough to protect anyone.

**One anomaly ruled out.** Every run reports `Duration: 0.0 ticks` despite `duration: "ticks: 10000"`. `nest inspect` computes duration as `max_ts − min_ts`, and the simulator writes `ts: 0.0` on every event, so the value can never be non-zero. This is an instrumentation artifact, not early termination — which matters, because it rules out "the run ended early" as an alternative explanation for the reduced throughput.

## Reproduce

```bash
nest run marketplace                 # baseline
nest run byzantine.yaml              # this experiment
nest inspect ./traces/byzantine.jsonl
```

## Use of AI

I used Claude Code throughout, and it did substantial work:

- Diagnosed the environment (`pip` missing; `nest-core` requires Python ≥3.12) and set up a `uv` virtual environment
- Found that `nest dashboard` fails on a pip-only install because `apps/dashboard/index.html` ships only in the git repo
- Wrote the Python scripts that parsed the JSONL traces and produced every number in the tables above
- Read the `nest_core` source to explain the `Duration: 0.0` anomaly
- Drafted this README

Two things worth flagging honestly:

1. **Its first explanation of the drop results was wrong.** It proposed that dropped messages kill multi-turn conversation chains. Checking the trace disproved this — every correlation ID contains exactly two events, so each message is standalone and there are no chains. The real mechanism (buyers stall and forfeit their remaining rounds) came from the data, not the initial theory.
2. **The falsified hypothesis above was genuinely stated in advance**, not written after seeing the result. The prediction of ~1,000 messages was wrong, and I kept it rather than retrofitting one that matched.

I got a few options in place for a setting to investigate from Claude and eventually I decided to go with the stall mechanism.
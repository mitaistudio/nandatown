# `reputation` scenario — precise specification from investigation

Attempt to understand/reconstruct the underlying logic of the `reputation` scenario from source, not from the docs (the docs contain three one-line mentions, one of which is wrong — see §8). Line references are into the clone at `packages/nest-core/nest_core/`.

Drafted by Claude Code.

| What | Where |
| --- | --- |
| Agent rules | `scenarios_builtin/reputation.py` (184 lines) |
| Scenario parameters | `scenarios/reputation.yaml` in the repo == the copy bundled inside the installed `nest-core` package (what `nest run reputation` reads) |
| Simulator (delivery, ordering, RNG, failures, tick cap) | `sim/simulator.py`, `sim/transport.py`, `sim/events.py` |
| Config schema / defaults | `scenario.py` |
| The two validators | `validators.py:834-935`; registry at `validators.py:5563` |

---

## 1. Parameters in the YAML, and whether they do anything

| Key | Default | Live? | What it actually controls |
| --- | --- | --- | --- |
| `seed` | 42 | **yes** | Master RNG. Seeds failure RNG first, then one RNG per agent in creation order. |
| `agents.roles[honest].count` | 16 | **yes** | Number of `HonestAgent`s (`reputation.py:159-160`). |
| `agents.roles[malicious].count` | 4 | **yes** | Number of `MaliciousAgent`s (`:161-162`). |
| `agents.roles[observer].count` | 1 | **no** | Ignored. There is always exactly one observer, `observer-0` (`:164,181`). |
| `agents.count` | 21 | **no** | Only used in a fallback when `roles:` is absent (`:153-155`); `roles:` overrides it. Not validated against the roles sum. |
| `task.config.rounds` | 5 | **yes** | Number of trades each trader *initiates* (`:148`). Not global rounds; not the number of coin flips. |
| `task.config.malicious_fraction` | 0.2 | **no** | Computed (`:149,154`) then overwritten by `roles:` (`:157-162`). |
| `layers.*` (12 entries) | various | **no** | Resolved by the runner, but `reputation.py` never reads `ctx.plugins`. **Verified:** swapping `trust:` to `agent_receipts`, `bonded_trust`, or `parc` (clone env) gives a byte-identical trace (SHA-256 `1d35fc2e…`). In the pip-installed package only `score_average` exists; any other name raises `KeyError: No plugin found`. |
| `failures.message_drop` | 0.0 | **yes** | Simulator-level; see §6. |
| `failures.byzantine_agents` | absent → 0.0 | **yes** | Simulator-level; see §6. |
| `failures.network_partition` | absent | **yes** | Simulator-level; see §6. |
| `duration` | `"ticks: 10000"` | **yes** | Cap on events processed. **Silent truncation** — see §5. |
| `metrics` | success_rate, message_count, agent_count | cosmetic | Which metrics the runner computes. `success_rate` is an alias of `delivery_rate` (`metrics.py:80`). |
| `output.trace` | `./traces/reputation.jsonl` | yes | Overridden by `-o` on the command line. |
| `tier` | 1 | yes | 1 = state-machine agents (deterministic). |

---

## 2. Agent roles

- **21 agents**, created in this order: `honest-0` … `honest-15`, `malicious-0` … `malicious-3`, `observer-0`.
- Creation order matters: each agent's private RNG is seeded from the master RNG *in creation order* (`simulator.py:239`). Reordering or renaming roles changes the trace.
- **Peer list** for every trader = all 20 traders **minus itself** → 19 candidates (`reputation.py:173,178`). The observer is never in anyone's peer list and never initiates anything.
- No agent uses any of the 12 layer plugins. The reputation mechanism is entirely the observer's private dictionary.

---

## 3. Message grammar

Every message is plain text, recorded verbatim in the trace.

| Message | From → To | Meaning |
| --- | --- | --- |
| `trade:<round>:<initiator>` | initiator → one chosen peer | "Let's do business." |
| `deliver:<round>:<responder>` | responder → initiator | Deal honoured. |
| `cheat:<round>:<responder>` | responder → initiator | Took the goods, sent nothing. Malicious agents only. |
| `report:<round>:<subject>:good` or `:bad` | **honest initiator only** → `observer-0` | Testimony about the *responder*. |
| `warning:<round>:<subject>:untrusted` | `observer-0` → broadcast to the other 20 | Public denunciation. |

---

## 4. Agent rules (exact)

### `HonestAgent` (`reputation.py:21-72`)

- **on start:** round := 1; pick a peer uniformly at random (`rng.choice`); send `trade`.
- **on receiving `trade`:** reply `deliver`. **Does not** advance its own round. **Does not** file a report. No limit on how many it answers.
- **on receiving `deliver`:** send `report:…:<sender>:good` to the observer; round += 1; if round ≤ `rounds`, pick a new random peer and send `trade`.
- **on receiving `cheat`:** send `report:…:<sender>:bad` to the observer; round += 1; continue as above.
- **anything else** (`warning:`, garbage): ignored. There is no `warning:` branch — warnings change nobody's behaviour.

### `MaliciousAgent` (`reputation.py:75-110`)

- **on start:** identical to honest.
- **on receiving `trade`:** coin flip — `ctx.rng.random() > 0.5` → reply `cheat`, else `deliver` (`:102`). Exactly 50 %. No memory, no adaptation, no per-agent variation. **One flip per incoming request.**
- **on receiving `deliver` or `cheat`:** round += 1; continue if ≤ `rounds`. **Files no report, ever.**
- **anything else:** ignored.
- Consequence: a malicious agent is a perfectly honest *customer* and a thief only when *serving*. It cannot be scored for the trades it initiates.

### `ObserverAgent` (`reputation.py:113-134`)

- No `on_start`. Never initiates.
- **on receiving `report` with ≥ 4 fields:** `score[subject] += +1` if outcome is `good`, else **−2** (any non-`good` outcome counts as bad).
- If `score[subject] ≤ −3` **and** subject not yet warned: add to `warned` set, broadcast `warning`.
- **One warning per agent, ever. Never revoked**, even if the score later rises above −3.
- **anything else:** ignored.

### Who gets scored

- Only **responders** are scored, only by **honest initiators**. Being cheated is not a mark against the victim.
- A cheat against a malicious agent produces **no report** (malicious initiators don't file).
- An honest agent's score only rises, and only when someone else initiates with it.

---

## 5. Simulator rules that govern the run (`sim/`)

- **Zero latency.** `transport.send` enqueues delivery at `clock.now` (`transport.py:62-71`). Every event in the trace has `ts = 0.0`; `nest inspect` reports "Duration 0.0 ticks". Verified in both traces.
- **Strict FIFO.** The event queue is a min-heap on `(time, sequence)` (`events.py:20-30`). With all times equal, processing is first-in-first-out. The run is a breadth-first cascade: all 20 `on_start` sends are enqueued (in creation order) before any is delivered.
- **Rounds are per-agent and asynchronous.** No global round barrier. An agent advances only when a reply to *its* request arrives.
- **If a reply never arrives, that agent's chain stops permanently** — nothing retries or times out. (Derived from the code; relevant under `message_drop`.)
- **Selection is with replacement.** Any agent may receive 0, 1, or many `trade` requests at once; answering them does not consume its own round. In the baseline, requests received per agent ranged 1–7 (expected 5); in the test run 14–28 (expected 20).
- **Broadcast** = one `deliver` event to each of the other 20 agents; the sender is excluded (`transport.py:93-95`). Hence 3 broadcasts → 60 `receive` events.
- **A tick = one event popped from the queue.** `ticks = 21 starts + 1 per delivered-or-dropped message`. So `ticks = 21 + sends + 20 × broadcasts`. Baseline 361, `rounds=20` 1 221.
- **The 10 000-tick cap truncates silently.** The loop just exits (`simulator.py:313`); `on_stop` fires; nothing is logged. Verified: `rounds=150` completes (8 501 ticks); `rounds=200` stops at 10 000 ticks with agents at round 178 of 200, and the trace contains no indication.
- **Determinism.** `master = Random(seed)`; `failure_rng = Random(master.randint(…))` first; then `agent_rng = Random(master.randint(…))` per agent in creation order (`simulator.py:164,188,239`). Same seed → byte-identical trace. Verified (SHA-256 match).
- **Each agent's RNG stream is shared** between partner choice and (for malicious agents) the coin flip — the draws are interleaved. The marginal cheat probability is still 0.5.
- **Trace events:** `start`, `send` (`to`, `msg`, `corr`), `receive` (`from`, `msg`, `corr`), `broadcast`, `dropped`, `stop`. Message text is stored in clear.

---

## 6. The two validators (exact)

Both read the trace file only. Registry: `validators.py:5563`, key `"reputation"`.

### `validate_reputation_scoring` (`validators.py:834-894`)

- Reads **`send` events only**.
- **Set A** = every agent that sent a message starting `cheat:` (the cheater's own id, field 3).
- **Set B** = every agent named as *subject* of a `report:…:bad`.
- **FAIL** if at least one agent is in A but not in B — i.e. at least one cheater was never
  reported. **PASS** if every cheater received at least one bad report. Detail on failure:
  `cheaters not reported: {…}`.
- **PASS** detail: `checked |B| cheaters, N agents scored`, where N = agents with ≥ 1 report of any kind.
- It **does not use scores**. A scores dict is built, then the loop over it is dead code whose body is `pass` (`:857-863`).
- One bad report is enough. 8 cheats with 1 report passes; 1 cheat with 0 reports fails.
- Counts reports **sent**, not received → under `message_drop` it credits testimony the observer never heard.

### `validate_reputation_warnings` (`validators.py:897-935`)

- Reads **`send` and `broadcast`** events.
- Rebuilds each subject's **final** score from report sends: +1 good, −2 bad (same arithmetic as the observer).
- `should_warn` = subjects with final score ≤ −3. `warned` = subjects of `warning:` broadcasts.
- **FAIL** if at least one agent is in `should_warn` but not in `warned` — i.e. someone ended
  ≤ −3 and was never warned. Detail: `agents at/below -3 not warned: {…}`.
- **PASS** detail: `|warned| warnings issued, |should_warn| needed`. "Needed" means "ended ≤ −3", **not** "is a cheater".
- **One-directional.** It never computes `warned − should_warn`; extra or wrong warnings are invisible. It would pass if all 21 agents were warned.
- **Final vs running score.** The observer warns on the *running* score and never revokes; the validator tests the *final* score. A cheater can be warned at −3 and finish at −2 (happened to `malicious-2` at `rounds=20`).
- **Cannot fail under default settings.** With no drops, a final score ≤ −3 implies the running score passed through ≤ −3, at which point the observer already warned. It can only fail when what was *sent* differs from what the observer *received* (drops, partition, a byzantine observer) or when the observer logic is modified.

### The two checks disagree on what a "cheater" is

- Check 1: *did you send `cheat:`?* — ground truth from the transcript.
- Check 2: *did your final tally end ≤ −3?* — the scoreboard's opinion.
- They diverge for anyone who cheats *and* trades honestly a lot.

---

## 7. What happened in the two runs

| | `rounds: 5` (baseline) | `rounds: 20` (test) |
| --- | --- | --- |
| events / sends / receives / broadcasts | 665 / 280 / 340 / 3 | 2 366 / 1 120 / 1 200 / 4 |
| ticks (of 10 000) | 361 | 1 221 |
| coin flips (trade requests to cheaters) | 21 | 82 |
| cheats, pooled rate | 13 (61.9 %) | 47 (57.3 %) |
| cheats against other cheaters (unwitnessed) | 3 | 8 |
| honest agents reported bad / warned | 0 / 0 | 0 / 0 |
| `reputation_scoring` | **FAIL** — `malicious-3` (1 cheat, against `malicious-1`) | PASS |
| `reputation_warnings` | PASS, "3 issued, 3 needed" | PASS, "4 issued, 3 needed" |
| `delivery_rate` as reported | 121.4 % | 107.1 % |

- Per-cheater realised rates, baseline: 100 %, 83 %, 50 %, 20 % on 4–6 flips each. None significant against a fair coin. `malicious-3`'s 20 % was one head in five flips (p = 0.375), not a low-rate strategy.
- `malicious-2` at `rounds=20`: 8 cheats, 12 good reports, 7 bad → final −2, but warned at report #3 when the running score first touched −3.
- Agents kept trading with warned cheaters at an unchanged rate (e.g. `malicious-0`: 4 requests before its warning, 19 after). The reputation output is inert.
- `delivery_rate > 100 %` is an artifact: it divides `receive` by `send`, and broadcasts produce 20 receives but zero sends (`metrics.py:57-76`). True delivery was 100 % in both runs. Not comparable across runs with different broadcast counts.

---

## 8. Documentation vs code

| Source | Claim | Reality |
| --- | --- | --- |
| `docs/layers/trust.md:25-26` | observer "samples cheat reports probabilistically" | Observer is fully deterministic. The randomness is the malicious agent's coin flip. |
| `README.md` Validators table | "Cheaters get bad reports; agents with score ≤ −3 are warned" | Accurate as far as it goes; omits that check 2 is one-directional and uses final score. |
| `docs/concepts.md:58` | "trust under probabilistically-cheating agents" | Accurate. |
| `docs/writing-a-scenario.md:91` | "Honest + malicious agents; an observer reports cheaters" | Accurate. |

There is no dedicated scenario document. The source file is our initial attempt at documentation.

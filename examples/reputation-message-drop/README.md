# Reputation under message loss: paralysis beats blindness

Step 2 onboarding exercise for MIT AI Studio (MAS.665), Fall 2026.
Author: Jose Garcia Olave.

## Choice

Scenario: the built-in `reputation` scenario (16 honest traders, 4 malicious
traders, 1 observer that aggregates reports and broadcasts warnings).

Single setting changed: `failures.message_drop` raised from `0.0` to `0.2`.
Nothing else in the scenario was modified. The `name`, `description`, and
`output.trace` fields were renamed only so this file can live alongside the
original as a separate scenario.

Why this choice: the baseline run already showed that the reputation system
only sees what victims report. One malicious agent (malicious-3) finished the
baseline unreported because its only cheat targeted another malicious agent,
and cheaters do not file reports. Randomly dropping 20% of all messages
attacks exactly that reporting channel, and the outcome was genuinely
uncertain: would the system fail by losing reports (blindness) or by losing
the activity that generates reports (paralysis)?

## Hypothesis (registered before running)

With `message_drop: 0.2`, paralysis dominates blindness:

1. Total activity collapses far beyond the nominal 20%, because the protocol
   has no timeouts or retries. An agent whose trade or response is dropped
   stalls forever, and every message it would have sent later never happens.
2. Warnings fall from 3 (baseline) to 0 or 1.
3. The dominant mechanism is fewer completed cheats to report, not lost
   reports alone.

## Evidence (seed 42, byte-reproducible; verified by running twice)

| Metric | Baseline (0.0) | Drop (0.2) |
| --- | --- | --- |
| Messages sent | 280 | 79 |
| Messages dropped in transit | 0 | 19 (19.4% of attempts) |
| Cheats executed | 13 | 5 |
| Reports reaching the observer | 80 | 14 |
| Warnings broadcast | 3 | 0 |
| Malicious agents caught | 3 of 4 | 0 of 4 |
| Traders completing all 5 rounds | 20 of 20 | 3 of 20 |

The courier lost only 19 letters, yet total send volume fell 72%. Thirteen of
twenty traders froze in round 1 waiting for replies that never arrived. All
three hypothesis predictions held.

## Investigation: what surprised me

Two things.

First, the validator `reputation_scoring` failed on a different agent for a
new reason. In the baseline, malicious-3 escaped because its victim was
another cheater who never reports. Under message loss, malicious-2 escaped
because its only cheat against an honest trader was dropped in transit: the
victim never learned it was cheated. That is a third impunity mechanism, and
it comes from the network, not from agent behavior.

Second, `reputation_warnings` PASSES on the degraded run with "0 warnings
issued, 0 needed". The validator computes what "should" happen from the
reports that survive in the trace, so destroying the evidence also destroys
the standard the system is judged against. This is a concrete illustration
that these validators are regression signals on trace evidence, not proofs of
protocol correctness. A blind system can pass its own audit precisely because
it is blind.

Honest caveat: this is one run with one seed. Which specific agents freeze or
escape depends on seed 42. The structural finding (cascade collapse plus
evidence-dependent validation) is the defensible part.

## Reproduce

```bash
pip install "nest-core[plugins]"
nest run examples/reputation-message-drop/reputation_message_drop.yaml
nest inspect traces/reputation_message_drop.jsonl
```

Compare against the baseline with `nest run reputation`.

## Tools used

Claude (Fable, Cowork mode) as the working agent: environment setup, running
scenarios, reading traces and validator source, and drafting this README,
with every step reviewed and decided by me. I chose the scenario, the setting,
and the hypothesis after considering and discarding three network_partition
designs whose outcomes turned out to be derivable from the code without
running anything. No code beyond this YAML and README was written.

\# NANDA Town Assessment — Marketplace message\_drop experiment



\*\*Author:\*\* Jey Lee (eternalife0507)

\*\*Scenario:\*\* marketplace

\*\*Setting changed:\*\* `failures.message\_drop`



\## Hypothesis



I expected deal\_rate to fall roughly in proportion to message\_drop, since

higher drop should mean fewer completed negotiations. I tested this by

mapping the parameter to a real bottleneck in my venture (SAiFETY Talk):

weekly near-miss safety reports run at \~10 actual vs. \~200 expected —

roughly a 95% loss rate.



\## Method



Five runs at drop rates 0.0, 0.05, 0.2, 0.5, 0.95, same seed (42),

same scenario file, only `message\_drop` changed each time.



\## Results



| drop rate | delivery\_rate | deal\_rate | message\_count | unique\_pairs | dropped\_count |

|---|---|---|---|---|---|

| 0.00 | 100.0% | 53.2% | 2000 | 467 | 0 |

| 0.05 | 94.1%  | 57.2% | 1151 | 286 | 35 |

| 0.20 | 80.9%  | 53.4% | 474  | 141 | 50 |

| 0.50 | 43.8%  | 32.8% | 128  | 62  | 50 |

| 0.95 | 5.7%   | 4.0%  | 56   | 50  | 50 |



\## What I found



`delivery\_rate` declines linearly with drop rate, as expected.

`deal\_rate` does not. It rises slightly at 0.05 (survivorship bias:

the negotiations that survive uninterrupted are disproportionately the

ones that were already going well), returns to baseline at 0.2, then

collapses at 0.5 and 0.95.



The inflection point sits between 0.2 and 0.5. Below it, enough pairs

survive an entire negotiation uninterrupted that the average holds.

Above it, completing a negotiation requires surviving every round-trip

in a multi-message exchange in a row, and that probability collapses

faster than linearly. `unique\_pairs` shows this clearly: 467 → 286 → 141

→ 62 → 50 — each step folds by roughly half or more.



I confirmed this by comparing `nest inspect` event breakdowns across

runs rather than relying on the summary metrics alone: at drop=0.95,

`send=53` but `receive=3`, meaning most negotiations never got a first

reply.



\## Why this matters for my venture



Mapped to SAiFETY Talk's near-miss reporting bottleneck (\~95% loss

today), this suggests the system has not "somewhat degraded" — it has

crossed a structural failure boundary. Partial fixes (nudging the loss

rate down a little) won't help without retry logic built into the

protocol itself, because the failure mode above the threshold is

qualitatively different from the failure mode below it.



\## Tools and help used



\- `uv run nest run / report / inspect` (NANDA Town CLI)

\- Claude for interpreting metrics, drafting the hypothesis language,

&#x20; and structuring this README

\- VS Code + PowerShell on Windows



\## What I'd build next for NANDA Town



A retry/redelivery layer for the negotiation protocol (e.g.

`alternating\_offers`) that distinguishes "message lost" from

"counterparty declined," so a single dropped message doesn't silently

terminate an entire negotiation. This maps directly to what my venture

needs for field-safety signal capture.


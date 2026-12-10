# `reputation` — probability all cheaters are caught, as a function of `rounds`

Script: `reputation_investigate_pass_probability.py` (the formula, a simulator sweep, and the figure).
Derived from the rules in [`reputation_doc_scenario_spec.md`](reputation_doc_scenario_spec.md).
Default parameters: 16 honest, 4 malicious, 19 peers per trader, cheat probability 1/2,
no failures injected.

## Ingredients

- Every trader completes exactly R rounds (every request gets a reply), so there are
  **16R honest-initiated trades** and **4R malicious-initiated trades**.
- One trade lands on a specific cheater *m* with probability 1/19, and *m* cheats with
  probability 1/2 → a given trade produces a cheat by *m* with probability **q = 1/38**.
- A cheat is **witnessed** (reported `bad`) only if the initiator was honest.
- The validator `reputation_scoring` fails on *m* only if *m* cheated at least once and
  **none** of those cheats was witnessed — i.e. *m* cheated only against other cheaters.

## Formulas

For a set of *s* cheaters:

- P(no witnessed cheat on any of them) = (1 − s·q)^(16R)
- P(each of them receives ≥ 1 unwitnessed cheat) =
  Σ_{t=0}^{s} C(s,t)(−1)^t · (1 − (t−1)q)^(Rt) · (1 − tq)^(R(4−t))
  (inclusion–exclusion; a malicious initiator never picks itself)

The two families are independent (honest picks vs. malicious picks, disjoint coin flips), so

- **P(validator PASS)** = 1 − Σ_{s=1}^{4} (−1)^(s+1) C(4,s) · (1 − s·q)^(16R) · [each of s gets an unwitnessed cheat]
- **P(all 4 receive a bad report)** = 1 − Σ_{s=1}^{4} (−1)^(s+1) C(4,s) · (1 − s·q)^(16R)
- Expected bad reports per cheater = 16R/38 ≈ 0.42 R

## Results

| R | honest trades | E[bad reports / cheater] | P(validator PASS) | P(all 4 reported) |
| --- | --- | --- | --- | --- |
| 1 | 16 | 0.42 | 0.811 | 0.011 |
| 2 | 32 | 0.84 | 0.768 | 0.100 |
| 3 | 48 | 1.26 | 0.781 | 0.263 |
| 5 | 80 | 2.11 | **0.852** | **0.600** |
| 8 | 128 | 3.37 | 0.939 | 0.874 |
| 10 | 160 | 4.21 | 0.969 | 0.945 |
| 14 | 224 | 5.89 | 0.993 | 0.990 |
| 20 | 320 | 8.42 | **0.9994** | 0.9992 |

Smallest R with P(PASS) ≥ 95 %: **9**. With P(PASS) ≥ 99 %: **14**.

## Monte Carlo validation (real simulator, 100 seeds per R, 2 000 runs)

`reputation_investigate_pass_probability.py` sweeps rounds 1–20 and records how often each validator
passes; the figure `reputation_investigate_pass_probability.png` overlays the model.

| R | model P(PASS) | simulated P(PASS) | simulated `reputation_warnings` |
| --- | --- | --- | --- |
| 1 | 0.811 | 0.73 | 1.00 |
| 2 | 0.768 | 0.78 | 1.00 |
| 3 | 0.781 | 0.79 | 1.00 |
| 5 | 0.852 | 0.88 | 1.00 |
| 8 | 0.939 | 0.97 | 1.00 |
| 10 | 0.969 | 0.95 | 1.00 |
| 15 | 0.995 | 1.00 | 1.00 |
| 20 | 0.999 | 1.00 | 1.00 |

Model and simulation agree to within sampling noise (about ±0.05 at 100 seeds); an
earlier 200-seed run placed every simulated rate inside the model's 95 % interval.
`reputation_warnings` passed in all 2 000 runs.

## What it says about the two runs

- At the default **R = 5**, the validator fails about **15 % of the time** purely by
  chance. Seed 42 landed in that 15 %. 
- P(PASS) is **non-monotonic** at small R: it *dips* from R=1 to R=2 (0.811 → 0.768)
  before climbing. At R=1 most cheaters never cheat at all, which the validator does
  not penalise. Adding rounds first creates more unwitnessed cheats than witnessed ones.
- At **R = 20**, P(PASS) ≈ 0.9994. The test run's PASS was essentially guaranteed.
- "All four receive a bad report" is a much stricter event than "validator passes"
  (0.60 vs 0.85 at R=5): the gap is cheaters who never cheated in front of anyone and
  also never cheated at all.

## Assumptions (all hold under the default YAML; break under `failures`)

- No dropped messages, so every chain completes R rounds.
- R small enough not to hit the 10 000-tick cap (R ≲ 176).
- Partner choice uniform with replacement; coin flips independent, p = 1/2. These attributes were confirmed with review of scenario underlying code.

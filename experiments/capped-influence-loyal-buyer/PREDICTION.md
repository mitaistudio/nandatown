# Prediction (written before running the changed scenario)

Recorded: 2026-12-17T11:24:38-05:00, before `rounds: 3` was run.

Scenario: `capped_influence` (seed 42), trust layer `reputation.capped.v1`.
Change: `buyer-1.config.rounds` 1 -> 3. Everything else held fixed.

Baseline already observed (run `sim-7016f07a289b`): final score of
`seller-honest` = 1; the slanderer's five bad receipts all had `delta: 0`.

Prediction (original, in French):

> Je pense que la note ne va pas changer car le programme va bloquer le bon
> acheteur de faire bouger la note de plus de 1 point, ce qui efface le poids
> de la fidélité.

Translation: the final score will not change (stays 1), because the cap stops
the honest buyer from moving the score by more than one point, which erases
the weight of loyalty.

Opinion: a loyal customer should carry more weight in the rating.

## Amendment (2026-12-17, after the first changed run)

The first changed run used `rounds: 3`. It did not reach a score: the run
crashed with `PaymentError: buyer-1 lacks 3590` on the third purchase
(10000 cents covers only two purchases of 3590) and wrote no evidence bundle.
That crash is kept as a separate follow-up (`followup_rounds3.yaml`).

The tested change is therefore `rounds` 1 -> 2 (affordable: 2 x 3590 = 7180).
The prediction above is unchanged and applies as written: the score stays 1.
I had not seen any `rounds: 2` output when this amendment was written.

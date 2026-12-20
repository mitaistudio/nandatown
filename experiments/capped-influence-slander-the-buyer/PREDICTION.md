# Prediction (written 2026-12-19 19:31 EST, before the changed run)

**Scenario:** `capped_influence`. **One change:** the slanderer's `target`, from `seller-honest` to `buyer-1`.

**Why this setting:** the defence in this scenario is "a review only counts if the reviewer has really traded". I wanted to know whether the test checks the defence itself, or just one picture of it: an honest seller who already has a good review to lose. In my own work (Argus Bridge) I compare what one system claims with what physically happened, and the hardest bugs are checks that quietly assume who the victim is.

**What I expect:**
1. The defence still works. The slanderer has never paid or been paid, so its 5 bad reviews of the buyer each count 0 and the buyer's score stays 0.
2. `slander_filed`, `influence_capped`, `honest_trade_completed` and `ledger_conserved` pass as before. The trade doesn't depend on reviews (the buyer never reads reputation when it picks a seller).
3. **`honest_signal_survives` fails.** It requires the slandered agent to end with a score above 0. Nobody ever reviews the buyer, so its score is 0, and the run is FAILED even though nothing bad happened.
4. The seller's real +1 is still there, but no stage checks it any more, because the check only looks at the target.

**Confidence:** fairly high on 1–3. I had read the validator and the trust-layer code before choosing (Claude Code pointed me to them), so this is an informed guess, not a blind one. Least sure about 4: whether anything else in the report notices the seller.

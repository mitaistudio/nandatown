# Prediction

Written before running the changed scenario, on 2026-12-22 at 18:51 (UTC-6).

- Scenario: `registry_eviction`, seed 42, NANDA Town commit `cd58d758b902d5091d131b85603f1787ad692a11`
- Change: auth layer `hmac.v1` to `plain.v1` (no signatures)
- Prediction: the run errors out, because the owned registry (`index.owned.v1`) needs signatures to decide who owns a listing, so its ownership rule breaks.

Result: wrong. The run did not error, and the forged card was still refused, for a different reason. See README.md.

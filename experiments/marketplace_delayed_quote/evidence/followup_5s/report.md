NANDA Town System Fitness Report
========================================
Run:       sim-4895d7825bf0
Scenario:  marketplace_delayed_quote_5s_check (seed 42)
Faults:    duplicate delivery, delay quote_response
Agents:    seller-a (seller), seller-b (seller), buyer-1 (buyer)
Releases:  evaluator lab-0.2.6, nandatown 0.2.0, python 3.13.5
Duration:  5.7 logical seconds, deterministic
Verdict:   PASSED
Rerun:     nandatown run /Users/isaachuang/.gemini/antigravity/brain/7d4647c4-f667-4687-983a-c22ff46068d6/scratch/check_delay_5s.yaml --seed 42

The journey: bring, connect, attempt, disrupt, inspect, improve.

Stages (each one a separate claim with its own failure boundary):
  discovery             Passed               cards published and peers found through the index [ev-7, ev-10, ev-13, ev-14, ev-15, ev-43]
  negotiation           Passed               offers alternated to an agreed price inside bounds [ev-4, ev-22, ev-23, ev-26, ev-29, ev-47, ev-48, ev-51]
                        note: two configured negotiations have bounded integer acceptances
  settlement            Passed               money moved only through recorded escrow [ev-4, ev-22, ev-23, ev-26, ev-29, ev-30, ev-31, ev-36]
                        note: two orders match their negotiations and exact escrow settlements
  duplicate_recognized  Passed               the participant recognized work it already handled [ev-34, ev-42]
  reputation            Passed               receipts drove the public score [ev-39, ev-38, ev-63, ev-62]
                        note: recorded receipt claims and reference score arithmetic agree; claim truth and reporter authority are not tested
  memory_reuse          Passed               a remembered counterparty replaced a fresh lookup [ev-40, ev-64]
  ledger_conserved      Passed               money was conserved across every movement [ev-30, ev-36, ev-55, ev-60]
                        note: 10000 cents conserved across every movement
  privacy               Passed               declared private fields never left the run [ev-66]
                        note: fields ['budget_cents'] never left the run

Events recorded: 66. Intents recorded: 24.
This result applies only to the named agents, releases, scenario, failure, evaluator, and time window.
One run is one scoped observation, not a certificate.
Improve: fix what failed and rerun the same profile.

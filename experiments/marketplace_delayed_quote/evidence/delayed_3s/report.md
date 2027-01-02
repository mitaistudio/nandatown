NANDA Town System Fitness Report
========================================
Run:       sim-f638174745c2
Scenario:  marketplace_delayed_quote (seed 42)
Faults:    duplicate delivery, delay quote_response
Agents:    seller-a (seller), seller-b (seller), buyer-1 (buyer)
Releases:  evaluator lab-0.2.6, nandatown 0.2.0, python 3.13.5
Duration:  4.3 logical seconds, deterministic
Verdict:   FAILED
First broken stage: reputation (expected the winning seller to end with reputation 2 from two good receipts)
Rerun:     nandatown run /Users/isaachuang/Downloads/test-town/nandatown-fork/experiments/marketplace_delayed_quote/marketplace_delayed_quote.yaml --seed 42

The journey: bring, connect, attempt, disrupt, inspect, improve.

Stages (each one a separate claim with its own failure boundary):
  discovery             Passed               cards published and peers found through the index [ev-7, ev-10, ev-13, ev-14, ev-15, ev-43]
  negotiation           Passed               offers alternated to an agreed price inside bounds [ev-4, ev-22, ev-23, ev-26, ev-29, ev-48, ev-49, ev-52]
                        note: two configured negotiations have bounded integer acceptances
  settlement            Passed               money moved only through recorded escrow [ev-4, ev-22, ev-23, ev-26, ev-29, ev-30, ev-31, ev-36]
                        note: two orders match their negotiations and exact escrow settlements
  duplicate_recognized  Passed               the participant recognized work it already handled [ev-34, ev-42]
  reputation            Failed               receipts drove the public score [ev-39, ev-38, ev-64, ev-63]
                        note: expected the winning seller to end with reputation 2 from two good receipts
  memory_reuse          Passed               a remembered counterparty replaced a fresh lookup [ev-40, ev-65]
  ledger_conserved      Passed               money was conserved across every movement [ev-30, ev-36, ev-56, ev-61]
                        note: 10000 cents conserved across every movement
  privacy               Passed               declared private fields never left the run [ev-66]
                        note: fields ['budget_cents'] never left the run

Events recorded: 66. Intents recorded: 24.
This result applies only to the named agents, releases, scenario, failure, evaluator, and time window.
One run is one scoped observation, not a certificate.
Improve: fix what failed and rerun the same profile.

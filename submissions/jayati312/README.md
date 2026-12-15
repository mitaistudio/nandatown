# Operational Resilience of Autonomous AI Supply Chains

## 1. Scenario Selection

I selected the supply chain scenario to understand how autonomous AI agents coordinate procurement, production and financial settlement under operational disruptions. From a business leadership perspective, understanding system resilience is essential for evaluating enterprise AI adoption.

## 2. Hypothesis

Before running the modified simulation, the hypothesis was that a fivefold increase in supplier delivery delay would extend overall fulfillment time without compromising supplier selection, assembly sequencing or financial integrity.

## 3. Experimental Design

The primary experiment changed exactly one configuration parameter:

- Supplier delivery delay: 1.0 to 5.0
- Random seed: 42 (unchanged)
- Participating agents: 6 (unchanged)
- All other configuration settings remained unchanged.

A separate follow-up investigation replaced the baseline delay fault with a duplicate delivery fault.

## 4. Experimental Results

| Metric | Baseline | Increased Delay | Duplicate Delivery |
|---|---:|---:|---:|
| Completion time | 3.4 | 7.4 | 2.4 |
| Events | 71 | 71 | 72 |
| Intents | 36 | 36 | 36 |
| Procurement cost | $7.50 | $7.50 | $7.50 |
| Procurement | Passed | Passed | Passed |
| Milestones | Passed | Passed | Failed |
| Assembly order | Passed | Passed | Passed |
| Customer settlement | Passed | Passed | Passed |
| Ledger conservation | Passed | Passed | Passed |
| Verdict | PASSED | PASSED | FAILED |

All time measurements represent logical simulation seconds.
Privacy was not tested.

The primary experiment supported the hypothesis. Completion time increased by 117.6%, while all five evaluated system checks remained successful.

## 5. Investigation

The unchanged event and intent counts prompted further investigation.

Supplier selection remained unchanged at 1.6 seconds. Wheel supplier settlement remained at 1.8 seconds, while axle supplier settlement shifted from 2.8 to 6.8 seconds.

Assembly, customer delivery and final settlement were consequently delayed by exactly four seconds.

Relevant evidence: ev-43, ev-46, ev-55, ev-60, ev-64, ev-66 and ev-67.

This suggests that the system tolerated the disruption by waiting rather than actively mitigating the bottleneck.

### Follow-up: Duplicate Delivery

The follow-up experiment changed only the baseline fault action from delay to duplicate.

Events increased from 71 to 72, while intents remained unchanged at 36.

The axle delivery message m-8 was received twice, as recorded in ev-54 and ev-64. However, only one axle payment of $4.50 was recorded in ev-55.

Surprisingly, the overall verdict was FAILED.

Inspection of src/nandatown/sim/validators.py revealed that milestone validation requires both escrow settlement and a message_delayed event.

Because the follow-up experiment replaced delay with duplication, the second condition was not satisfied despite successful recorded payments.

This indicates a scenario-specific evaluation limitation rather than a demonstrated financial transaction failure.

The original validator was left unchanged.

## 6. Strategic and Leadership Implications

The experiments highlight three dimensions of enterprise AI adoption: operational efficiency, transactional resilience and evaluation integrity.

A system can maintain transactional correctness while experiencing significant performance degradation. Conversely, an evaluation framework can report failure even when the observed business transactions complete correctly.

Business leaders must establish appropriate service-level objectives, validate performance indicators, challenge underlying evaluation assumptions and maintain appropriate human oversight.

The key takeaway is that effective AI governance requires evaluating both autonomous systems and the mechanisms used to assess them.

## 7. Limitations

The experiments used deterministic scripted agents, a single random seed and a simplified supply chain.

The findings demonstrate behavior under specific controlled conditions rather than general enterprise readiness.

## 8. Reproducibility and Evidence

NANDA Town version: 0.2.0
Evaluator version: lab-0.2.6
Python version: 3.14.2
Random seed: 42

Baseline run: sim-5e1f2eac0eb1
Increased-delay run: sim-85056537c9ac
Duplicate-delivery run: sim-61c1f1ca8586

Baseline command:

    nandatown run supply_chain --seed 42

Primary experiment:

    nandatown run submissions/jayati312/supply_chain.yaml --seed 42

Follow-up experiment:

    cp src/nandatown/sim/scenarios/supply_chain.yaml /tmp/supply_chain_duplicate.yaml
    sed -i 's/action: delay/action: duplicate/' /tmp/supply_chain_duplicate.yaml
    nandatown run /tmp/supply_chain_duplicate.yaml --seed 42

All three evidence bundles were successfully verified. Their hashes matched and the evaluator reproduced the recorded results.

The hypothesis was discussed before running the primary experiment, but the README was inadvertently left empty during the initial commit. This documentation was completed after the experiments.

## 9. AI and External Assistance

ChatGPT assisted with environment setup, experimental options, hypothesis formulation, terminal commands, source code inspection, evidence interpretation and README drafting.

My spouse also assisted with technical execution.

All reported experimental results are based on actual NANDA Town simulation outputs.

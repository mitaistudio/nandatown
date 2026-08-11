# Supply chain under message loss experiment

**Author**: Dee Dong (deedong@mit.edu) - MAS.665 NANDA Town assessment

## What I changed

I changed `failures.message_drop` from `0.0` to `0.1`. I chose this setting because the scenario source shows a strict four-agent pipeline with no acknowledgment or retry logic at any stage, so every dropped message is a permanent loss and losses compound across step. My hypothesis was that approximately (0.9)³ = 72.9% of the 15 items would reach the retailer, which is about 11 of 15, with drops spread ~evenly across the three steps and visible variance at this sample size.

## Hypothesis before the run

Since scenario source code contains no retry or acknowledgment logic, the supplier sends all items in `on_start` and ignores any replies, so every dropped message would be a permanent loss. Given that each item goes through three steps, I predicted that approximately $(1-0.1)³ = 72.9\%$ of items would reach the retailer, so about 11 of 15. This drop would also spread roughly evenly across steps. 

I also expected visible variance because the limited sample size (15).

## Results

- The baseline run produced 60 sends and 60 receives, achieving a delivery rate of `1`, and the validators passed too.
- The modified run produced 45 sends, 36 receives, and 9 drops; 8 of 15 items reached the retailer (`53.3%`), and `delivery_rate` and `success_rate` both fell to `0.8`. The validator `supply_chain_no_lost` failed with `"7 of 15 materials not delivered,"` and round 4 lost all 3 of its items. The validator `supply_chain_pipeline` still passed, which shows that the drops are losses rather than protocol violations.

## What surprised me and how I investigated it

The observed drop rate was 9 of 45 sends (`20%`), double the configured `10%`, and arrivals were 8 rather than the predicted 11. 

I first suspected that the simulator applied the drop probability twice per message. But after reading `sim/simulator.py`, I ruled that out since `_should_drop` has a single call at delivery. 

I then tested the seed. Checking seeds from 1 through 10 produced a mean of 10.3 of 15 arrivals (`68.7%`), which is consistent with the `(0.9)³` prediction, and seed 8 also produced 8 of 15. So this outcome is very likely because of the seed 42. 

| Seed | Sends | Drops | Drop rate | Retailer arrivals | Arrival rate |
|------|-------|-------|-----------|-------------------|--------------|
| 1    | 51    | 7     | 13.7%     | 10 / 15           | 66.7%        |
| 2    | 48    | 5     | 10.4%     | 10 / 15           | 66.7%        |
| 3    | 51    | 6     | 11.8%     | 11 / 15           | 73.3%        |
| 4    | 51    | 7     | 13.7%     | 10 / 15           | 66.7%        |
| 5    | 56    | 3     | 5.4%      | 13 / 15           | 86.7%        |
| 6    | 48    | 7     | 14.6%     | 9 / 15            | 60.0%        |
| 7    | 53    | 5     | 9.4%      | 11 / 15           | 73.3%        |
| 8    | 43    | 9     | 20.9%     | 8 / 15            | 53.3%        |
| 9    | 49    | 7     | 14.3%     | 10 / 15           | 66.7%        |
| 10   | 55    | 5     | 9.1%      | 11 / 15           | 73.3%        |
| **Mean** | 50.5 | 6.1 | 12.1%   | **10.3 / 15**     | **68.7%**    |

## What I learned

I learned two things:

- **The first about the protocol**. Reliability is a property that must be designed into the protocol just like how any internet protocol is designed if reliability is crucial (UDP vs TCP/IP). Because no stage acknowledges or retransmits messages, a 10% per-message drop rate compounded into a 47% end-to-end loss rate in my run, and the mean case across ten seeds still loses roughly a third of confirmed deliveries across four steps. Any layer that sits above delivery inherits this problem too. 

- **The second about the method**. A seeded run is reproducible, but it remains a single run from a distribution. Characterizing a protocol under failure therefore requires multiple seeds or a larger sample, and the reproducibility that determinism provides is not a substitute for that repetition.

## AI and tool disclosure

I used Claude. Claude read the repository MD files and scenarios to help me understand what’s expected and what’s needed. I ran the baseline and modified scenarios myself, saved the traces and reports, ran the validators, and wrote the assessment README.md.

## Reproduction
```
pip install "nest-core[plugins]"

nest run supply_chain                          # baseline

nest run ./supply_chain_drop10.yaml            # modified run (this folder)

python -c "
from pathlib import Path
from nest_core.validators import validate_trace
for r in validate_trace(Path('traces/supply_chain.jsonl'), 'supply_chain'):
    print(('PASS' if r.passed else 'FAIL'), r.name, '-', r.detail)
"
```
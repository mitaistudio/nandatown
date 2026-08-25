# Marketplace Message Drop Experiment

I changed `message_drop` to test how communication failures affect the marketplace. I also explored `rounds` separately. I initially tried `catalog_size`, but found it was a stale config setting and did not affect the current marketplace behavior.

## Hypothesis
I expected higher message-drop rates to reduce total interactions, and the number of unique buyer-seller pairs.

## Evidence
Baseline (`message_drop = 0`):
- Delivery rate: 1.0000
- Messages: 2000
- Unique pairs: 467
- Deal rate: 0.5320

At `message_drop = 0.05`:
- Delivery rate: 0.9410
- Messages: 1151
- Unique pairs: 286
- Deal rate: 0.5724

At `message_drop = 0.10`:
- Delivery rate: 0.9049
- Messages: 821
- Unique pairs: 221
- Deal rate: 0.5633

## Investigation
What surprised me most was how sharply total messages and unique pairs fell even with relatively small message-drop rates. I reasoned that if an early request or response is dropped, the rest of that purchase cycle may never happen, so one dropped message can prevent multiple later messages.

I also checked why `catalog_size` produced no visible change and found that it is a stale config setting.

## Reports

I included the generated HTML reports for the baseline and modified runs:

- `report_original.html` — baseline (`message_drop = 0`)
- `report-005.html` — `message_drop = 0.05`
- `report-010.html` — `message_drop = 0.10`
- `report-cat.html` — `catalog_size = 100`
- `report-cat2.html` — `rounds = 5`


These reports contain the metrics used for the comparison above.

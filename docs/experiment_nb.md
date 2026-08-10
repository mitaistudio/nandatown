# Intro
To the poor souls who need to read this, this markdown file mirrors what I wrote in the google form. Read at your own boredom.

## Hypothesis

I added to add byzantine agents to the failures config to test the impact on failed transport compared to malicious entrants on the observer's ability to pick out the bad actors.

## Evidence

Baseline: bundled `reputation` scenario (`failures.byzantine_agents: 0.0`, seed 42). Experiment: `./scenarios/reputation.yaml` with `failures.byzantine_agents: 0.2`, same seed. Both validated with `validate_trace(..., 'reputation')`.

| Metric | Baseline | Byzantine 0.2 |
|---|---|---|
| `send` events | 280 | 142 |
| `receive` events | 340 | 162 |
| Total trace events | 665 | 347 |
| `cheat:` sends | 13 | 6 |
| Bad reports (`report:…:bad`) | 3 | 2 |
| Agents with bad reports | malicious-0, malicious-1, malicious-2 | malicious-1, malicious-2 |
| Observer warnings (`warning:…`) | 3 | 1 |
| Agents warned | malicious-0, malicious-1, malicious-2 | malicious-2 |
| Garbled `receive` payloads | 0 | 15 |
| `reputation_scoring` | FAIL — `malicious-3` unreported | FAIL — `malicious-0` unreported |
| `reputation_warnings` | PASS — 3 issued, 3 needed | PASS — 1 issued, 1 needed |

At 20% Byzantine failure rate, reputation detection degraded versus the no-failure baseline: send volume fell by 49% (280 → 142), flagged bad actors dropped from 3 to 2, and warnings fell from 3 to 1. `malicious-0` was never bad-reported in the experiment run despite sending three `cheat:` messages.

## Investigation

I was surprised initially by the fact that there was no change in the output, but realized the nest command was using the bundled defaults rather than my changes. After getting that part working, I was surprised to see reputation warnings go from 3 to 1 and still pass. Asking Cursor, it helped me understand that the dropped messages (expected) meant that less agents triggered the warning so we should only expect the 1.

## Tools and Help

I used Cursor Composer 2.5 in fast mode. I read all of the markdown files in the docs section. Lastly I used the nest functions laid out in quickstart + the python validate trace bash script from writing-a-scenario
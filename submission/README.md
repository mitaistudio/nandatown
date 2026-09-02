# Reputation Under Partial Observability

## Scenario

I chose NANDA Town's built-in `reputation` scenario: 16 honest traders,
4 malicious traders, and 1 observer. I was interested in whether a
reputation system can distinguish positive evidence from situations
where evidence is simply missing.

## Baseline

I first ran the unmodified scenario:

``` bash
nest run reputation
nest inspect ./traces/reputation.jsonl
nest report ./traces/reputation.jsonl -o baseline_report.html
```

Baseline results:

-   620 messages
-   101 unique communicating pairs
-   0 dropped messages
-   3 warnings

Validators:

``` text
FAIL reputation_scoring - cheaters not reported: {'malicious-3'}
PASS reputation_warnings - 3 warnings issued, 3 needed
```

## Change and Hypothesis

I changed exactly one supported setting:

``` yaml
failures:
  message_drop: 0.05
```

The baseline value was `0.0`.

Before running the modified scenario, I hypothesized that a 5%
message-drop rate would reduce the observer's evidence coverage. Because
reputation depends on observed behavior being reported, some malicious
behavior might receive fewer or no negative reports. I expected fewer
warnings and a greater risk that missing evidence could be interpreted
as neutral behavior.

## Results

The modified run produced:

-   425 messages
-   83 unique communicating pairs
-   17 dropped messages
-   2 warnings

Validators:

``` text
PASS reputation_scoring - checked 3 cheaters, 19 agents scored
PASS reputation_warnings - 2 warnings issued, 2 needed
```

  Metric                   Baseline   5% message drop
  ---------------------- ---------- -----------------
  Messages                      620               425
  Unique pairs                  101                83
  Dropped messages                0                17
  Warnings                        3                 2
  `reputation_scoring`         FAIL              PASS

The surprising result was that `reputation_scoring` changed from FAIL to
PASS even though the system had less observable evidence.

## Investigation

I inspected the JSONL trace to understand the unexpected result.

In the modified run, `malicious-0` sent:

``` text
cheat:1:malicious-0
```

to `honest-15`, but the message was dropped before `honest-15` received
it. Therefore, `honest-15` could not generate a negative reputation
report for that interaction.

In the baseline, the equivalent cheating message was delivered and
`honest-15` subsequently sent:

``` text
report:1:malicious-0:bad
```

to the observer.

This showed that communication failure can remove the behavioral
evidence that a reputation system depends on. The validator's PASS
therefore should not be interpreted as evidence that reputation
detection improved.

My main takeaway is:

> Absence of negative evidence is not the same as positive evidence of
> trustworthiness.

## What I Would Build Next

I would add an evidence-confidence layer to the reputation service.
Instead of returning only a reputation score, it would also track the
quantity and diversity of observations supporting that score. This would
let downstream agents distinguish an unknown agent with little evidence
from an agent whose neutral or positive reputation is supported by
repeated observations.

## AI Assistance

I used ChatGPT to help understand the NANDA Town documentation,
formulate the experiment, debug YAML formatting, interpret the trace,
and organize this README. I personally ran the baseline and modified
scenarios, inspected the outputs and validators, and traced the relevant
message sequence in the JSONL files.


# Reputation Under Partial Observability

## Scenario

I chose NANDA Town's built-in `reputation` scenario.

The scenario contains 16 honest traders, 4 malicious traders, and 1 observer.
Agents trade with one another, and honest agents report good or bad behavior to
the observer. The observer uses these reports to build reputation scores and
issue warnings about agents whose scores become sufficiently negative.

I chose this scenario because I was interested in a trust problem: whether a
reputation system can distinguish between evidence that an agent behaved well
and situations in which evidence about the agent is simply missing.

## Baseline

I first ran the built-in scenario without modifying the configuration:

```bash
nest run reputation
nest inspect ./traces/reputation.jsonl
nest report ./traces/reputation.jsonl -o baseline_report.html

# Trust Growth Experiment

## Choice

I selected the built-in `reputation` scenario to explore how trust develops in a multi-agent system.

The scenario includes honest agents, malicious agents, and an observer that reports untrusted behavior.

I was interested in whether longer interaction histories would naturally lead to stronger trust formation.

---

## Hypothesis

In human organizations, trust is often built through repeated interactions and accumulated evidence.

I hypothesized that increasing interaction rounds would:

- provide more behavioral evidence;
- strengthen reputation signals;
- improve cooperation efficiency.

---

## Experiment Design

I changed exactly one supported setting:

# Changed parameter
rounds: 5
# to
rounds: 10

All other scenario settings remained unchanged, including:
agent population;
random seed;
trust configuration;
communication layers;
failure settings.

---

## Evidence
Comparison between the original reputation scenario and this experiment:

Metric	        Baseline	Experiment
Rounds	          5	            10
Total events	 665	        1225
Messages	     620	        1180
Send events	     280	        560
Unique pairs	 101	        143
Warning signals	 63	             63

---

## Investigation
Increasing interaction rounds significantly increased communication volume.
However, the number of trust warning signals remained unchanged.

The trace suggests that the current mechanism successfully performs:
Agent behavior
 ↓
Observer evaluation
 ↓
Warning broadcast
 ↓
Information distribution

But the experiment did not show evidence of:

Observed behavior
 ↓
Persistent reputation update
 ↓
Changed future cooperation behavior

---

## What I Learned
More interaction does not automatically create more trust.
This experiment suggests that autonomous organizations may require additional infrastructure that transforms observations into persistent reputation, adaptive decisions, and appropriate delegation.
Communication can distribute information, but trust requires mechanisms that allow past behavior to influence future cooperation.

---

## AI Assistance
I used AI tools to help explore an unfamiliar simulation environment, formulate hypotheses, interpret traces, and refine experiment design.
All findings were validated by running NANDA Town locally and comparing generated traces.
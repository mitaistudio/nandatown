# Nanda Town — `reputation` scenario experiment

For `reputation` scenario, compare results before and after changing one setting from the defaults.

- **Setting changed:** `task.config.rounds`, from 5 → 20. Chosen because "rounds" is the knob that controls how much evidence the observer collects.  
- **Hypothesis:** Baseline scenario’s validation failure would be ameliorated with a larger sample size.

### **Evidence/Headline Results:**

1. At default *rounds_5* and seed 42, validator `reputation_scoring` fails b/c one malicious agent's only cheat was against another malicious agent and was never reported. This failure disappears at *rounds_20* on seed 42, consistent with my original hypothesis.
2. The observer issued 3 warnings at *rounds_5* and 4 at *rounds_20*, yet the `reputation_warnings` validation check passed both times with 3/3 and 4/3 warnings issued, respectively (see item #5).
3. In follow-up investigations modeling the `reputation_scoring` failure probability analytically and across different seeds, the initial failure at *rounds_5* is a ~15 % event under the default parameters, and <0.1% event at *rounds_20*.  
4. While the pass rate for the `reputation_scoring` validation check converges to 100% as the number of rounds increases past 10, it is not fully monotone with increasing n. Specifically, with very few trading rounds (n<3), some malicious traders happen to never cheat, and the `reputation_scoring` regression test considers this a “pass” (i.e., malicious traders are not considered cheaters unless they actually cheat during a simulation round). See figure `reputation_investigate_pass_probability.png`.

    ![Validation check pass/fail probabilities vs. number of rounds](reputation_investigate_pass_probability.png)

5. The second validator, `reputation_warnings`, cannot fail under the settings I tested: it flags only agents whose final tally is ≤−3 and who were never warned, and without injected failure modes every such agent has already been warned by the observer. The surplus warning at *rounds_20* (4/3) reflects the observer acting on the running tally while the `reputation_warnings` validator recomputes the final tally. 
6. Similar to the `reputation_warnings` check, under the configs explored here, other output metrics (mean_latency, delivery/success_rate, dropped_count) are degenerate or non-discriminating for my scenarios.
7. Other findings pertain to the underlying rules of the `reputation` scenario and accompanying validation checks. See `reputation_doc_scenario_spec.md`. Example findings:
    - Each round’s trader selection process was truly random (uniform sampling with replacement)
    - Cheating can only ever occur at the responder-side of the transaction
    - Agent behavior remained unchanged even after warnings were issued or when encountering an agent that had previously deceived it. 
    - The ‘delivery/success_rate’ metrics were greater than 100% and not comparable across runs due to confounding by the broadcast-to-send ratios


### **Investigations:**

1. Parsed git repo and ran tests to confirm `reputation` scenario rules. Findings in `reputation_doc_scenario_spec.md`.
2. Audited output trace `reputation_baseline.jsonl` to identify cause of validation check failure under config defaults, and to confirm validation check rules.
3. Explored relationship between the number of rounds and validation check FAIL/PASS probabilities, both analytically and empirically. Derived the pass probability analytically and validated it empirically with simulations over different seeds.


### **Tools and AI use:**
I used Claude Code (Opus-5) for parsing the Git repo structure, drafting Python scripts and initial documentation files, and for obtaining the empirical and analytical (closed-form) solutions. I also reviewed documentation in the nandatown repo, including the main ‘README.md’, ‘quickstart.md, and ‘concepts.md’. In addition to the nest-core simulator package, I used the matplotlib Python package to generate investigation plots.

I personally verified all results and take full responsibility for submission content.

### Setup

Python 3.12+. `pip install "nest-core[plugins]==0.1.4" matplotlib`, then run the scripts from this folder.

### Files

| File | Purpose |
| --- | --- |
| `run_scenario.py` | run one scenario → `nest inspect` summary → validators → HTML report |
| `reputation_r20.yaml` | the built-in `reputation` scenario (`scenarios/reputation.yaml`) with one line changed: `rounds: 20` — `diff scenarios/reputation.yaml submissions/a-weckstein-reputation-rounds/reputation_r20.yaml` |
| `reputation_baseline.jsonl`, `.html` | trace and report of the unmodified scenario, seed 42 (`run_scenario.py`, LABEL `baseline`) |
| `reputation_test_r20.jsonl`, `.html` | trace and report with `rounds: 20`, seed 42 (`run_scenario.py`, LABEL `test_r20`) |
| `reputation_investigate_pass_probability.py` | runs the simulator for `rounds` 1–20 × 100 seeds and plots P(validator passes) against the closed-form model |
| `reputation_investigate_pass_probability.png` | the figure (`reputation_investigate_pass_probability.py`) |
| `reputation_doc_scenario_spec.md` | rules of the reputation scenario and its two validators, reconstructed from source |
| `reputation_doc_catch_model.md` | derivation and validation of the probability model |
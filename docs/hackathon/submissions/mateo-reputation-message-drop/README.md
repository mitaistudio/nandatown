# Reputation under message loss

- Scenario: built-in `reputation`, Tier 1, 21 agents, seed 42.
- Change: `failures.message_drop`, `0.0` to `0.05`. One line.
- **`reputation_scoring` flipped FAIL to PASS. Unpunished cheating rose from 23% to 33%.**
- The validator improved because the town got quieter, not safer.

## Why this setting

- Baseline **failed**: `malicious-3` cheated and was never reported.
- `message_drop` was `0.0`. Nothing was lost in transit, so this was a detection hole.
- A cheat only becomes evidence if the victim files a report.
- Honest agents report everything. **Malicious agents report nothing.**
- Partners are random, cheaters included, so cheating a cheater is free.
- Trace confirms it: 3 of 13 cheats had a malicious victim, and those exact 3 went unreported.
- If evidence already vanishes on a perfect network, what does an imperfect one do?

## Results

| | Baseline | 5% drop | |
|---|---|---|---|
| Total events | 665 | 486 | −27% |
| Cheats committed | 13 | 9 | −31% |
| Bad reports filed | 10 | 6 | −40% |
| **Unreported share** | **23%** | **33%** | worse |
| Warnings broadcast | 3 | 2 | −33% |
| `reputation_scoring` | **FAIL** | **PASS** | flipped |

- **5% loss, 27% collapse.** One dropped response ends an agent's run for good, so 17 drops
  killed 179 events.
- **Evidence decayed faster than activity**, 40% versus 27%. Reports sit third in a three-hop
  chain, and loss compounds with depth.
- **The validator passed because `malicious-3` never got to cheat.** 3 trade requests instead
  of 5, no crime, no missing report.
- **`reputation_scoring` is a boolean over whoever happened to cheat.** Starve a cheater of
  opportunity and it leaves the denominator.
- **Detection got worse while the verdict got better.** A rate check, unreported share under
  X%, would have caught it.

## Environment and tooling issues

Windows 11, MIT-managed laptop, Application Control enabled.

- **Python 3.14 breaks `nest doctor`**: `TypeError: _eval_type() got an unexpected keyword
  argument 'prefer_fwd_module'`. `requires-python` admits it anyway.
- **Signed-binary policy kills two paths**: uv's downloaded interpreter (`DLL load failed while
  importing _ctypes`) and pip's generated `nest.exe`.
- **`nest dashboard` is documented but not shipped**: `cannot locate
  apps/dashboard/index.html`. Same packaging gap that leaves pip with 7 of 38 scenarios.
- **Dashboard blanks 4 of 6 tabs** with a CLI-supplied trace. `const var_red` is used at line
  538, declared at line 771, and an empty `catch(e) {}` hides the error.
- **`success_rate` reads 121% in `nest report`, 120.1% in the dashboard.** Both divide receives
  by sends, which broadcast breaks. Real delivery rate is 100%.

## Use of AI

- Claude (Cowork) handled environment debugging and walked me through `reputation.py`,
  `validators.py` and `simulator.py`.
- It wrote three throwaway trace-analysis scripts and root-caused the dashboard bug, after
  testing and disproving an earlier theory of mine.

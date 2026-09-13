# SPDX-License-Identifier: Apache-2.0
"""A-priori prediction for the consensus quorum experiment.

Follower votes accept iff rng.random() > 0.3  ->  P(accept) = 0.7, i.i.d.
Accepts per round ~ Binomial(n=19, p=0.7).
Leader commits round r iff accepts/19 >= quorum.
Leader retries (up to `rounds`) only while NOT committed, so a run commits
iff at least one of `rounds` independent rounds clears the bar.
"""
from math import comb, ceil

N, P, ROUNDS = 19, 0.7, 5

def p_at_least(k):
    return sum(comb(N, i) * P**i * (1 - P)**(N - i) for i in range(k, N + 1))

print(f"{'quorum':>8} {'min accepts':>12} {'P(round commits)':>18} {'P(run commits in 5)':>21} {'E[rounds used]':>15}")
for q in (0.667, 0.8):
    k = ceil(q * N)
    if k / N < q:            # strict boundary guard
        k += 1
    pr = p_at_least(k)
    prun = 1 - (1 - pr) ** ROUNDS
    # rounds tallied = min(T, ROUNDS) where T ~ Geometric(pr)
    er = sum(i * (1 - pr) ** (i - 1) * pr for i in range(1, ROUNDS + 1))
    er += ROUNDS * (1 - pr) ** ROUNDS
    print(f"{q:>8} {k:>12} {pr:>18.4f} {prun:>21.4f} {er:>15.2f}")

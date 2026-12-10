# chart.py — turn sweep_results.csv into the evidence figure.
# Run:  python chart.py   ->   delivery_vs_drop.png
import csv, collections
import matplotlib
matplotlib.use("Agg")                       # headless: write a PNG, no window
import matplotlib.pyplot as plt

rows = list(csv.DictReader(open("sweep_results.csv")))
by = collections.defaultdict(list)
for r in rows:
    by[float(r["drop"])].append(100 * int(r["delivered"]) / int(r["total"]))

drops = sorted(by)
mean  = [sum(by[d]) / len(by[d]) for d in drops]
lo    = [min(by[d]) for d in drops]
hi    = [max(by[d]) for d in drops]
naive = [100 * (1 - d) ** 3 for d in drops]   # independent-hop compounding
lin   = [100 * (1 - d) for d in drops]        # linear intuition

fig, ax = plt.subplots(figsize=(8, 5))
ax.fill_between(drops, lo, hi, color="#c7d2fe", alpha=.55, label="observed min–max (5 seeds)")
ax.plot(drops, mean,  "-o", color="#4f46e5", lw=2.2, label="observed mean")
ax.plot(drops, naive, "--", color="#dc2626", lw=1.8, label="(1−p)³  independent-hop compounding")
ax.plot(drops, lin,   ":",  color="#6b7280", lw=1.6, label="1−p  (linear intuition)")

ax.set_xlabel("message_drop  (per-hop drop probability)")
ax.set_ylabel("end-to-end delivery  (%)")
ax.set_title("Supply-chain delivery falls faster than linear —\nand past ~15% drop, worse than compounding")
ax.set_xlim(0, 0.30); ax.set_ylim(0, 100)
ax.grid(alpha=.3); ax.legend(loc="upper right", fontsize=9)
fig.tight_layout(); fig.savefig("delivery_vs_drop.png", dpi=150)
print("wrote delivery_vs_drop.png")

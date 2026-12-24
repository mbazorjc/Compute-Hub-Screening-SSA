"""fig_frontier_r1.py -- latency-path frontier, revision 1: 'cannot be tested' uses the within-budget rule (a pair is
testable at budget L only if two of its attachments with exchange evidence each meet L); 200 and 800 ms are
illustrative round-trip thresholds.  Reads results/rev1/pair_testability_2dec.csv; writes figures/fig_frontier_r1.png"""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

ROOT = Path(__file__).resolve().parent.parent
plt.rcParams.update({"xtick.direction": "in", "ytick.direction": "in", "font.family": "DejaVu Sans", "font.size": 9,
                     "axes.titlesize": 9, "axes.labelsize": 9, "legend.fontsize": 7.5, "xtick.labelsize": 7.5,
                     "ytick.labelsize": 7.5, "axes.linewidth": 0.7, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.titlelocation": "left", "legend.frameon": False})
BLUE, RED, INK = "#1F5FA8", "#C2410C", "#222222"
CC = {"NG": "Nigeria", "KE": "Kenya", "ZA": "South Africa"}
P = pd.read_csv(ROOT / "results" / "rev1" / "pair_testability_2dec.csv").replace(np.inf, np.nan)
fig, axs = plt.subplots(1, 3, figsize=(6.3, 3.2), sharey=True)
fig.subplots_adjust(left=0.085, right=0.99, top=0.92, bottom=0.36, wspace=0.07)
x = np.geomspace(50, 1000, 1500)
for ax, cc, l in zip(axs, CC, "abc"):
    s = P[P.cc == cc]; n = len(s)
    f = lambda m: np.array([m(v).sum() for v in x]) / n * 100
    nu1 = f(lambda v: s.L_nu1 <= v); o = f(lambda v: s.L_nu2_opt <= v); c = f(lambda v: s.L_nu2_con <= v)
    un = f(lambda v: (s.L_nu1 <= v) & ~(s.L_ev2 <= v))
    ax.fill_between(x, o, o + un, step="post", facecolor="#DCE6F2", edgecolor="#9DB8D6", hatch="////", lw=0)
    ax.step(x, nu1, where="post", color=INK, lw=1.8); ax.step(x, o, where="post", color=BLUE, lw=1.8)
    ax.step(x, c, where="post", color=BLUE, lw=1.3, ls=(0, (3, 1.5)))
    for v in (200, 800):
        ax.axvline(v, color=RED, lw=0.8, ls=":", zorder=0)
    ax.set_xscale("log"); ax.set_xlim(50, 1000); ax.set_ylim(-3, 106)
    ax.set_xticks([50, 100, 200, 400, 800], ["50", "100", "200", "400", "800"]); ax.minorticks_off()
    ax.set_title(rf"$\bf{{{l}}}$  {CC[cc]} ({n} pairs)")
axs[0].set_ylabel("City–gateway pairs (%)"); axs[1].set_xlabel("Round-trip threshold Λ (ms)")
h = [Line2D([], [], color=INK, lw=1.8, label="Minimum RTT within Λ"),
     Line2D([], [], color=BLUE, lw=1.8, label="Two exchange-country-disjoint attachments, ν$_{opt}$ ≥ 2"),
     Line2D([], [], color=BLUE, lw=1.3, ls=(0, (3, 1.5)), label="Same, ν$_{con}$ ≥ 2"),
     Patch(facecolor="#DCE6F2", edgecolor="#9DB8D6", hatch="////", lw=0,
           label="Cannot be assessed: < 2 exchange-evidenced attachments within Λ"),
     Line2D([], [], color=RED, lw=1, ls=":", label="Illustrative thresholds, 200 and 800 ms")]
fig.legend(handles=h, loc="lower center", ncol=2, bbox_to_anchor=(0.53, -0.01), columnspacing=1.2, handlelength=2.0)
(ROOT / "figures").mkdir(exist_ok=True)
fig.savefig(ROOT / "figures" / "fig_frontier_r1.png", dpi=600)
print("saved fig_frontier_r1.png")

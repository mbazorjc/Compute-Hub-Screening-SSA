"""fig_m4_frontier.py

Share of node-gateway pairs that qualify as the latency budget grows.

    python fig_m4_frontier.py [data_folder]

Reads:  results/m4_pair_thresholds.csv
Writes: figures/fig_m4_frontier.png (600 dpi, ticks inwards)
Needs:  numpy, pandas, matplotlib
"""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent  # the folder that holds results/ and figures/
DATA = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT  # the measurement CSVs
RES, FIG = ROOT / "results", ROOT / "figures"

# House style: ticks point inwards, saved at 600 dpi, 6.3 in wide
DPI = 600
plt.rcParams.update(
    {
        "xtick.direction": "in",
        "ytick.direction": "in",
        "xtick.major.size": 3.5,
        "ytick.major.size": 3.5,
        "xtick.minor.size": 2,
        "ytick.minor.size": 2,
        "savefig.dpi": DPI,
        "font.family": "DejaVu Sans",
        "font.size": 9,
        "axes.titlesize": 9,
        "axes.labelsize": 9,
        "legend.fontsize": 8,
        "xtick.labelsize": 7.5,
        "ytick.labelsize": 7.5,
        "axes.linewidth": 0.7,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.titlelocation": "left",
        "legend.frameon": False,
    }
)
W = 6.3  # figure width, in
BLUE, RED, GREY, INK = "#1F5FA8", "#C2410C", "#8A8A8A", "#222222"
CC = {"NG": "Nigeria", "KE": "Kenya", "ZA": "South Africa"}


def fig_m4():
    P = pd.read_csv(RES / "m4_pair_thresholds.csv")
    P = P.replace(np.inf, np.nan)
    fig, axs = plt.subplots(1, 3, figsize=(W, 3.2), sharey=True)
    fig.subplots_adjust(left=0.085, right=0.99, top=0.92, bottom=0.36, wspace=0.07)
    x = np.geomspace(50, 1000, 1500)
    for ax, cc, l in zip(axs, CC, "abc"):
        s = P[P.cc == cc]
        n = len(s)
        f = lambda col, q=s: np.array([(q[col] <= v).sum() for v in x]) / n * 100
        nu1, o, c = f("L_nu1"), f("L_nu2_opt"), f("L_nu2_con")
        hi = o + f("L_nu1", s[(s.n_evidenced < 2)])
        ax.fill_between(x, o, hi, step="post", facecolor="#DCE6F2", edgecolor="#9DB8D6", hatch="////", lw=0)
        ax.step(x, nu1, where="post", color=INK, lw=1.8)
        ax.step(x, o, where="post", color=BLUE, lw=1.8)
        ax.step(x, c, where="post", color=BLUE, lw=1.3, ls=(0, (3, 1.5)))
        for v in (200, 800):
            ax.axvline(v, color=RED, lw=0.8, ls=":", zorder=0)
        ax.set_xscale("log")
        ax.set_xlim(50, 1000)
        ax.set_ylim(-3, 106)
        ax.set_xticks([50, 100, 200, 400, 800], ["50", "100", "200", "400", "800"])
        ax.minorticks_off()
        ax.set_title(rf"$\bf{{{l}}}$  {CC[cc]} ({n} pairs)")
    axs[0].set_ylabel("Node–gateway pairs qualified (%)")
    axs[1].set_xlabel("Latency budget Λ, round trip (ms)")
    h = [
        Line2D([], [], color=INK, lw=1.8, label="Latency only (ν ≥ 1)"),
        Line2D([], [], color=BLUE, lw=1.8, label="Two disjoint paths, ν$_{opt}$ ≥ 2"),
        Line2D([], [], color=BLUE, lw=1.3, ls=(0, (3, 1.5)), label="Two disjoint paths, ν$_{con}$ ≥ 2"),
        Patch(
            facecolor="#DCE6F2",
            edgecolor="#9DB8D6",
            hatch="////",
            lw=0,
            label="Cannot be tested (fewer than two evidenced paths)",
        ),
        Line2D([], [], color=RED, lw=1, ls=":", label="Y.1541 class bounds, doubled: 200 and 800 ms"),
    ]
    fig.legend(
        handles=h,
        loc="lower center",
        ncol=2,
        bbox_to_anchor=(0.53, -0.01),
        columnspacing=1.2,
        handlelength=2.0,
        fontsize=7.5,
    )
    return fig


if __name__ == "__main__":
    FIG.mkdir(exist_ok=True)
    figure = fig_m4()
    figure.savefig(FIG / "fig_m4_frontier.png", dpi=DPI)
    print("saved", FIG / "fig_m4_frontier.png")

"""fig_diversity_vs_vantages.py

Path diversity against the number of vantages per node.

    python fig_diversity_vs_vantages.py [data_folder]

Reads:  results/physical_vs_logical.csv, results/nu_rarefaction.csv
Writes: figures/fig_diversity_vs_vantages.png (600 dpi, ticks inwards)
Needs:  numpy, pandas, matplotlib
"""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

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


def letter(ax, s, dx=-0.02, dy=1.03):
    ax.text(dx, dy, s, transform=ax.transAxes, fontsize=10.5, fontweight="bold", ha="right", va="bottom")


def fig_diversity():
    N = pd.read_csv(RES / "physical_vs_logical.csv")
    R = pd.read_csv(RES / "nu_rarefaction.csv")
    N = N.sort_values(["n_vantage", "nu_opt", "nu_con", "union"]).reset_index(drop=True)
    fig, (a, b) = plt.subplots(1, 2, figsize=(W, 3.9), gridspec_kw={"width_ratios": [1.25, 1]})
    fig.subplots_adjust(left=0.2, right=0.985, top=0.9, bottom=0.22, wspace=0.33)
    k = (N.n_vantage == 1).sum()
    a.axhspan(-0.7, k - 0.5, color="#EFEFEF", zorder=0)
    a.text(
        5.55, 3.4, "one vantage:\nν cannot\nexceed 1", fontsize=7.5, ha="right", va="center", color="#444444"
    )
    a.axvline(2, color=RED, lw=0.8, ls=":", zorder=0)
    a.scatter(
        N["union"], N.index, s=46, facecolor="none", edgecolor=GREY, lw=1, label="countries, all paths pooled"
    )
    a.scatter(N.nu_opt, N.index + 0.0, s=20, color=BLUE, label="ν$_{opt}$", zorder=3)
    a.scatter(N.nu_con, N.index, s=20, marker="|", color="black", lw=1.6, label="ν$_{con}$", zorder=4)
    a.set_yticks(N.index, [f"{c} ({n})" for c, n in zip(N.city, N.n_vantage)])
    a.set_ylim(-0.7, len(N) - 0.3)
    a.set_xlim(-0.3, 5.6)
    a.set_xticks(range(6))
    a.set_xlabel("Independent European alternatives")
    a.set_title("Diversity follows the vantage count")
    letter(a, "a", dx=-0.04)
    a.legend(
        loc="upper center",
        bbox_to_anchor=(0.4, -0.14),
        ncol=3,
        handletextpad=0.1,
        columnspacing=0.9,
        fontsize=7.5,
    )
    sty = {"Cape Town": ("o", "-", BLUE), "Johannesburg": ("s", "--", INK), "Nairobi": ("D", ":", RED)}
    for c, (m, ls, col) in sty.items():
        s = R[R.city == c]
        b.plot(
            s.k,
            100 * s.share_nu_con_ge2,
            marker=m,
            ls=ls,
            color=col,
            ms=4,
            lw=1.3,
            label="Durban, Nairobi" if c == "Nairobi" else c,
            mfc="white" if c == "Nairobi" else col,
        )
    b.set_xlabel("Vantages sampled per node")
    b.set_ylabel("Subsets with ν$_{con}$ ≥ 2 (%)")
    b.set_xlim(0.7, 9.3)
    b.set_ylim(-4, 104)
    b.set_xticks([1, 3, 5, 7, 9])
    b.set_title("More vantages, more N−1")
    letter(b, "b", dx=-0.06)
    b.legend(
        loc="upper center",
        bbox_to_anchor=(0.42, -0.14),
        ncol=2,
        fontsize=7.5,
        handlelength=2.0,
        columnspacing=0.7,
        handletextpad=0.4,
    )
    return fig


if __name__ == "__main__":
    FIG.mkdir(exist_ok=True)
    figure = fig_diversity()
    figure.savefig(FIG / "fig_diversity_vs_vantages.png", dpi=DPI)
    print("saved", FIG / "fig_diversity_vs_vantages.png")

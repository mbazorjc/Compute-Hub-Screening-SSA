"""fig_it_load_mw.py

Data-centre capacity by city, and the capacity that qualifies as the latency budget grows.

    python fig_it_load_mw.py [data_folder]

Reads:  node_it_mw.csv, ADC_reconciled.csv, it_load_sources.csv, results/m4_pair_thresholds.csv
Writes: figures/fig_it_load_mw.png (600 dpi, ticks inwards)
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


def fig_mw():
    G = pd.read_csv(ROOT / "node_it_mw.csv").set_index("city")
    CITIES = list(G.index)
    R = pd.read_csv(ROOT / "ADC_reconciled.csv")
    E = pd.read_csv(ROOT / "it_load_sources.csv")
    raw = R.groupby("adc_city").adc_mw.sum()
    P = pd.read_csv(RES / "m4_pair_thresholds.csv")
    T = P.groupby("city")[["L_nu1", "L_nu2_opt", "L_nu2_con"]].min().join(G)
    fig, (a, b) = plt.subplots(1, 2, figsize=(W, 4.0), gridspec_kw={"width_ratios": [1.35, 1]})
    fig.subplots_adjust(left=0.15, right=0.975, top=0.92, bottom=0.3, wspace=0.3)
    for i, c in enumerate(CITIES):
        n = G.loc[c]
        t = E[(E.used == 1) & (E.city == c)].mw
        if pd.isna(n.it_mw):
            a.text(0.62, i, "no published figure", va="center", fontsize=7.5, color="#6B6B6B")
            continue
        a.plot(
            [n.it_mw_low, n.it_mw_high],
            [i, i],
            color=BLUE,
            lw=3.2,
            alpha=0.35,
            solid_capstyle="butt",
            zorder=1,
        )
        a.scatter(t, [i + 0.27] * len(t), s=13, marker="|", color=INK, lw=1.1, zorder=2)
        a.scatter([n.it_mw], [i], s=30, color=BLUE, zorder=3)
        if raw.get(c, 0) > 0:
            a.scatter([raw[c]], [i], s=26, marker="D", facecolor="white", edgecolor=RED, lw=1.2, zorder=4)
    a.set_xscale("log")
    a.set_xlim(0.5, 800)
    a.set_xticks([1, 10, 100], ["1", "10", "100"])
    a.set_ylim(9.6, -0.6)
    a.set_yticks(range(10), CITIES)
    a.set_xlabel("Data-centre capacity (MW, log scale)")
    a.set_title("Listed exceeds built in six cities")
    x = np.geomspace(80, 400, 1200)
    for col, k, ls in (("L_nu1", INK, "-"), ("L_nu2_opt", BLUE, "-"), ("L_nu2_con", BLUE, (0, (3, 1.5)))):
        f = lambda s: np.array([s[T[col] <= v].sum() for v in x])
        b.step(x, f(T.it_mw), where="post", color=k, lw=1.8 if ls == "-" else 1.3, ls=ls, zorder=3)
        if ls == "-":
            b.fill_between(x, f(T.it_mw_low), f(T.it_mw_high), step="post", color=k, alpha=0.13, lw=0)
    b.axvline(200, color=RED, lw=0.9, ls=":", zorder=0)
    b.set_xscale("log")
    b.set_xlim(80, 400)
    b.set_xticks([100, 200, 400], ["100", "200", "400"])
    b.minorticks_off()
    b.set_ylim(-12, 650)
    b.set_xlabel("Round-trip latency budget (ms)")
    b.set_ylabel("Capacity qualified (MW)")
    b.set_title("Capacity by number of paths")
    a.legend(
        handles=[
            Line2D(
                [],
                [],
                marker="D",
                ls="",
                mfc="white",
                mec=RED,
                mew=1.2,
                ms=5,
                label="listed, all project stages",
            ),
            Line2D([], [], marker="o", color=BLUE, lw=3.2, alpha=0.8, ms=5.5, label="built, with range"),
            Line2D([], [], marker="|", ls="", color=INK, ms=5, label="published city totals"),
        ],
        loc="upper center",
        bbox_to_anchor=(0.4, -0.17),
    )
    b.legend(
        handles=[
            Line2D([], [], color=INK, lw=1.8, label="one path"),
            Line2D([], [], color=BLUE, lw=1.8, label="two disjoint paths"),
            Line2D([], [], color=BLUE, lw=1.3, ls=(0, (3, 1.5)), label="two paths, strict count"),
            Line2D([], [], color=RED, lw=0.9, ls=":", label="200 ms class bound"),
        ],
        loc="upper center",
        bbox_to_anchor=(0.45, -0.17),
    )
    for ax, s in ((a, "a"), (b, "b")):
        ax.text(
            -0.06, 1.02, s, transform=ax.transAxes, fontsize=10, fontweight="bold", ha="right", va="bottom"
        )
    return fig


if __name__ == "__main__":
    FIG.mkdir(exist_ok=True)
    figure = fig_mw()
    figure.savefig(FIG / "fig_it_load_mw.png", dpi=DPI)
    print("saved", FIG / "fig_it_load_mw.png")

"""fig_distance_and_carrier.py

Round-trip time against distance, and the spread across five Dubai networks.

    python fig_distance_and_carrier.py [data_folder]

Reads:  latency_obs_free.csv, results/dubai_by_destination_asn.csv
Writes: figures/fig_distance_and_carrier.png (600 dpi, ticks inwards)
Needs:  numpy, pandas, matplotlib
"""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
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


def letter(ax, s, dx=-0.02, dy=1.03):
    ax.text(dx, dy, s, transform=ax.transAxes, fontsize=10.5, fontweight="bold", ha="right", va="bottom")


def fig_carrier():
    O = pd.read_csv(DATA / "latency_obs_free.csv")
    D = pd.read_csv(RES / "dubai_by_destination_asn.csv")
    fig, (a, b) = plt.subplots(1, 2, figsize=(W, 3.7), gridspec_kw={"width_ratios": [1, 1.05]})
    fig.subplots_adjust(left=0.085, right=0.985, top=0.91, bottom=0.25, wspace=0.42)
    st = {
        "GB_Slough": ("o", "#4C78A8", "Slough"),
        "NL_Amsterdam": ("s", "#6B6B6B", "Amsterdam"),
        "PT_Lisbon": ("^", "#2E8B6F", "Lisbon"),
        "PT_Sines": ("v", "#8FB89F", "Sines"),
        "AE_Dubai": ("D", RED, "Dubai (AS15412)"),
    }
    for g, (m, c, n) in st.items():
        s = O[O.gw == g]
        a.scatter(
            s.km / 1000,
            s.rtt_min,
            s=15,
            marker=m,
            facecolor=c if g == "AE_Dubai" else "none",
            edgecolor=c,
            lw=0.9,
            label=n,
        )
    a.plot([2.6, 10.6], [26, 106], color=INK, lw=1)
    a.text(8.9, 42, "fibre floor, 2d/v", fontsize=7.5, ha="center")
    r = O[(O.city == "Dar es Salaam") & (O.gw == "AE_Dubai")].iloc[0]
    a.annotate(
        "Dar es Salaam",
        (r.km / 1000, r.rtt_min),
        xytext=(4.9, 455),
        fontsize=7.5,
        va="center",
        arrowprops=dict(arrowstyle="-", lw=0.6),
    )
    a.set_xlabel("Great-circle distance (thousand km)")
    a.set_ylabel("Minimum round-trip time (ms)")
    a.set_xlim(2.6, 10.8)
    a.set_ylim(0, 480)
    a.set_title("A distance trend to Europe, not Dubai")
    letter(a, "a", dx=-0.04)
    a.legend(
        loc="upper center",
        bbox_to_anchor=(0.48, -0.17),
        ncol=3,
        handletextpad=0.1,
        columnspacing=0.7,
        fontsize=7.5,
    )
    D = D.sort_values("spread_ms").reset_index(drop=True)
    asn = [c for c in D if c.startswith("AS")]
    for i, r in D.iterrows():
        b.plot([r.best_ms, r.worst_ms], [i, i], color="#C9C9C9", lw=2.2, zorder=1, solid_capstyle="round")
        b.scatter(
            [r[c] for c in asn if c != "AS15412"],
            [i] * (len(asn) - 1),
            s=13,
            facecolor="white",
            edgecolor=INK,
            lw=0.8,
            zorder=2,
        )
        b.scatter([r["AS15412"]], [i], s=17, marker="D", color=RED, zorder=3)
    b.set_yticks(range(len(D)), D.city)
    b.set_ylim(-0.7, len(D) - 0.3)
    b.set_xlim(40, 470)
    b.set_xlabel("Round-trip time to Dubai (ms)")
    b.set_title("Same destination city, five networks")
    letter(b, "b", dx=-0.04)
    b.legend(
        handles=[
            Line2D([], [], marker="D", color=RED, ls="", ms=4, label="AS15412 (mesh anchor)"),
            Line2D([], [], marker="o", mfc="white", mec=INK, ls="", ms=4, label="other networks"),
        ],
        loc="upper center",
        bbox_to_anchor=(0.42, -0.17),
        ncol=2,
        handletextpad=0.1,
        columnspacing=0.9,
        fontsize=7.5,
    )
    return fig


if __name__ == "__main__":
    FIG.mkdir(exist_ok=True)
    figure = fig_carrier()
    figure.savefig(FIG / "fig_distance_and_carrier.png", dpi=DPI)
    print("saved", FIG / "fig_distance_and_carrier.png")

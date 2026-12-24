"""fig_latency_matrix_17nodes.py

Best round-trip time from each of 17 nodes to each gateway.

    python fig_latency_matrix_17nodes.py [data_folder]

Reads:  results/latency_by_node_gateway.csv, results/dubai_by_destination_asn.csv
Writes: figures/fig_latency_matrix_17nodes.png (600 dpi, ticks inwards)
Needs:  numpy, pandas, matplotlib
"""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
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


def fig_matrix():
    T = pd.read_csv(RES / "latency_by_node_gateway.csv")
    D = pd.read_csv(RES / "dubai_by_destination_asn.csv").set_index("city")
    V = T.pivot(index="city", columns="gw", values="tau_best")[
        ["PT_Lisbon", "PT_Sines", "GB_Slough", "NL_Amsterdam", "AE_Dubai"]
    ]
    V["best"] = [np.nanmin([V.AE_Dubai[c], D.best_ms[c]]) for c in V.index]
    cc = T.groupby("city").cc.first()
    n = T.groupby("city").n_vantage.max()
    order = []
    for k in ("NG", "KE", "ZA", "GH", "TZ", "UG", "MU", "MZ"):
        order += sorted(cc.index[cc == k], key=lambda c: V.loc[c].mean())
    V = V.loc[order]
    fig, ax = plt.subplots(figsize=(W, 4.7))
    fig.subplots_adjust(left=0.27, right=0.9, top=0.9, bottom=0.03)
    im = ax.imshow(V.values, aspect="auto", cmap="viridis_r", vmin=50, vmax=460)
    for i in range(V.shape[0]):
        for j in range(V.shape[1]):
            v = V.values[i, j]
            ax.text(
                j, i, f"{v:.0f}", ha="center", va="center", fontsize=8, color="white" if v > 225 else "black"
            )
    ax.set_xticks(
        range(6),
        ["Lisbon", "Sines", "Slough", "Amsterdam", "Dubai\nAS15412", "Dubai\nbest of five"],
        fontsize=8,
    )
    ax.xaxis.tick_top()
    ax.set_yticks(range(len(V)), [f"{c} ({cc[c]}, {n[c]})" for c in V.index], fontsize=8)
    ax.tick_params(length=3, color=INK)
    for s in ax.spines.values():
        s.set_visible(True)
    ax.axhline(9.5, color="white", lw=3)
    ax.axvline(3.5, color="white", lw=3)
    cb = fig.colorbar(im, ax=ax, fraction=0.035, pad=0.02)
    cb.set_label("Best round-trip time (ms)")
    cb.outline.set_linewidth(0.7)
    cb.ax.tick_params(direction="in", length=3, color=INK)
    return fig


if __name__ == "__main__":
    FIG.mkdir(exist_ok=True)
    figure = fig_matrix()
    figure.savefig(FIG / "fig_latency_matrix_17nodes.png", dpi=DPI)
    print("saved", FIG / "fig_latency_matrix_17nodes.png")

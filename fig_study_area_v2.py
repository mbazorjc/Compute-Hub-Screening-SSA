"""fig_study_area_v2.py

Study area: cables, landings, anchor nodes and the European countries their paths pass through.

    python fig_study_area_v2.py [data_folder]

Reads:  anchors_all.csv, probes_focus.csv, attachment_paths.csv, submarine-internet-cables.geolibre.json, results/physical_vs_logical.csv, results/landings_study.csv, countries-50m.json (Natural Earth 1:50m, public domain)
Writes: figures/fig_study_area_v2.png (600 dpi, ticks inwards)
Needs:  numpy, pandas, matplotlib
"""

import json, sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.collections import LineCollection, PolyCollection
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
CC = {"NG": "Nigeria", "KE": "Kenya", "ZA": "South Africa"}
FIX = {
    "Abuja, Nigeria": "Abuja",
    "Kano, Nigeria": "Kano",
    "Johannesburg, South Africa": "Johannesburg",
    "Ebene, Mauritius": "Ebene",
}


def degrees(v, pos, neg):
    return f"{abs(v)}°" + ("" if v == 0 else pos if v > 0 else neg)


def outlines():
    t = json.load(open(ROOT / "countries-50m.json", encoding="utf-8"))
    sc, tr = np.array(t["transform"]["scale"]), np.array(t["transform"]["translate"])
    arcs = [np.cumsum(np.array(a), axis=0) * sc + tr for a in t["arcs"]]
    ring = lambda ids: np.vstack([arcs[i] if i >= 0 else arcs[~i][::-1] for i in ids])
    out = []
    for g in t["objects"]["countries"]["geometries"]:
        ps = g.get("arcs", []) if g["type"] == "MultiPolygon" else [g.get("arcs", [])]
        out += [(g["properties"]["name"], ring(p[0])) for p in ps if p]
    return [(n, r) for n, r in out if n not in ("Fiji", "Antarctica")]


def fig_map():
    pol = outlines()
    A = pd.read_csv(DATA / "anchors_all.csv")
    A = A[A.live.astype(str).str.lower() == "true"].copy()
    A["city"] = A.city.replace(FIX)
    C = A.groupby("city")[["lon", "lat"]].mean()
    N = pd.read_csv(RES / "physical_vs_logical.csv")
    S = pd.read_csv(RES / "landings_study.csv")
    P = pd.read_csv(DATA / "probes_focus.csv")
    AP = pd.read_csv(DATA / "attachment_paths.csv", keep_default_na=False)
    g = json.load(open(DATA / "submarine-internet-cables.geolibre.json", encoding="utf-8"))
    seg = [
        np.array(p)
        for L in g["layers"]
        for f in L.get("geojson", {}).get("features", [])
        if f["geometry"]["type"] == "MultiLineString"
        for p in f["geometry"]["coordinates"]
    ]
    piv = {
        "GB": ("London", -0.13, 51.5),
        "NL": ("Amsterdam", 4.9, 52.37),
        "DE": ("Frankfurt", 8.68, 50.11),
        "PT": ("Lisbon", -9.14, 38.72),
        "ES": ("Madrid", -3.7, 40.42),
    }
    fig = plt.figure(figsize=(W, 6.3))
    gs = fig.add_gridspec(
        3, 2, width_ratios=[1.62, 1], left=0.06, right=0.925, top=0.965, bottom=0.15, wspace=0.04, hspace=0.27
    )
    ax = [fig.add_subplot(gs[:, 0])] + [fig.add_subplot(gs[i, 1]) for i in range(3)]
    ext = [
        (-19.5, 58.5, -37.5, 57),
        (1.4, 15.2, 3.0, 13.4),
        (33.2, 42.6, -5.3, 1.6),
        (11.6, 39.6, -38.6, -21.4),
    ]
    for k, (a, (x0, x1, y0, y1)) in enumerate(zip(ax, ext)):
        a.set_facecolor("#EAF1F8")
        a.add_collection(
            PolyCollection(
                [r for n, r in pol if n not in CC.values()],
                facecolor="#F7F6F3",
                edgecolor="#B9B9B9",
                lw=0.35,
                zorder=1,
            )
        )
        a.add_collection(
            PolyCollection(
                [r for n, r in pol if n in CC.values()],
                facecolor="#F3E3B3",
                edgecolor="#8A7433",
                lw=0.5,
                zorder=1.1,
            )
        )
        a.add_collection(
            LineCollection(seg, colors="#7FA8CF", lw=0.3 if k == 0 else 0.6, alpha=0.6, zorder=2)
        )
        a.set_xlim(x0, x1)
        a.set_ylim(y0, y1)
        a.set_aspect(
            1.14 if k == 0 else 1 / np.cos(np.radians((y0 + y1) / 2)),
            adjustable="box" if k == 0 else "datalim",
        )
        for s in a.spines.values():
            s.set_visible(True)
            s.set_color("#777777")
    # degree ticks, pointing inwards; the country panels carry latitude on the right
    ticks = [
        (range(0, 41, 20), range(-20, 41, 20)),
        (range(4, 15, 4), range(4, 13, 4)),
        (range(34, 43, 4), range(-4, 2, 2)),
        (range(15, 36, 10), range(-35, -24, 5)),
    ]
    for k, (a, (tx, ty)) in enumerate(zip(ax, ticks)):
        a.set_xticks(list(tx), [degrees(v, "E", "W") for v in tx])
        a.set_yticks(list(ty), [degrees(v, "N", "S") for v in ty])
        a.tick_params(
            direction="in",
            length=3.5,
            color=INK,
            top=True,
            right=True,
            left=True,
            bottom=True,
            labelleft=k == 0,
            labelright=k > 0,
            pad=2,
            zorder=9,
        )
    multi = N[(N.nu_opt >= 2)].city
    for c in multi:
        seen = set()
        for ch in AP[AP.city == c].chain:
            seen |= set(ch.split(">"))
        for p in seen:
            ax[0].plot([C.lon[c], piv[p][1]], [C.lat[c], piv[p][2]], color=RED, lw=0.7, alpha=0.55, zorder=3)
    lo = {"GB": (-8.6, 0.6), "NL": (0, 2.2), "DE": (4, -1), "PT": (-4.6, -3.2), "ES": (3, -2.6)}
    for p, (n, x, y) in piv.items():
        ax[0].scatter([x], [y], marker="s", s=22, color=RED, edgecolor="white", lw=0.5, zorder=5)
        ax[0].text(
            x + lo[p][0],
            y + lo[p][1],
            n,
            fontsize=7.5,
            color="#8E2F08",
            ha="center" if p != "DE" else "left",
            zorder=6,
        )
    ax[0].scatter([55.19], [25.03], marker="*", s=70, color="#5B3FA0", edgecolor="white", lw=0.5, zorder=5)
    ax[0].text(53.2, 21.6, "Dubai", fontsize=7.5, color="#5B3FA0", ha="center")

    def style(r):
        if r.nu_opt >= 2:
            return dict(marker="o", facecolor=BLUE, edgecolor="white")
        if r.nu_opt == 1 and r.n_vantage >= 2:
            return dict(marker="o", facecolor="white", edgecolor=BLUE)
        return dict(marker="X" if r.nu_opt == 0 else "^", facecolor="#6B6B6B", edgecolor="white")

    off = {
        "Lagos": (0.35, 0.5),
        "Abuja": (0.3, 0.35),
        "Kano": (0.35, 0.3),
        "Nairobi": (-0.25, -0.5),
        "Chuka": (0.2, 0.2),
        "Cape Town": (0.7, 0.95),
        "Johannesburg": (-0.6, -0.65),
        "Pretoria": (-0.6, 0.85),
        "Durban": (-0.5, 0.35),
        "Gqeberha": (0.5, -0.75),
    }
    for _, r in N.iterrows():
        if r.cc not in CC:
            continue
        a = ax[1 + list(CC).index(r.cc)]
        for q in (ax[0], a):
            q.scatter(
                [C.lon[r.city]],
                [C.lat[r.city]],
                s=20 if q is ax[0] else 32,
                lw=1,
                zorder=7 + 0.1 * (r.nu_opt >= 2),
                **style(r),
            )
        dx, dy = off[r.city]
        a.text(
            C.lon[r.city] + dx,
            C.lat[r.city] + dy,
            f"{r.city} ({r.n_vantage})",
            fontsize=7.5,
            ha="left" if dx > 0 else "right",
            va="center",
            zorder=8,
        )
    for i, cc in enumerate(CC):
        q = P[P.cc == cc]
        ax[1 + i].scatter(q.lon, q.lat, s=3, color="#A08A45", zorder=4, lw=0)
        ax[1 + i].set_title(CC[cc], pad=3)
    ax[0].scatter(S.lon, S.lat, marker="s", s=7, color="black", zorder=6)
    for _, r in S.iterrows():
        ax[1 + list(CC).index(r.cc)].scatter(
            [r.lon], [r.lat], marker="s", s=20, color="black", edgecolor="white", lw=0.5, zorder=6
        )
    for k, n, x, y, ha in (
        (1, "Lagos", 3.1, 5.6, "center"),
        (1, "Kwa Ibo", 7.75, 3.85, "right"),
        (2, "Mombasa, Nyali,\nMtwapa", 39.35, -3.45, "right"),
        (3, "Mtunzini", 32.3, -28.75, "left"),
        (3, "Yzerfontein", 12.3, -31.3, "left"),
        (3, "Amanzimtoti", 30.0, -31.9, "left"),
        (3, "Cape Town cluster", 20.6, -36.2, "center"),
    ):
        ax[k].text(
            x,
            y,
            n,
            fontsize=7.5,
            ha=ha,
            va="center",
            style="italic",
            zorder=8,
            bbox=dict(fc="white", ec="none", alpha=0.6, pad=0.6),
        )
    ax[0].set_title("Cables, landings and European pivots", pad=3)
    for a, l in zip(ax, "abcd"):
        a.text(
            0.015,
            0.985,
            l,
            transform=a.transAxes,
            fontsize=10.5,
            fontweight="bold",
            va="top",
            zorder=9,
            bbox=dict(fc="white", ec="none", pad=1.2),
        )
    h = [
        Line2D(
            [], [], marker="o", ls="", mfc=BLUE, mec="white", ms=7, label="node, two or more disjoint paths"
        ),
        Line2D(
            [],
            [],
            marker="o",
            ls="",
            mfc="white",
            mec=BLUE,
            ms=6,
            label="node, one path from two or more vantages",
        ),
        Line2D(
            [],
            [],
            marker="^",
            ls="",
            mfc="#6B6B6B",
            mec="white",
            ms=7,
            label="node, one vantage (diversity untestable)",
        ),
        Line2D(
            [],
            [],
            marker="X",
            ls="",
            mfc="#6B6B6B",
            mec="white",
            ms=7,
            label="node, no European exchange seen",
        ),
        Line2D([], [], marker="s", ls="", color="black", ms=4, label="cable landing"),
        Line2D([], [], marker=".", ls="", color="#A08A45", ms=4, label="RIPE Atlas probe"),
        Line2D(
            [],
            [],
            marker="s",
            ls="-",
            color=RED,
            lw=0.8,
            ms=4,
            label="exchange country seen on path (schematic)",
        ),
        Line2D([], [], color="#7FA8CF", lw=1, label="submarine cable (stylised route)"),
    ]
    fig.legend(
        handles=h,
        loc="lower center",
        ncol=2,
        fontsize=7.5,
        bbox_to_anchor=(0.5, 0),
        handletextpad=0.5,
        columnspacing=1.5,
        labelspacing=0.3,
    )
    return fig


if __name__ == "__main__":
    FIG.mkdir(exist_ok=True)
    figure = fig_map()
    figure.savefig(FIG / "fig_study_area_v2.png", dpi=DPI)
    print("saved", FIG / "fig_study_area_v2.png")

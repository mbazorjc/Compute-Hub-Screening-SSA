"""graphical_abstract_p1.py  (Paper 1: measurement and resilience; no energy or cost content)

Graphical abstract (Elsevier: readable at 5 x 13 cm; PDF accepted).
(a) Transit-country concentration: the 101 evidenced paths of 2 December by the European country they pivot
    through (direct = arrive at an exchange in the destination country itself).
(b) Pre-screen: lowest round-trip budget at which each study node shows a second path disjoint in transit country,
    five original gateways, optimistic estimator (range over the four harvest days) and conservative (lowest).

    python3 -I figure_code/graphical_abstract_p1.py

Reads:  attachment_paths.csv, results/m1_pair_thresholds_by_day.csv, results/common_mode_clusters.csv
Writes: figures/graphical_abstract_p1.pdf, figures/graphical_abstract_p1.png
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RES, FIG = ROOT / "results", ROOT / "figures"
FIG.mkdir(exist_ok=True)
plt.rcParams.update({
    "xtick.direction": "in", "ytick.direction": "in", "xtick.major.size": 3, "ytick.major.size": 3,
    "savefig.dpi": 600, "font.family": "DejaVu Sans", "font.size": 8, "axes.titlesize": 8.5, "axes.labelsize": 8,
    "xtick.labelsize": 7, "ytick.labelsize": 7, "legend.fontsize": 7, "axes.linewidth": 0.7,
    "axes.spines.top": False, "axes.spines.right": False, "axes.titlelocation": "left", "legend.frameon": False,
    "pdf.fonttype": 42})
BLUE, GREY, INK = "#1F5FA8", "#9A9A9A", "#333333"
GW5 = ["PT_Sines", "PT_Lisbon", "GB_Slough", "NL_Amsterdam", "AE_Dubai"]
STUDY = {"Lagos": "NG", "Abuja": "NG", "Kano": "NG", "Nairobi": "KE", "Chuka": "KE", "Cape Town": "ZA",
         "Johannesburg": "ZA", "Durban": "ZA", "Pretoria": "ZA", "Gqeberha": "ZA"}
NAME = {"GB": "United Kingdom", "NL": "Netherlands", "DE": "Germany", "ES": "Spain"}

AP = pd.read_csv(ROOT / "attachment_paths.csv")
assert len(AP) == 101, len(AP)
inter = AP.intermediates.fillna("").astype(str)
direct = int((inter == "").sum())
piv = inter[inter != ""].value_counts()
assert direct == 46 and int(piv.sum()) == 55 and int(piv.get("GB", 0)) == 32, (direct, piv.to_dict())

TH = pd.read_csv(RES / "m1_pair_thresholds_by_day.csv")
TH = TH[TH.gw.isin(GW5) & TH.city.isin(STUDY)].groupby(["day", "city"])[["L_nu2_opt", "L_nu2_con"]].min().reset_index()
CM = pd.read_csv(RES / "common_mode_clusters.csv"); n2a, ncl = int(CM.has_2africa.sum()), len(CM)

fig, (a, b) = plt.subplots(1, 2, figsize=(5.12, 2.55), layout="constrained", gridspec_kw={"width_ratios": [0.85, 1.2]})
labels = [NAME[k] for k in piv.index] + ["direct"]
vals = list(piv.values) + [direct]
ya = np.arange(len(vals))
a.barh(ya, vals, color=[BLUE] * len(piv) + [GREY], height=0.62)
for yi, v in zip(ya, vals):
    a.text(v + 1, yi, str(v), va="center", fontsize=7, color=INK)
a.set_yticks(ya); a.set_yticklabels(labels); a.invert_yaxis(); a.set_xlim(0, 58)
a.set_xlabel("Evidenced paths (of 101)")
a.set_title("a  Transit country, 2 Dec")

cap = 330
order = sorted(STUDY, key=lambda c: (TH[TH.city == c].L_nu2_opt.min(), c))
y = np.arange(len(order))
b.axvline(200, color=GREY, lw=0.8, ls="--")
for yi, c in zip(y, order):
    o = TH[TH.city == c].L_nu2_opt.replace(np.inf, np.nan).dropna()
    k = TH[TH.city == c].L_nu2_con.replace(np.inf, np.nan).dropna()
    if len(o):
        b.plot([o.min(), o.max()], [yi, yi], color=BLUE, lw=2.2, solid_capstyle="round", zorder=2)
        b.scatter([o.min(), o.max()], [yi, yi], color=BLUE, s=10, zorder=3)
    else:
        b.scatter([cap], [yi], color=GREY, marker="x", s=14, zorder=3)
    if len(k):
        b.scatter([k.min()], [yi], facecolor="white", edgecolor=INK, s=16, lw=0.8, zorder=4)
    elif len(o):
        b.scatter([cap], [yi], facecolor="white", edgecolor=INK, s=16, lw=0.8, zorder=4)
b.set_xlim(130, cap + 10); b.set_xticks([150, 200, 250, cap]); b.set_xticklabels(["150", "200", "250", "none"])
b.set_xlabel("Lowest budget with it (ms)")
b.set_yticks(y); b.set_yticklabels([f"{c} ({STUDY[c]})" for c in order]); b.invert_yaxis()
b.set_title("b  Second transit-country path")
b.plot([], [], color=BLUE, lw=2.2, label="optimistic, range over 4 days")
b.scatter([], [], facecolor="white", edgecolor=INK, s=16, lw=0.8, label="conservative, lowest over 4 days")
b.scatter([], [], color=GREY, marker="x", s=14, label="no second path on any day")
b.legend(loc="upper center", bbox_to_anchor=(0.4, -0.27), fontsize=6, handletextpad=0.3, borderaxespad=0, labelspacing=0.25)
fig.supxlabel("RIPE Atlas Anchoring Mesh, 17 African cities, December 2026; five original gateways in (b).\n"
              "A second transit-country path does not cover a cable cut or landing outage\n"
              + f"({n2a} of {ncl} landing clusters in the study countries carry 2Africa).", fontsize=6.0, color="#444444")
fig.savefig(FIG / "graphical_abstract_p1.pdf")
fig.savefig(FIG / "graphical_abstract_p1.png", dpi=200)
print("wrote", FIG / "graphical_abstract_p1.pdf", "pivots", piv.to_dict(), "direct", direct)

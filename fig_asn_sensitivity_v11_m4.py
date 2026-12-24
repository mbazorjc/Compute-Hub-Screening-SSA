"""fig_asn_sensitivity_v11_m4.py -- finding M4: the Dubai market indexed by destination network.

    python3 -I figure_code/fig_asn_sensitivity_v11_m4.py

Reads:  results/m4_asn_latency.csv, results/m4_asn_frontier.csv (from m4_asn_sensitivity.py)
Writes: figures/fig_asn_sensitivity_v11_m4.png (600 dpi, ticks inwards)
(a) Best RTT to Dubai on 2 December: the single FLAG anchor (AS15412) against the best of the five control networks.
(b, c) Study-country pairs (of 50) with two paths disjoint in European exchange countries within Lambda, single
anchor (dashed) against ASN-indexed Dubai market (solid), per day; (b) nu_opt, (c) nu_con.
"""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RES, FIG = ROOT / "results", ROOT / "figures"
plt.rcParams.update({"xtick.direction": "in", "ytick.direction": "in", "savefig.dpi": 600, "font.family": "DejaVu Sans",
                     "font.size": 8, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#666666",
                     "xtick.color": "#666666", "ytick.color": "#666666", "axes.labelcolor": "#191919"})
DAYCOL = {"2026-12-02": "#257de0", "2026-12-10": "#f47230", "2026-12-13": "#00b894", "2026-12-16": "#f2a600"}
DAYMK = {"2026-12-02": "o", "2026-12-10": "s", "2026-12-13": "^", "2026-12-16": "D"}
LAB = {"2026-12-02": "2 Dec", "2026-12-10": "10 Dec", "2026-12-13": "13 Dec", "2026-12-16": "16 Dec"}

L = pd.read_csv(RES / "m4_asn_latency.csv"); F = pd.read_csv(RES / "m4_asn_frontier.csv")
fig, ax = plt.subplots(1, 3, figsize=(6.3, 2.7), gridspec_kw=dict(width_ratios=[1.25, 1, 1]))

d = L[L.day == "2026-12-02"].sort_values("best_ms").reset_index(drop=True)
for i, r in d.iterrows():
    ax[0].plot([r.best_ms, r.flag_as15412_ms], [i, i], color="#bdbdbd", lw=2, solid_capstyle="round", zorder=1)
    ax[0].scatter(r.flag_as15412_ms, i, s=22, facecolor="white", edgecolor="#666666", lw=1.2, zorder=2)
    ax[0].scatter(r.best_ms, i, s=22, color="#257de0", edgecolor="white", lw=1, zorder=3)
    if r.gain_ms > 0.5: ax[0].text(r.flag_as15412_ms + 8, i, r.best_network, ha="left", va="center", fontsize=6, color="#666666")
ax[0].axvline(200, color="#999999", ls=":", lw=1)
ax[0].set_yticks(range(len(d))); ax[0].set_yticklabels([f"{c} ({k})" for c, k in zip(d.city, d.cc)], fontsize=7)
ax[0].set_xlim(60, 355); ax[0].set_xticks([100, 200, 300]); ax[0].set_xlabel("Best RTT to Dubai, 2 Dec (ms)")
ax[0].scatter([], [], s=22, facecolor="white", edgecolor="#666666", label="FLAG anchor (AS15412)")
ax[0].scatter([], [], s=22, color="#257de0", label="best of five networks")
ax[0].legend(loc="lower left", fontsize=6, frameon=False, bbox_to_anchor=(-0.02, 1.0))
ax[0].set_title("(a)", loc="left", fontsize=8, x=-0.42)

for k, col in ((1, "nu2_opt"), (2, "nu2_con")):
    for day in DAYCOL:
        for var, ls in (("single", "--"), ("asn", "-")):
            s = F[(F.day == day) & (F.variant == var)].groupby("lambda_ms")[col].sum()
            ax[k].plot(s.index, s.values, ls=ls, lw=1.5 if var == "asn" else 1.2, color=DAYCOL[day],
                       marker=DAYMK[day] if var == "asn" else None, ms=3.5, mec="white", mew=0.6)
    ax[k].set_xscale("log"); ax[k].set_xticks([100, 200, 400, 800]); ax[k].set_xticklabels(["100", "200", "400", "800"])
    ax[k].minorticks_off(); ax[k].set_xlim(90, 850); ax[k].set_ylim(0, 16)
    ax[k].axvline(200, color="#999999", ls=":", lw=1); ax[k].set_xlabel(r"Round-trip budget $\Lambda$ (ms)")
    ax[k].grid(axis="y", color="#eeeeee", lw=0.6)
    ax[k].set_title(["", r"(b) two paths, $\nu^{\mathrm{opt}}$", r"(c) two paths, $\nu^{\mathrm{con}}$"][k], loc="left", fontsize=8)
ax[1].set_ylabel("Study-country pairs (of 50)")
h = [plt.Line2D([], [], color=DAYCOL[x], marker=DAYMK[x], ms=3.5, lw=1.5, label=LAB[x]) for x in DAYCOL]
h += [plt.Line2D([], [], color="#666666", ls="-", lw=1.5, label="Dubai by ASN"), plt.Line2D([], [], color="#666666", ls="--", lw=1.2, label="FLAG anchor only")]
ax[2].legend(handles=h, fontsize=6, frameon=False, loc="upper left")
fig.tight_layout(w_pad=1.0)
FIG.mkdir(exist_ok=True); fig.savefig(FIG / "fig_asn_sensitivity_v11_m4.png", bbox_inches="tight")
print("wrote", FIG / "fig_asn_sensitivity_v11_m4.png")

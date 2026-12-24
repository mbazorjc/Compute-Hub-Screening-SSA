"""fig_destination_network_r1.py -- lead figure, revision 1: the destination network decides which cities meet a
round-trip threshold. 28 days (25 Nov-22 Dec 2026), 112 windows at 03/09/15/21 UTC; best vantage per city per window.
Reads results/rev1/ext28/{temporal_city_gateway.csv, network_vs_market_contrasts.csv}; writes figures/fig_destination_network_r1.png"""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D

ROOT = Path(__file__).resolve().parent.parent
E = ROOT / "results" / "rev1" / "ext28"
plt.rcParams.update({"xtick.direction": "in", "ytick.direction": "in", "font.family": "DejaVu Sans", "font.size": 8.5,
                     "axes.titlesize": 8.5, "axes.labelsize": 8.5, "legend.fontsize": 7, "xtick.labelsize": 7.5,
                     "ytick.labelsize": 7.5, "axes.linewidth": 0.7, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.titlelocation": "left", "legend.frameon": False})
BLUE, RED, INK, GREY, ORANGE = "#1F5FA8", "#C2410C", "#222222", "#8A8A8A", "#D97706"
T = pd.read_csv(E / "temporal_city_gateway.csv")
DUB = ["AE_Dubai", "AE_Dubai_AS15802", "AE_Dubai_AS3491", "AE_Dubai_AS42473", "AE_Dubai_AS57187"]
EUR = ["PT_Sines", "PT_Lisbon", "GB_Slough", "NL_Amsterdam", "FR_Paris", "ES_Madrid", "DE_Frankfurt"]
ANY_DUBAI_SHARE = {"Johannesburg": 112 / 112, "Chuka": 79 / 112, "Lagos": 15 / 112, "Dar es Salaam": 112 / 112}  # union over networks per window
order = ["Lagos", "Abuja", "Kano", "Nairobi", "Chuka", "Johannesburg", "Cape Town", "Durban", "Pretoria", "Gqeberha", "Dar es Salaam"]
cc = {"Lagos": "NG", "Abuja": "NG", "Kano": "NG", "Nairobi": "KE", "Chuka": "KE", "Johannesburg": "ZA", "Cape Town": "ZA",
      "Durban": "ZA", "Pretoria": "ZA", "Gqeberha": "ZA", "Dar es Salaam": "TZ (context)"}
rows = []
for c in order:
    s = T[T.city == c].set_index("gw")
    d = s.loc[DUB]; b = d.median_ms.idxmin(); e = s.loc[EUR]; be = e.median_ms.idxmin()
    rows.append(dict(city=c, a15=s.loc["AE_Dubai", "median_ms"], a15p95=s.loc["AE_Dubai", "p95_ms"],
                     bd=d.loc[b, "median_ms"], bdp95=d.loc[b, "p95_ms"], bdn=b.replace("AE_Dubai_", "").replace("AE_Dubai", "AS15412"),
                     be=e.loc[be, "median_ms"], s15=s.loc["AE_Dubai", "share_le200_all"],
                     sd=ANY_DUBAI_SHARE.get(c, d.share_le200_all.max()),
                     se=1.0 if e.share_le200_all.max() >= 0.98 else e.share_le200_all.max()))
R = pd.DataFrame(rows).iloc[::-1].reset_index(drop=True)
fig = plt.figure(figsize=(7.0, 5.4))
gs = fig.add_gridspec(2, 2, width_ratios=[2.3, 1.0], height_ratios=[3.0, 1.05], left=0.17, right=0.98, top=0.95,
                      bottom=0.08, wspace=0.08, hspace=0.5)
ax = fig.add_subplot(gs[0, 0]); y = np.arange(len(R))
for i, r in R.iterrows():
    ax.plot([r.bd, r.a15], [i, i], color="#C9D6E8", lw=3, solid_capstyle="round", zorder=1)
    ax.plot([r.bd, r.bdp95], [i, i], color=BLUE, lw=0.8, zorder=2)
ax.scatter(R.a15, y, s=26, facecolor="white", edgecolor=INK, lw=1, zorder=3, label="Dubai, AS15412 (original gateway)")
ax.scatter(R.bd, y, s=26, color=BLUE, zorder=4, label="Dubai, fastest of five networks")
ax.scatter(R.be, y, s=16, marker="s", color=GREY, zorder=3, label="Fastest European gateway")
for i, r in R.iterrows():
    if r.bdn != "AS15412" and r.a15 - r.bd > 40:
        ax.text(r.bd - 6, i + 0.28, r.bdn, ha="right", va="bottom", fontsize=6.3, color=BLUE)
ax.axvline(200, color=RED, lw=0.8, ls=":", zorder=0)
ax.set_yticks(y, [f"{c}  {cc[c].split()[0]}" for c in R.city]); ax.set_xlim(40, 480)
ax.set_xlabel("Median window-minimum RTT, 28 days (ms); line to p95"); ax.axhline(0.5, color="#DDDDDD", lw=0.6)
ax.set_title(r"$\bf{a}$  Same market, different network")
ax.legend(loc="upper center", bbox_to_anchor=(0.68, -0.11), ncol=3, handletextpad=0.2, columnspacing=0.9)
# (b) shares of windows within 200 ms
ax2 = fig.add_subplot(gs[0, 1], sharey=ax)
w = 0.26
ax2.barh(y + w, R.s15 * 100, height=w, color="white", edgecolor=INK, lw=0.7)
ax2.barh(y, R.sd * 100, height=w, color=BLUE)
ax2.barh(y - w, R.se * 100, height=w, color=GREY)
ax2.set_xlim(0, 105); ax2.set_xticks([0, 50, 100]); ax2.tick_params(labelleft=False)
ax2.set_xlabel("Windows ≤ 200 ms (%)"); ax2.set_title(r"$\bf{b}$  Share of 112 windows")
# (c) paired contrasts
C = pd.read_csv(E / "network_vs_market_contrasts.csv").set_index("contrast")
lab = [("dubai_5_networks", "Network varies\n(5 in Dubai)"), ("AS12008_3_markets", "Market varies\n(AS12008: 3)"),
       ("portugal_sines_vs_lisbon", "Two networks,\nPortugal"), ("europe_7_gateways", "All 7 European\ngateways")]
ax3 = fig.add_subplot(gs[1, :]); pos = ax3.get_position(); ax3.set_position([0.30, pos.y0, 0.68, pos.height])
for j, (k, t) in enumerate(lab[::-1]):
    r = C.loc[k]
    ax3.plot([r.p25_ms, r.p75_ms], [j, j], color=BLUE if j == 3 else GREY, lw=7, solid_capstyle="butt")
    ax3.plot([r.p75_ms, r.p95_ms], [j, j], color=BLUE if j == 3 else GREY, lw=0.9)
    ax3.plot([r.median_ms] * 2, [j - 0.22, j + 0.22], color=INK, lw=1.4)
    ax3.text(r.p95_ms + 6, j, f"{r.median_ms:.0f}", va="center", fontsize=6.8)
ax3.set_yticks(range(4), [t.replace("\n", " ") for _, t in lab[::-1]], fontsize=7.2); ax3.set_xlim(0, 260); ax3.set_ylim(-0.6, 3.6)
ax3.set_xlabel("Spread in window-minimum RTT at a fixed source anchor, same window (ms)"); ax3.set_title(r"$\bf{c}$  Varying the network moves RTT more than varying the market")
ax3.text(258, 2.0, "box p25–p75, bar median, whisker p95;\n4,267 probe-windows (Portugal 4,160; Europe 3,807)", ha="right", va="center", fontsize=6.5, color=GREY)
fig.savefig(ROOT / "figures" / "fig_destination_network_r1.png", dpi=300)
print(R[["city", "a15", "bd", "bdn", "be", "s15", "sd", "se"]].to_string())

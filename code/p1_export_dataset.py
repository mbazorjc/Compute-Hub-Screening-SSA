"""p1_export_dataset.py -- Paper 1: writes the released city-level connectivity and cable-resilience dataset.

    python3 -I p1_export_dataset.py [paper1_folder]

Reads only Paper-1 results (no cost or energy file) and writes dataset/*.csv plus dataset/manifest.csv.
Every table is a re-labelled copy or a deterministic aggregation of a file in results/; the asserts below tie the
dataset to the numbers printed in manuscript_p1.tex, and the script fails if any of them drifts.

Tables written (column dictionary: dataset/DATA_DICTIONARY.md)
  D1 p1_latency_pairs.csv           node x gateway, 2 December: best/worst RTT, distance, stretch, hairpin
  D2 p1_latency_repeat.csv          node x gateway over 10/13/16 December: best RTT and its range
  D3 p1_dubai_network_control.csv   vantage x Dubai destination network (five anchors within 0.6 km), 2 December
  D4 p1_transit_paths.csv           one row per evidenced attachment path (2 December): transit countries
  D5 p1_path_diversity.csv          day x node x gateway: evidenced attachments, nu_opt, nu_con
  D6 p1_pair_thresholds.csv         day x node x gateway: lowest RTT budget for nu>=1, nu_opt>=2, nu_con>=2
  D7 p1_transit_closure.csv         transit-country closure: pairs cut / degraded
  D8 p1_landing_clusters.csv        landing clusters in the study countries, systems (topology only)
  D9 p1_common_mode_by_node.csv     node x reach d_max: clusters in reach, 2Africa / single-cluster common mode
  D10 p1_node_capacity.csv          built data-centre capacity by node (central, low, high)
  D11 p1_node_screen.csv            THE PRE-SCREEN: day x node x budget: eligible at nu=1 / nu_opt>=2 / nu_con>=2
                                    (five original gateways), with capacity and the 500 km common-mode flags
"""
import hashlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent
RES, RH, OUT = ROOT / "results", ROOT / "results" / "reharvest", ROOT / "dataset"
OUT.mkdir(exist_ok=True)
GW5 = ["PT_Sines", "PT_Lisbon", "GB_Slough", "NL_Amsterdam", "AE_Dubai"]
STUDY = {"Lagos": "NG", "Abuja": "NG", "Kano": "NG", "Nairobi": "KE", "Chuka": "KE", "Cape Town": "ZA",
         "Johannesburg": "ZA", "Durban": "ZA", "Pretoria": "ZA", "Gqeberha": "ZA"}
SWEEP = [50, 100, 150, 200, 250, 400, 800]
DAYS = ["2026-12-02", "2026-12-10", "2026-12-13", "2026-12-16"]
written = {}


def put(name, df):
    df.to_csv(OUT / name, index=False)
    written[name] = len(df)


# D1 latency, 2 December
L = pd.read_csv(RES / "latency_by_node_gateway.csv").rename(columns={
    "city": "node", "gw": "gateway", "tau_best": "tau_best_ms", "tau_worst": "tau_worst_ms", "n_vantage": "n_vantages",
    "km": "great_circle_km", "hairpin_ms": "hairpin_ms", "spread_ms": "vantage_spread_ms"})
L.insert(0, "day", "2026-12-02")
assert len(L) == 85 and L.node.nunique() == 17
assert round(L.rho.min(), 2) == 1.31 and round(L.rho.max(), 2) == 11.46
put("p1_latency_pairs.csv", L)

# D2 repeat latency
S = pd.read_csv(RH / "stability.csv").rename(columns={"city": "node", "gw": "gateway", "days": "n_days",
                                                         "best": "tau_best_ms", "range_ms": "range_ms", "range_pct": "range_pct"})
put("p1_latency_repeat.csv", S)

# D3 Dubai destination-network control
C = pd.read_csv(ROOT / "dubai_asn_control.csv").rename(columns={"dst_asn": "dest_asn", "probe": "vantage_probe",
                                                                 "city": "node", "rtt_min": "rtt_min_ms"})
C.insert(0, "day", "2026-12-02")
assert len(C) == 114, len(C)
put("p1_dubai_network_control.csv", C)

# D4 evidenced attachment paths and their transit countries
A = pd.read_csv(ROOT / "attachment_paths.csv").rename(columns={
    "city": "node", "probe": "vantage_probe", "gw": "gateway", "dest": "dest_country", "chain": "exchange_countries",
    "intermediates": "transit_countries", "n_inter": "n_transit_countries"})
A.insert(0, "day", "2026-12-02")
assert len(A) == 101 and int((A.n_transit_countries == 0).sum()) == 46 and int(A.n_transit_countries.max()) == 1
piv = A.transit_countries.dropna().value_counts().to_dict()
assert piv == {"GB": 32, "NL": 13, "DE": 9, "ES": 1}, piv
put("p1_transit_paths.csv", A)

# D5 path diversity by day (2 December from nu_conventions, later days from the re-harvest)
N2 = pd.read_csv(RES / "nu_conventions.csv").assign(day="2026-12-02")[["day", "city", "gw", "n_evidenced", "nu_opt", "nu_con"]]
ND = pd.concat([N2, pd.read_csv(RH / "nu_by_day.csv")], ignore_index=True).rename(columns={"city": "node", "gw": "gateway"})
put("p1_path_diversity.csv", ND)

# D6 thresholds by day (Dubai per network on 10/13/16 December)
T = pd.read_csv(RES / "m4_asn_pair_thresholds.csv").rename(columns={
    "city": "node", "gw": "gateway", "n_vantage": "n_vantages", "L_nu1": "lambda_nu1_ms",
    "L_nu2_opt": "lambda_nu2_opt_ms", "L_nu2_con": "lambda_nu2_con_ms", "network": "dest_network"})
put("p1_pair_thresholds.csv", T)

# D7 transit-country closure
P = pd.read_csv(RES / "closure_pivot.csv").rename(columns={"pivot": "closed_country", "cut": "pairs_cut_list"})
uk = P[(P.closed_country == "GB") & (P.scope == "study countries")].iloc[0]
assert (uk.pairs_not_destined_there, uk.pairs_cut) == (23, 8)
assert int(P[(P.scope == "study countries") & (P.closed_country != "GB")].pairs_cut.sum()) == 0
put("p1_transit_closure.csv", P)

# D8 landing clusters, D9 common mode
LC = pd.read_csv(RES / "landing_clusters.csv")
CM = pd.read_csv(RES / "common_mode_clusters.csv")
assert len(CM) == 8 and int(CM.has_2africa.sum()) == 7 and int(CM.only_2africa.sum()) == 2
LC = LC.merge(CM[["cluster", "has_2africa", "only_2africa"]], on="cluster", how="left")
put("p1_landing_clusters.csv", LC)
CN = pd.read_csv(RES / "common_mode_by_node.csv").rename(columns={"city": "node"})
put("p1_common_mode_by_node.csv", CN)

# D10 capacity
MW = pd.read_csv(ROOT / "node_it_mw.csv").rename(columns={"city": "node"})
assert round(MW.it_mw.sum(), 1) == 410.3
put("p1_node_capacity.csv", MW)

# D11 the pre-screen
TH = pd.read_csv(RES / "m1_pair_thresholds_by_day.csv")
TH = TH[TH.gw.isin(GW5) & TH.city.isin(STUDY)]
mw = MW.set_index("node")
cm5 = CN[CN.d_max_km == 500].set_index("node")
rows = []
for day in DAYS:
    D = TH[TH.day == day]
    for node, cc in STUDY.items():
        d = D[D.city == node]
        for lam in SWEEP:
            r = dict(day=day, node=node, cc=cc, lambda_ms=lam,
                     n_gateways_nu1=int((d.L_nu1 <= lam).sum()),
                     n_gateways_nu2_opt=int((d.L_nu2_opt <= lam).sum()),
                     n_gateways_nu2_con=int((d.L_nu2_con <= lam).sum()),
                     n_gateways_untested=int(((d.L_nu1 <= lam) & (d.n_evidenced < 2)).sum()))
            for k in ("nu1", "nu2_opt", "nu2_con"):
                r[f"eligible_{k}"] = r[f"n_gateways_{k}"] > 0
            r.update(it_mw=float(mw.it_mw.get(node, 0.0)), it_mw_low=float(mw.it_mw_low.get(node, 0.0)),
                     it_mw_high=float(mw.it_mw_high.get(node, 0.0)),
                     clusters_500km=int(cm5.n_clusters[node]),
                     twoafrica_every_cluster_500km=bool(cm5.twoafrica_at_every_cluster[node]),
                     single_cluster_500km=bool(cm5.single_cluster[node]),
                     cable_disjoint_paths_demonstrable=int(cm5.cable_nu_demonstrable[node]))
            rows.append(r)
NS = pd.DataFrame(rows)
for c in ("it_mw", "it_mw_low", "it_mw_high"):
    NS[c] = NS[c].fillna(0.0)

# checks against the manuscript
s = NS[(NS.day == "2026-12-02") & (NS.lambda_ms == 200)]
assert sorted(s[s.eligible_nu2_opt].node) == ["Cape Town", "Durban", "Johannesburg", "Nairobi"]
assert round(s[s.eligible_nu2_opt].it_mw.sum(), 3) == 320.375
assert int(s.n_gateways_nu1.sum()) == 39 and int(s.n_gateways_nu2_opt.sum()) == 9 and int(s.n_gateways_nu2_con.sum()) == 5
assert int(s.n_gateways_untested.sum()) == 24
cbd = pd.read_csv(RES / "capacity_by_day.csv")
for _, r in cbd.iterrows():
    q = NS[(NS.day == r.day) & (NS.lambda_ms == r.lambda_ms)]
    col = "nu2_opt" if r.estimator == "nu_opt" else "nu2_con"
    assert int(q[f"n_gateways_{col}"].sum()) == r.pairs, (r.day, r.lambda_ms, r.estimator)
    assert abs(q[q[f"eligible_{col}"]].it_mw.sum() - r.it_mw) < 1e-6, (r.day, r.lambda_ms, r.estimator)
t = NS[NS.lambda_ms == 200]
lo = min(t[t.day == d].query(f"eligible_{k}").it_mw.sum() for d in DAYS for k in ("nu2_opt", "nu2_con"))
hi = max(t[t.day == d].query(f"eligible_{k}").it_mw.sum() for d in DAYS for k in ("nu2_opt", "nu2_con"))
assert (round(lo, 1), round(hi, 1)) == (93.0, 372.7), (lo, hi)
put("p1_node_screen.csv", NS)

man = []
for name, n in written.items():
    man.append(dict(file=name, rows=n, sha256=hashlib.sha256((OUT / name).read_bytes()).hexdigest()))
pd.DataFrame(man).to_csv(OUT / "manifest.csv", index=False)
print(pd.DataFrame(man).to_string(index=False))
print("all dataset checks passed: 39/9/5/24 pairs at 200 ms; 320.375 MW; 93.0-372.7 MW; capacity_by_day reproduced;"
      " 2Africa 7 of 8 (sole at 2); UK closure 8 of 23; 46 direct + 55 transit paths")

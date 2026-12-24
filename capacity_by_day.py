"""capacity_by_day.py -- which study nodes hold a second exchange-country path within a round-trip budget, per day,
and the built capacity they hold (manuscript v10, Sections 6.5-6.6 and the abstract). Read-only on its inputs.

    python3 capacity_by_day.py [data_folder]

Reads:  results/m4_pair_thresholds.csv (2 December harvest), results/reharvest/ping_raw.csv,
        results/reharvest/trace_hops.csv, results/reharvest/hop_names.csv, trace_hops_full_annotated.csv
        (hop names), node_it_mw.csv
Writes: results/capacity_by_day.csv   one row per day, estimator and budget: pairs, node set, MW (central/low/high)

Later days repeat Eq. (6) of the manuscript: tau_{p,g} is the minimum ping RTT of vantage p to gateway g that day;
nu is the largest set of attachments with pairwise disjoint intermediate European exchange countries, counted only
over attachments with tau <= Lambda. The exchange registry and the two estimators are those of reharvest.py.
Only the five original gateways enter, as in the stability table.
"""
import itertools, sys
from pathlib import Path
import numpy as np, pandas as pd

HERE = Path(__file__).resolve().parent
DATA = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE
RES, RH = DATA / "results", DATA / "results" / "reharvest"
FIX = {"Abuja, Nigeria": "Abuja", "Kano, Nigeria": "Kano", "Johannesburg, South Africa": "Johannesburg", "Ebene, Mauritius": "Ebene"}
GW = ["PT_Sines", "PT_Lisbon", "GB_Slough", "NL_Amsterdam", "AE_Dubai"]
STUDY = ("NG", "KE", "ZA")
REG = {"LINX-PEER-LON1": "GB", "LINX-PEER-LON2": "GB", "LONAP-PEERING": "GB", "NL-AMSIX-PEERINGLAN1": "NL", "NL-ix": "NL",
       "Frys-IX-PEERINGLAN-IPV4": "NL", "NL-OPEN-PEERING": "NL", "DE-CIX-LIS-IXP-IPv4": "PT", "PTSERVIDOR-AT-GIGAPIX-1": "PT",
       "DE-CIX-FRA-IXP": "DE", "DE-CIX-MAD-IXP-IPV4": "ES"}   # copied from reharvest.py
BUDGETS = [150, 200, 250]


def packing(sets):
    V = sorted(set(sets), key=sorted)
    for k in range(len(V), 0, -1):
        if any(all(not (a & b) for a, b in itertools.combinations(c, 2)) for c in itertools.combinations(V, k)): return k
    return 0


MW = pd.read_csv(DATA / "node_it_mw.csv").set_index("city")
def mw(nodes):
    return tuple(round(float(MW.loc[list(nodes), c].fillna(0).sum()), 3) if nodes else 0.0 for c in ("it_mw", "it_mw_low", "it_mw_high"))

rows = []
# --- 2 December: the frontier thresholds already computed by connectivity_analysis.py
P = pd.read_csv(RES / "m4_pair_thresholds.csv"); P = P[P.cc.isin(STUDY)]
for L in BUDGETS:
    for est, col in (("nu_opt", "L_nu2_opt"), ("nu_con", "L_nu2_con")):
        q = P[P[col] <= L]; nodes = sorted(set(q.city))
        rows.append(dict(day="2026-12-02", lambda_ms=L, estimator=est, pairs=len(q), nodes="; ".join(nodes), n_nodes=len(nodes),
                         **dict(zip(("it_mw", "it_mw_low", "it_mw_high"), mw(nodes)))))

# --- later days: recompute Eq. (6) from the re-harvest
cc_of = P.drop_duplicates("city").set_index("city").cc.to_dict()
R = pd.read_csv(RH / "ping_raw.csv"); R["city"] = R.city.replace(FIX)
tau = R[R.gw.isin(GW)].groupby(["day", "city", "gw", "probe"]).rtt.min()
T = pd.read_csv(RH / "trace_hops.csv"); T["city"] = T.city.replace(FIX); T = T[(T.rtt < 1000) | T.rtt.isna()]
K = pd.concat([pd.read_csv(RH / "hop_names.csv"),
               pd.read_csv(DATA / "trace_hops_full_annotated.csv")[["ip", "netname", "descr"]]]).drop_duplicates("ip")
T = T.merge(K, on="ip", how="left"); T["netname"] = T.netname.fillna("").astype(str).str.strip()
E = T[T.netname.isin(REG) & T.gw.isin(GW) & T.city.isin(cc_of)].copy(); E["x"] = E.netname.map(REG)
att = {k: frozenset(s.x) - {k[2].split("_")[0]} for k, s in E.groupby(["day", "city", "gw", "probe"])}
for day in sorted({k[0] for k in att}):
    for L in BUDGETS:
        for est in ("nu_opt", "nu_con"):
            ok = []
            for (d, c, g) in sorted({k[:3] for k in att if k[0] == day}):
                I = [v for (d2, c2, g2, p), v in att.items() if (d2, c2, g2) == (d, c, g) and tau.get((d, c, g, p), np.inf) <= L]
                n = packing(I) if est == "nu_opt" else (packing([i for i in I if i]) if I else 0)
                if est == "nu_con" and I: n = max(1, n)
                if n >= 2: ok.append((c, g))
            nodes = sorted({c for c, _ in ok})
            rows.append(dict(day=day, lambda_ms=L, estimator=est, pairs=len(ok), nodes="; ".join(nodes), n_nodes=len(nodes),
                             pair_list="; ".join(f"{c}>{g}" for c, g in ok), **dict(zip(("it_mw", "it_mw_low", "it_mw_high"), mw(nodes)))))
D = pd.DataFrame(rows)
D["share_of_built"] = (D.it_mw / MW.it_mw.sum()).round(4)
D.to_csv(RES / "capacity_by_day.csv", index=False)
if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 120)
    print(D[D.lambda_ms == 200].drop(columns=["lambda_ms"]).to_string(index=False))
    print("\nBuilt total", round(MW.it_mw.sum(), 3), "| five nodes with nu_opt>=2 at any budget:",
          mw(["Cape Town", "Durban", "Johannesburg", "Lagos", "Nairobi"]))

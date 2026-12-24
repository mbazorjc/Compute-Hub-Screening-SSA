"""thresholds_by_day.py -- lowest round-trip budget at which each (day, node, gateway) shows one path or two disjoint
paths, and Nigerian qualification by gateway set. No cost or energy input.

    python3 thresholds_by_day.py

Reads   results/m4_pair_thresholds.csv (2 December), results/capacity_by_day.csv (cross-check),
        results/reharvest/ping_raw.csv, trace_hops.csv, hop_names.csv; trace_hops_full_annotated.csv (hop names)
Writes  results/m1_pair_thresholds_by_day.csv, results/m1_nigeria_qualification.csv

Later days: tau is the per-day minimum ping RTT of a vantage to a gateway; nu is the largest set of attachments with
pairwise-disjoint intermediate European exchange countries over attachments with tau <= Lambda. The gateway set
"G5+DubaiASN" uses the FOUR added networks of the Dubai control; "G5+Dubai6" also adds the two anchors registered 7 and
91 km away, for comparison only: the script checks that they change no Nigerian threshold.
"""
import itertools
from pathlib import Path
import numpy as np, pandas as pd

HERE = Path(__file__).resolve().parent
LAMBDAS = [50, 100, 150, 200, 250, 400, 800]
STUDY = ("NG", "KE", "ZA")
NG = ("Lagos", "Abuja", "Kano")
FIX = {"Abuja, Nigeria": "Abuja", "Kano, Nigeria": "Kano", "Johannesburg, South Africa": "Johannesburg", "Ebene, Mauritius": "Ebene"}
REG = {"LINX-PEER-LON1": "GB", "LINX-PEER-LON2": "GB", "LONAP-PEERING": "GB", "NL-AMSIX-PEERINGLAN1": "NL", "NL-ix": "NL",
       "Frys-IX-PEERINGLAN-IPV4": "NL", "NL-OPEN-PEERING": "NL", "DE-CIX-LIS-IXP-IPv4": "PT", "PTSERVIDOR-AT-GIGAPIX-1": "PT",
       "DE-CIX-FRA-IXP": "DE", "DE-CIX-MAD-IXP-IPV4": "ES"}   # copied from reharvest.py / capacity_by_day.py
GW5 = ["PT_Sines", "PT_Lisbon", "GB_Slough", "NL_Amsterdam", "AE_Dubai"]
DUBAI_ASN = ["AE_Dubai_AS15802", "AE_Dubai_AS3491", "AE_Dubai_AS42473", "AE_Dubai_AS57187"]
DISTANT = ["AE_Dubai_AS215024", "AE_Dubai_AS36236"]
EU3 = ["DE_Frankfurt", "FR_Paris", "ES_Madrid"]
GSETS = {"G5": GW5, "G5+DubaiASN": GW5 + DUBAI_ASN, "G5+DubaiASN+FR/PA/MA": GW5 + DUBAI_ASN + EU3,
         "G5+Dubai6": GW5 + DUBAI_ASN + DISTANT}


def packing(sets):
    V = sorted(set(sets), key=sorted)
    for k in range(len(V), 0, -1):
        if any(all(not (a & b) for a, b in itertools.combinations(c, 2)) for c in itertools.combinations(V, k)): return k
    return 0


def nu(I, est):
    if est == "nu_opt": return packing(I)
    return max(1, packing([i for i in I if i])) if I else 0


def load(data):
    RES, RH = data / "results", data / "results" / "reharvest"
    P = pd.read_csv(RES / "m4_pair_thresholds.csv"); P = P[P.cc.isin(STUDY)]
    cc_of = P.drop_duplicates("city").set_index("city").cc.to_dict()
    G = pd.read_csv(RH / "ping_raw.csv"); G["city"] = G.city.replace(FIX); G = G[G.city.isin(cc_of)]
    tau = G.groupby(["day", "city", "gw", "probe"]).rtt.min()
    T = pd.read_csv(RH / "trace_hops.csv"); T["city"] = T.city.replace(FIX); T = T[(T.rtt < 1000) | T.rtt.isna()]
    K = pd.concat([pd.read_csv(RH / "hop_names.csv"),
                   pd.read_csv(data / "trace_hops_full_annotated.csv")[["ip", "netname", "descr"]]]).drop_duplicates("ip")
    T = T.merge(K, on="ip", how="left"); T["netname"] = T.netname.fillna("").astype(str).str.strip()
    E = T[T.netname.isin(REG) & T.city.isin(cc_of)].copy(); E["x"] = E.netname.map(REG)
    att = {k: frozenset(s.x) - {k[2].split("_")[0]} for k, s in E.groupby(["day", "city", "gw", "probe"])}
    return P, tau, att, RES


def thresholds_later(tau, att):
    """Per (day, city, gw): lowest tau at which nu>=2 under each estimator, and best tau (nu=1)."""
    rows = []
    best = tau.groupby(level=[0, 1, 2]).min()
    keys = sorted(set(best.index) | {k[:3] for k in att})
    for (d, c, g) in keys:
        A = sorted(((tau.get((d, c, g, p), np.inf), v) for (d2, c2, g2, p), v in att.items() if (d2, c2, g2) == (d, c, g)),
                   key=lambda t: t[0])
        r = dict(day=d, city=c, gw=g, n_evidenced=len(A), L_nu1=float(best.get((d, c, g), np.inf)))
        for est in ("nu_opt", "nu_con"):
            th = np.inf
            for i in range(len(A)):
                if not np.isfinite(A[i][0]): break
                if nu([v for _, v in A[:i + 1]], est) >= 2: th = A[i][0]; break
            r[f"L_nu2_{est[3:]}"] = th
        rows.append(r)
    return pd.DataFrame(rows)


def main():
    data = HERE
    P, tau, att, RES = load(data)
    TL = thresholds_later(tau, att)
    T2 = P.assign(day="2026-12-02")[["day", "city", "gw", "n_evidenced", "L_nu1", "L_nu2_opt", "L_nu2_con"]]
    TH = pd.concat([T2, TL], ignore_index=True)
    TH.to_csv(RES / "m1_pair_thresholds_by_day.csv", index=False)
    C = pd.read_csv(RES / "capacity_by_day.csv")
    for _, r in C[C.day != "2026-12-02"].iterrows():
        col = "L_nu2_opt" if r.estimator == "nu_opt" else "L_nu2_con"
        n = int(((TL.day == r.day) & TL.gw.isin(GW5) & (TL[col] <= r.lambda_ms)).sum())
        assert n == r.pairs, ("capacity_by_day mismatch", r.day, r.lambda_ms, r.estimator, n, r.pairs)
    print("check: capacity_by_day.csv pair counts reproduced (10, 13, 16 Dec; 150/200/250 ms; both estimators)")
    nig = []
    for gs, gws in GSETS.items():
        for d in sorted(TH.day.unique()):
            X = TH[(TH.day == d) & TH.gw.isin(gws)]
            for L in LAMBDAS:
                for est in ("nu_opt", "nu_con"):
                    col = f"L_nu2_{est[3:]}"; q = X[(X[col] <= L) & X.city.isin(NG)]
                    nig.append(dict(gateway_set=gs, day=d, estimator=est, lambda_ms=L,
                                    nigerian_nodes_two_paths="; ".join(sorted(set(q.city))) or "none",
                                    pairs="; ".join(f"{c}>{g} ({t:.1f})" for c, g, t in zip(q.city, q.gw, q[col])),
                                    lagos_threshold_ms=float(X[X.city == "Lagos"][col].min())))
    N = pd.DataFrame(nig); N.to_csv(RES / "m1_nigeria_qualification.csv", index=False)
    a, b = (N[N.gateway_set == k].lagos_threshold_ms.values for k in ("G5+DubaiASN", "G5+Dubai6"))
    assert np.array_equal(a, b), "the two distant Dubai anchors change a Nigerian threshold"
    print("check: adding the two distant Dubai anchors changes no Nigerian threshold")
    print(N[N.lambda_ms == 800].pivot_table(index=["gateway_set", "day"], columns="estimator", values="lagos_threshold_ms").round(1).to_string())


if __name__ == "__main__":
    main()

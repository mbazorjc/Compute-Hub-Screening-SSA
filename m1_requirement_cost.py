"""m1_requirement_cost.py -- cost of the two-path requirement for every round-trip budget, by harvest day, estimator
and gateway set (manuscript v11, finding M1). Read-only on its inputs; does not touch hub_milp.py or its outputs.

    python3 -I m1_requirement_cost.py [--data DIR] [--costs FILE] [--costs-islanded FILE] [--dmax 500] [--tag SUFFIX]

Reads:
    --costs           per-site annual cost, columns city, case (grid|islanded), cost_musd_yr
                      (default results/hub_site_costs.csv, as written by hub_milp.py)
    --costs-islanded  optional: take the islanded rows from this file instead of --costs
    results/m4_pair_thresholds.csv     2 December thresholds (five original gateways)
    results/physical_vs_logical.csv    domestic landing clusters within d_max (reach rule, assumed)
    results/reharvest/ping_raw.csv, trace_hops.csv, hop_names.csv; trace_hops_full_annotated.csv (hop names)
    results/vcl_cost.csv               only to check that Z* is reproduced where the two overlap
Writes (results/, suffix --tag):
    m1_cost_by_lambda.csv          base case (2 December, five original gateways): one row per case x Lambda
    m1_cost_band.csv               Delta Z for gateway set x day x estimator x Lambda x case
    m1_nigeria_qualification.csv   Nigerian nodes with two paths, gateway set x day x estimator x Lambda
    m1_band_edges.csv              Delta Z as a step function of a continuous budget (intervals [from_ms, to_ms))
    m1_pair_thresholds_by_day.csv  lowest budget at which each (day, city, gateway) shows nu>=2, both estimators

Eligibility is hub_milp.py's rule: a node is eligible at (Lambda, requirement) if any gateway in the set meets the
budget for that requirement and the node reaches >= 1 domestic landing cluster within d_max. Z* = min over eligible
sites; Delta Z = Z*(two paths) - Z*(one path). Later days repeat capacity_by_day.py's method: tau is the per-day
minimum ping RTT of a vantage to a gateway; nu is the largest set of attachments with pairwise-disjoint intermediate
European exchange countries over attachments with tau <= Lambda; nu = 1 needs only the per-day best tau <= Lambda.
Ties: sites whose cost is within a relative 1e-6 of the minimum are tied; the reported site is the first in
alphabetical order and the full tie set is listed. Near-optimal set: Z_s <= 1.05 Z*, as in hub_milp.py.
"""
import argparse, itertools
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
DUBAI_ASN = ["AE_Dubai_AS15802", "AE_Dubai_AS215024", "AE_Dubai_AS3491", "AE_Dubai_AS36236", "AE_Dubai_AS42473",
             "AE_Dubai_AS57187"]
EU3 = ["DE_Frankfurt", "FR_Paris", "ES_Madrid"]
GSETS = {"G5": GW5, "G5+DubaiASN": GW5 + DUBAI_ASN, "G5+DubaiASN+FR/PA/MA": GW5 + DUBAI_ASN + EU3}
TOL = 1e-6


def packing(sets):
    V = sorted(set(sets), key=sorted)
    for k in range(len(V), 0, -1):
        if any(all(not (a & b) for a, b in itertools.combinations(c, 2)) for c in itertools.combinations(V, k)): return k
    return 0


def nu(I, est):
    if est == "nu_opt": return packing(I)
    return max(1, packing([i for i in I if i])) if I else 0


def load(data, costs, costs_isl):
    RES, RH = data / "results", data / "results" / "reharvest"
    S = pd.read_csv(costs)
    if costs_isl:
        S = pd.concat([S[S.case != "islanded"], pd.read_csv(costs_isl).query("case == 'islanded'")])
    Z = {case: g.set_index("city").cost_musd_yr.to_dict() for case, g in S.groupby("case")}
    P = pd.read_csv(RES / "m4_pair_thresholds.csv"); P = P[P.cc.isin(STUDY)]
    R = pd.read_csv(RES / "physical_vs_logical.csv").set_index("city")
    # later days, as capacity_by_day.py
    cc_of = P.drop_duplicates("city").set_index("city").cc.to_dict()
    G = pd.read_csv(RH / "ping_raw.csv"); G["city"] = G.city.replace(FIX); G = G[G.city.isin(cc_of)]
    tau = G.groupby(["day", "city", "gw", "probe"]).rtt.min()
    T = pd.read_csv(RH / "trace_hops.csv"); T["city"] = T.city.replace(FIX); T = T[(T.rtt < 1000) | T.rtt.isna()]
    K = pd.concat([pd.read_csv(RH / "hop_names.csv"),
                   pd.read_csv(data / "trace_hops_full_annotated.csv")[["ip", "netname", "descr"]]]).drop_duplicates("ip")
    T = T.merge(K, on="ip", how="left"); T["netname"] = T.netname.fillna("").astype(str).str.strip()
    E = T[T.netname.isin(REG) & T.city.isin(cc_of)].copy(); E["x"] = E.netname.map(REG)
    att = {k: frozenset(s.x) - {k[2].split("_")[0]} for k, s in E.groupby(["day", "city", "gw", "probe"])}
    return Z, P, R, tau, att, RES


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


def site_pick(Zc, elig):
    if not elig: return np.nan, "no eligible site", "", ""
    zs = min(Zc[c] for c in elig)
    tie = sorted(c for c in elig if Zc[c] <= zs * (1 + TOL))
    near = sorted(c for c in elig if Zc[c] <= 1.05 * zs)
    return zs, tie[0], "; ".join(tie), "; ".join(near)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--data", default=str(HERE)); a.add_argument("--costs", default=None)
    a.add_argument("--costs-islanded", default=None); a.add_argument("--dmax", type=int, default=500)
    a.add_argument("--tag", default="")
    v = a.parse_args(); data = Path(v.data)
    costs = Path(v.costs) if v.costs else data / "results" / "hub_site_costs.csv"
    Z, P, R, tau, att, RES = load(data, costs, v.costs_islanded)
    reach = lambda c: c in R.index and R.loc[c, f"clusters_{v.dmax}km"] >= 1

    # threshold tables: 2 December from the frontier file (five original gateways only), later days recomputed
    TL = thresholds_later(tau, att)
    T2 = P.assign(day="2026-12-02")[["day", "city", "gw", "n_evidenced", "L_nu1", "L_nu2_opt", "L_nu2_con"]]
    TH = pd.concat([T2, TL], ignore_index=True)
    TH.to_csv(RES / f"m1_pair_thresholds_by_day{v.tag}.csv", index=False)

    # check: reproduce capacity_by_day.csv pair counts (five original gateways, later days)
    cbd = data / "results" / "capacity_by_day.csv"
    if cbd.exists() and not v.tag:
        C = pd.read_csv(cbd)
        for _, r in C[C.day != "2026-12-02"].iterrows():
            col = "L_nu2_opt" if r.estimator == "nu_opt" else "L_nu2_con"
            n = int(((TL.day == r.day) & TL.gw.isin(GW5) & (TL[col] <= r.lambda_ms)).sum())
            assert n == r.pairs, ("capacity_by_day mismatch", r.day, r.lambda_ms, r.estimator, n, r.pairs)
        print("check: capacity_by_day.csv pair counts reproduced (10, 13, 16 Dec; 150/200/250 ms; both estimators)")

    days = sorted(TH.day.unique())
    band, nig = [], []
    for gs, gws in GSETS.items():
        for d in days:
            X = TH[(TH.day == d) & TH.gw.isin(gws)]
            traced = sorted(set(X.gw))
            missing = [g for g in gws if g not in traced]
            note = ""
            if missing and d == "2026-12-02":
                note = ("2 December: no traceroute to " + ", ".join(m for m in missing if m in DUBAI_ASN)
                        + " (ping-only control)" * any(m in DUBAI_ASN for m in missing)
                        + ("; " + ", ".join(m for m in missing if m in EU3) + " not harvested") * any(m in EU3 for m in missing))
            Q = X.groupby("city")[["L_nu1", "L_nu2_opt", "L_nu2_con"]].min()
            for L in LAMBDAS:
                for est in ("nu_opt", "nu_con"):
                    col = f"L_nu2_{est[3:]}"
                    # Nigerian qualification (two paths within L), any reach
                    q = X[(X[col] <= L) & X.city.isin(NG)]
                    nig.append(dict(gateway_set=gs, day=d, estimator=est, lambda_ms=L,
                                    nigerian_nodes_two_paths="; ".join(sorted(set(q.city))) or "none",
                                    pairs="; ".join(f"{c}>{g} ({t:.1f})" for c, g, t in zip(q.city, q.gw, q[col])),
                                    lagos_threshold_ms=float(X[(X.city == "Lagos")][col].min()) if (X.city == "Lagos").any() else np.inf,
                                    note=note))
                    for case, Zc in Z.items():
                        e1 = sorted(c for c in Zc if c in Q.index and Q.loc[c, "L_nu1"] <= L and reach(c))
                        e2 = sorted(c for c in Zc if c in Q.index and Q.loc[c, col] <= L and reach(c))
                        z1, s1, t1, n1 = site_pick(Zc, e1); z2, s2, t2, n2 = site_pick(Zc, e2)
                        if not e1: status = "no eligible site (one path)"
                        elif not e2: status = "no eligible site (two paths)"
                        else: status = "ok"
                        band.append(dict(gateway_set=gs, day=d, estimator=est, lambda_ms=L, case=case, d_max_km=v.dmax,
                                         z1_musd=z1, site1=s1, tie1=t1, z2_musd=z2, site2=s2, tie2=t2, near2_5pct=n2,
                                         delta_z_musd=(z2 - z1) if status == "ok" else np.nan, status=status,
                                         eligible2="; ".join(e2), note=note))
    # continuous budget: Delta Z as a step function of Lambda between the measured thresholds (grid and islanded)
    steps = []
    for gs, gws in GSETS.items():
        for d in days:
            Q = TH[(TH.day == d) & TH.gw.isin(gws)].groupby("city")[["L_nu1", "L_nu2_opt", "L_nu2_con"]].min()
            for est in ("nu_opt", "nu_con"):
                col = f"L_nu2_{est[3:]}"
                br = sorted({x for x in np.r_[Q.L_nu1.values, Q[col].values] if np.isfinite(x)} | {0.0})
                for case, Zc in Z.items():
                    prev = None
                    for lo, hi in zip(br, br[1:] + [np.inf]):
                        e1 = [c for c in Zc if c in Q.index and Q.loc[c, "L_nu1"] <= lo and reach(c)]
                        e2 = [c for c in Zc if c in Q.index and Q.loc[c, col] <= lo and reach(c)]
                        z1, s1, _, _ = site_pick(Zc, e1); z2, s2, _, _ = site_pick(Zc, e2)
                        key = (s1, s2, round(z2 - z1, 6) if e1 and e2 else None)
                        if prev and prev["key"] == key: prev["to_ms"] = hi; continue
                        prev = dict(gateway_set=gs, day=d, estimator=est, case=case, from_ms=lo, to_ms=hi, site1=s1, site2=s2,
                                    delta_z_musd=(z2 - z1) if e1 and e2 else np.nan, key=key)
                        steps.append(prev)
    ST = pd.DataFrame(steps).drop(columns="key")
    ST.to_csv(RES / f"m1_band_edges{v.tag}.csv", index=False)
    B = pd.DataFrame(band); N = pd.DataFrame(nig)
    B.to_csv(RES / f"m1_cost_band{v.tag}.csv", index=False); N.to_csv(RES / f"m1_nigeria_qualification{v.tag}.csv", index=False)

    # base table: 2 December, five original gateways
    base = B[(B.gateway_set == "G5") & (B.day == "2026-12-02")]
    rows = []
    for case in Z:
        for L in LAMBDAS:
            o = base[(base.case == case) & (base.lambda_ms == L) & (base.estimator == "nu_opt")].iloc[0]
            c = base[(base.case == case) & (base.lambda_ms == L) & (base.estimator == "nu_con")].iloc[0]
            rows.append(dict(case=case, lambda_ms=L, z1_musd=o.z1_musd, site1=o.site1, tie1=o.tie1,
                             z2opt_musd=o.z2_musd, site2opt=o.site2, tie2opt=o.tie2, near2opt=o.near2_5pct,
                             z2con_musd=c.z2_musd, site2con=c.site2, tie2con=c.tie2, near2con=c.near2_5pct,
                             dz_opt_musd=o.delta_z_musd, dz_con_musd=c.delta_z_musd, status_opt=o.status, status_con=c.status))
    BT = pd.DataFrame(rows); BT.to_csv(RES / f"m1_cost_by_lambda{v.tag}.csv", index=False)

    # check against vcl_cost.csv where it overlaps (only meaningful on hub_milp's own cost file)
    vc = data / "results" / "vcl_cost.csv"
    if vc.exists() and costs.resolve() == (data / "results" / "hub_site_costs.csv").resolve() and not v.costs_islanded:
        V = pd.read_csv(vc); V = V[V.d_max_km == v.dmax].drop_duplicates(["case", "lambda_ms", "requirement"])
        n = 0
        for _, r in V.iterrows():
            b = BT[(BT.case == r.case) & (BT.lambda_ms == r.lambda_ms)].iloc[0]
            mine = {"L_nu1": b.z1_musd, "L_nu2_opt": b.z2opt_musd, "L_nu2_con": b.z2con_musd}[r.requirement]
            assert abs(mine - r.z_star_musd) < 1e-9, (r.case, r.lambda_ms, r.requirement, mine, r.z_star_musd); n += 1
        lam_v = sorted(V.lambda_ms.unique())
        print(f"check: {n} z_star values of vcl_cost.csv reproduced at d_max={v.dmax} km (Lambda {lam_v}); "
              f"Lambda {[L for L in LAMBDAS if L not in lam_v]} absent there because no site is eligible")
    pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 60)
    print(BT.round(2).to_string(index=False))
    return B, N, BT


if __name__ == "__main__":
    main()

"""dubai_by_network.py -- the Dubai market indexed by destination network, and market/network variance shares.
No cost or energy input.

    python3 dubai_by_network.py

"single": the Dubai market is the FLAG anchor (AS15412). "asn": the market qualifies if ANY of its five control
networks does (AS15412, AS15802, AS3491, AS42473, AS57187; anchors registered within 0.6 km). "asn_ext" adds AS215024
(7 km away) for reference only and is not used in the paper. AS36236 (91 km) is never used here.
2 December: per-network ping only (dubai_asn_control.csv). 10/13/16 December: ping and traceroute.
The "untested" column uses the first-version testability rule; r1_anynetwork.py gives both rules.

Writes results/m4_asn_latency.csv, m4_asn_pair_thresholds.csv, m4_asn_frontier.csv, m4_market_network_variance.csv
"""
import itertools
from pathlib import Path
import numpy as np, pandas as pd

HERE = Path(__file__).resolve().parent
DATA = HERE; RES = DATA / "results"; RH = RES / "reharvest"
FIX = {"Abuja, Nigeria": "Abuja", "Kano, Nigeria": "Kano", "Johannesburg, South Africa": "Johannesburg", "Ebene, Mauritius": "Ebene"}
STUDY = ("NG", "KE", "ZA")
GW5 = ["PT_Sines", "PT_Lisbon", "GB_Slough", "NL_Amsterdam", "AE_Dubai"]
DUBAI = {"AE_Dubai": "AS15412", "AE_Dubai_AS15802": "AS15802", "AE_Dubai_AS3491": "AS3491",
         "AE_Dubai_AS42473": "AS42473", "AE_Dubai_AS57187": "AS57187"}          # the five control networks
DUBAI_EXT = dict(DUBAI, AE_Dubai_AS215024="AS215024")                           # + 7 km anchor, reference only
AS12008 = ["DE_Frankfurt", "FR_Paris", "ES_Madrid"]                              # one /16, one ASN
SWEEP = [50, 100, 150, 200, 250, 400, 800]
REG = {"LINX-PEER-LON1": "GB", "LINX-PEER-LON2": "GB", "LONAP-PEERING": "GB", "NL-AMSIX-PEERINGLAN1": "NL", "NL-ix": "NL",
       "Frys-IX-PEERINGLAN-IPV4": "NL", "NL-OPEN-PEERING": "NL", "DE-CIX-LIS-IXP-IPv4": "PT", "PTSERVIDOR-AT-GIGAPIX-1": "PT",
       "DE-CIX-FRA-IXP": "DE", "DE-CIX-MAD-IXP-IPV4": "ES"}   # copied from capacity_by_day.py / reharvest.py


def packing(sets):
    W = sorted(set(sets), key=sorted)
    for k in range(len(W), 0, -1):
        if any(all(not (x & y) for x, y in itertools.combinations(c, 2)) for c in itertools.combinations(W, k)): return k
    return 0


def nu(I, est):
    if est == "opt": return packing(I)
    return max(1, packing([i for i in I if i])) if I else 0


def thresholds(att):
    """att: list of (tau, frozenset) for evidenced attachments. Lowest Lambda at which nu >= 2 (Eq. 6)."""
    ev = sorted((t, s) for t, s in att if np.isfinite(t))
    out = {}
    for est in ("opt", "con"):
        out[f"L_nu2_{est}"] = next((ev[i][0] for i in range(len(ev)) if nu([s for _, s in ev[:i + 1]], est) >= 2), np.inf)
    return out


# ------------------------------------------------------------------ 2 December
P = pd.read_csv(RES / "m4_pair_thresholds.csv")
P = P[P.cc.isin(STUDY)].copy(); P["day"] = "2026-12-02"
cc_of = P.drop_duplicates("city").set_index("city").cc.to_dict(); nodes = sorted(cc_of)
C = pd.read_csv(DATA / "dubai_asn_control.csv"); C["city"] = C.city.replace(FIX)
c2 = C[C.city.isin(nodes)].groupby(["city", "dst_asn"]).agg(L_nu1=("rtt_min", "min"), n_vantage=("probe", "nunique")).reset_index()
inv = {v: k for k, v in DUBAI.items()}
rows = []
for r in P.itertuples():
    rows.append(dict(day=r.day, cc=r.cc, city=r.city, gw=r.gw, source="m4_pair_thresholds", n_vantage=r.n_vantage,
                     n_evidenced=r.n_evidenced, L_nu1=r.L_nu1, L_nu2_opt=r.L_nu2_opt, L_nu2_con=r.L_nu2_con))
for r in c2.itertuples():
    if r.dst_asn == "AS15412" or r.dst_asn not in inv: continue      # FLAG is already the AE_Dubai gateway row
    rows.append(dict(day="2026-12-02", cc=cc_of[r.city], city=r.city, gw=inv[r.dst_asn], source="dubai_asn_control (ping only)",
                     n_vantage=r.n_vantage, n_evidenced=0, L_nu1=r.L_nu1, L_nu2_opt=np.inf, L_nu2_con=np.inf))

# ------------------------------------------------------------------ 10, 13, 16 December
R = pd.read_csv(RH / "ping_raw.csv"); R["city"] = R.city.replace(FIX)
tau = R.groupby(["day", "city", "gw", "probe"]).rtt.min()
T = pd.read_csv(RH / "trace_hops.csv"); T["city"] = T.city.replace(FIX); T = T[(T.rtt < 1000) | T.rtt.isna()]
K = pd.concat([pd.read_csv(RH / "hop_names.csv"),
               pd.read_csv(DATA / "trace_hops_full_annotated.csv")[["ip", "netname", "descr"]]]).drop_duplicates("ip")
T = T.merge(K, on="ip", how="left"); T["netname"] = T.netname.fillna("").astype(str).str.strip()
E = T[T.netname.isin(REG) & T.city.isin(nodes)].copy(); E["x"] = E.netname.map(REG)
att = {k: frozenset(s.x) - {k[2].split("_")[0]} for k, s in E.groupby(["day", "city", "gw", "probe"])}
GWALL = GW5 + [g for g in DUBAI_EXT if g != "AE_Dubai"] + AS12008
tau_g = {k: s.droplevel([0, 1, 2]) for k, s in tau.groupby(level=[0, 1, 2])}
for day in sorted(R.day.unique()):
    for c in nodes:
        for g in GWALL:
            tp = tau_g.get((day, c, g))
            if tp is None or not len(tp): continue
            A_ = [(tau.get((day, c, g, p), np.inf), v) for (d, c2_, g2, p), v in att.items() if (d, c2_, g2) == (day, c, g)]
            rows.append(dict(day=day, cc=cc_of[c], city=c, gw=g, source="reharvest", n_vantage=len(tp), n_evidenced=len(A_),
                             L_nu1=float(tp.min()), **thresholds(A_)))
TH = pd.DataFrame(rows)
TH["network"] = TH.gw.map(DUBAI_EXT).fillna(TH.gw.map(lambda g: "AS12008" if g in AS12008 else ""))
TH.to_csv(RES / "m4_asn_pair_thresholds.csv", index=False)

# ------------------------------------------------------------------ market-level pairs under each variant
def market_pairs(day, variant):
    """One row per (node, market) over the five original markets: Sines, Lisbon, Slough, Amsterdam, Dubai."""
    t = TH[TH.day == day]
    eur = t[t.gw.isin(GW5[:4])][["cc", "city", "gw", "n_evidenced", "L_nu1", "L_nu2_opt", "L_nu2_con"]]
    nets = {"single": ["AE_Dubai"], "asn": list(DUBAI), "asn_ext": list(DUBAI_EXT)}[variant]
    d = t[t.gw.isin(nets)]
    dub = d.groupby(["cc", "city"]).agg(n_evidenced=("n_evidenced", "max"), L_nu1=("L_nu1", "min"),
                                        L_nu2_opt=("L_nu2_opt", "min"), L_nu2_con=("L_nu2_con", "min")).reset_index()
    best = d.loc[d.groupby("city").L_nu1.idxmin()].set_index("city").gw
    dub["gw"] = "Dubai"; dub["best_net"] = dub.city.map(best)
    return pd.concat([eur, dub], ignore_index=True)


days = sorted(TH.day.unique()); FR = []
for day in days:
    for variant in ("single", "asn", "asn_ext"):
        if day == "2026-12-02" and variant == "asn_ext": continue
        M = market_pairs(day, variant)
        for cc in STUDY:
            s = M[M.cc == cc]
            for L in SWEEP:
                lat = s[s.L_nu1 <= L]
                FR.append(dict(day=day, variant=variant, cc=cc, lambda_ms=L, pairs=len(s), latency=len(lat),
                               nu2_opt=int((s.L_nu2_opt <= L).sum()), nu2_con=int((s.L_nu2_con <= L).sum()),
                               untested=int((lat.n_evidenced < 2).sum()),
                               dubai_latency=int((lat.gw == "Dubai").sum()),
                               dubai_nu2_opt=int(((s.gw == "Dubai") & (s.L_nu2_opt <= L)).sum()),
                               dubai_nu2_con=int(((s.gw == "Dubai") & (s.L_nu2_con <= L)).sum()),
                               nu2_opt_pairs="; ".join(f"{a}>{b}" for a, b in zip(s.city[s.L_nu2_opt <= L], s.gw[s.L_nu2_opt <= L])),
                               nu2_con_pairs="; ".join(f"{a}>{b}" for a, b in zip(s.city[s.L_nu2_con <= L], s.gw[s.L_nu2_con <= L]))))
FRd = pd.DataFrame(FR); FRd.to_csv(RES / "m4_asn_frontier.csv", index=False)

# ------------------------------------------------------------------ latency: FLAG vs best Dubai network
LT = []
for day in days:
    s1 = market_pairs(day, "single"); s2 = market_pairs(day, "asn")
    for c in nodes:
        f = s1[(s1.city == c) & (s1.gw == "Dubai")]; b = s2[(s2.city == c) & (s2.gw == "Dubai")]
        if not len(b): continue
        fl = float(f.L_nu1.iloc[0]) if len(f) else np.nan
        LT.append(dict(day=day, cc=cc_of[c], city=c, flag_as15412_ms=round(fl, 2), best_ms=round(float(b.L_nu1.iloc[0]), 2),
                       best_network=DUBAI[b.best_net.iloc[0]], gain_ms=round(fl - float(b.L_nu1.iloc[0]), 2)))
LTd = pd.DataFrame(LT); LTd.to_csv(RES / "m4_asn_latency.csv", index=False)

# ------------------------------------------------------------------ variance: market vs network (all 17 nodes)
def r2(y, *X):
    Xm = np.column_stack([np.ones(len(y))] + [pd.get_dummies(x.astype(str), drop_first=True).values.astype(float) for x in X])
    b, *_ = np.linalg.lstsq(Xm, y, rcond=None); e = y - Xm @ b
    return 1 - (e @ e) / ((y - y.mean()) @ (y - y.mean()))


MKT = {"PT_Sines": "PT", "PT_Lisbon": "PT", "GB_Slough": "GB", "NL_Amsterdam": "NL", "DE_Frankfurt": "DE", "FR_Paris": "FR",
       "ES_Madrid": "ES", **{g: "AE" for g in DUBAI}}
NET = {"PT_Sines": "AS214213", "PT_Lisbon": "AS62416", "GB_Slough": "AS5607", "NL_Amsterdam": "AS1101",
       **{g: "AS12008" for g in AS12008}, **DUBAI}       # ASNs from anchors_all.csv (RIPE Atlas registry)
VR = []
O = pd.read_csv(DATA / "latency_obs_free.csv"); O["city"] = O.city.replace(FIX)
e2 = O[O.gw.isin(GW5[:4])][["probe", "city", "gw", "rtt_min"]]
dc = C.copy(); dc["gw"] = dc.dst_asn.map(inv); dc = dc[dc.gw.notna()][["probe", "city", "gw", "rtt_min"]]
sets = {"2026-12-02 (4 European gateways + 5 Dubai control networks)": pd.concat([e2, dc])}
for day in days[1:]:
    q = R[(R.day == day) & R.gw.isin(list(MKT))].groupby(["probe", "city", "gw"]).rtt.min().rename("rtt_min").reset_index()
    sets[f"{day} (all 12 market-network pairs)"] = q
    sets[f"{day} (European 7 pairs only)"] = q[~q.gw.str.startswith("AE_")]
for lab, d in sets.items():
    y = d.rtt_min.values.astype(float); m = d.gw.map(MKT); n = d.gw.map(NET)
    VR.append(dict(sample=lab, n=len(d), market_levels=m.nunique(), network_levels=n.nunique(), pair_levels=d.gw.nunique(),
                   r2_market=round(r2(y, m), 4), r2_network=round(r2(y, n), 4), r2_market_network_pair=round(r2(y, d.gw), 4),
                   r2_node=round(r2(y, d.city), 4), r2_pair_plus_node=round(r2(y, d.gw, d.city), 4)))
VRd = pd.DataFrame(VR); VRd.to_csv(RES / "m4_market_network_variance.csv", index=False)

if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 90)
    print(LTd.to_string(index=False))
    f = FRd.groupby(["day", "variant", "lambda_ms"])[["pairs", "latency", "nu2_opt", "nu2_con", "untested"]].sum()
    print(f.to_string())
    print(VRd.to_string(index=False))

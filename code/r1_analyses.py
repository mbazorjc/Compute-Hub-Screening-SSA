"""r1_analyses.py -- revision 1 analyses for Paper 1, from the stored records only.

    python3 -I r1_analyses.py [paper1_folder]

Writes results/rev1/:
  denominators.csv            per day: pairs, in budget, insufficient evidence, testable, pass/fail per estimator
                              (reviewer's table), under the original rule and under the within-budget testability rule
  persistent_pairs.csv        pairs passing the optimistic rule on all four days
  case_table_2dec.csv         the nine optimistic passes of 2 December, one row per attachment in the disjoint set
  dubai_network_cases.csv     Dubai market on 2 December: AS15412 vs best network, the two new latency passes
  reconcile_gateways.csv      14 harvested gateways vs 12 analysed; which analyses use which
  reconcile_d2.csv            the 221 node x gateway records of D2 and the 17 empty cells
  capacity_shares.csv         unrounded capacity shares: pair-average, per gateway (buyer tied to one gateway), any-gateway
  label_validation.csv        every European exchange address: registry label, PeeringDB exchange, member ASN, ambiguity
  nu_sensitivity_labels.csv   pairs with two paths at 200 ms when ambiguous labels are dropped or treated as shared
  screen_vs_landing_rule.csv  landing-distance rules and the 2 Dec screen as predictors of later-day qualification
Inputs that came from outside the stored records (PeeringDB, RIPE Atlas re-query) are read from results/rev1/ext_*.csv
when present; the script says when they are missing.
"""
import itertools
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent
RES, RH, OUT = ROOT / "results", ROOT / "results" / "reharvest", ROOT / "results" / "rev1"
OUT.mkdir(parents=True, exist_ok=True)
STUDY = ("NG", "KE", "ZA")
GW5 = ["PT_Sines", "PT_Lisbon", "GB_Slough", "NL_Amsterdam", "AE_Dubai"]
FIX = {"Abuja, Nigeria": "Abuja", "Kano, Nigeria": "Kano", "Johannesburg, South Africa": "Johannesburg", "Ebene, Mauritius": "Ebene"}
REG = {"LINX-PEER-LON1": "GB", "LINX-PEER-LON2": "GB", "LONAP-PEERING": "GB", "NL-AMSIX-PEERINGLAN1": "NL", "NL-ix": "NL",
       "Frys-IX-PEERINGLAN-IPV4": "NL", "NL-OPEN-PEERING": "NL", "DE-CIX-LIS-IXP-IPv4": "PT", "PTSERVIDOR-AT-GIGAPIX-1": "PT",
       "DE-CIX-FRA-IXP": "DE", "DE-CIX-MAD-IXP-IPV4": "ES"}
AMBIG = {"NL-ix", "NL-OPEN-PEERING"}   # multi-country fabric (PeeringDB: NL-ix in 12 cities) / not in PeeringDB
LAM = 200.0


def packing(sets):
    V = sorted(set(sets), key=sorted)
    for k in range(len(V), 0, -1):
        for c in itertools.combinations(V, k):
            if all(not (a & b) for a, b in itertools.combinations(c, 2)):
                return k, c
    return 0, ()


def nu(I, est):
    if not I:
        return 0
    if est == "opt":
        return packing(I)[0]
    return max(1, packing([i for i in I if i])[0])


# ------------------------------------------------------------------ attachments with per-attachment tau, all days
def load_attachments(drop=None, wildcard=None):
    """Return {(day, city, gw, probe): (tau, frozenset countries, frozenset exchange names)} for study-country cities.
    drop: exchange netnames ignored (treated as no evidence); wildcard: netnames whose country is unknown (shared with all)."""
    T2 = pd.read_csv(ROOT / "trace_hops_full_annotated.csv").assign(day="2026-12-02", window=-1)
    T2["city"] = T2.city.replace(FIX)
    TL = pd.read_csv(RH / "trace_hops.csv"); TL["city"] = TL.city.replace(FIX)
    K = pd.concat([pd.read_csv(RH / "hop_names.csv"), T2[["ip", "netname", "descr"]]]).drop_duplicates("ip")
    TL = TL.merge(K, on="ip", how="left")
    T = pd.concat([T2[["day", "window", "gw", "probe", "cc", "city", "hop", "ip", "rtt", "netname"]],
                   TL[["day", "window", "gw", "probe", "cc", "city", "hop", "ip", "rtt", "netname"]]])
    T = T[(T.rtt < 1000) | T.rtt.isna()]
    T["netname"] = T.netname.fillna("").astype(str).str.strip()
    T = T[T.cc.isin(STUDY)]
    E = T[T.netname.isin(REG)].copy()
    if drop:
        E = E[~E.netname.isin(drop)]
    # ping minima: 2 Dec from latency_obs_free, later days from ping_raw
    O = pd.read_csv(ROOT / "latency_obs_free.csv"); O["city"] = O.city.replace(FIX)
    t2 = O.assign(day="2026-12-02").set_index(["day", "city", "gw", "probe"]).rtt_min
    G = pd.read_csv(RH / "ping_raw.csv"); G["city"] = G.city.replace(FIX)
    tl = G.groupby(["day", "city", "gw", "probe"]).rtt.min()
    tau = pd.concat([t2, tl])
    att = {}
    for k, s in E.groupby(["day", "city", "gw", "probe"]):
        dest = k[2].split("_")[0]
        x = set(s.netname.map(REG))
        if wildcard and set(s.netname) & wildcard:
            x |= {"*"}
        att[k] = (float(tau.get(k, np.inf)), frozenset(x) - {dest}, frozenset(s.netname))
    return att, tau


def nu_wild(I, est):
    """Wildcard '*' overlaps every other set (unknown country could be any)."""
    def disjoint(a, b):
        if "*" in a or "*" in b:
            return not (a and b) and not ("*" in a and "*" in b)  # an empty (direct) set never overlaps
        return not (a & b)
    V = sorted(set(I), key=sorted)
    if est == "con":
        V = [v for v in V if v]
    for k in range(len(V), 0, -1):
        for c in itertools.combinations(V, k):
            if all(disjoint(a, b) for a, b in itertools.combinations(c, 2)):
                return k if est == "opt" else max(1, k)
    return 0 if est == "opt" or not I else 1


def pair_table(att, tau, lam=LAM, nufun=nu):
    best = tau.groupby(level=[0, 1, 2]).min()
    rows = []
    P = pd.read_csv(RES / "m4_pair_thresholds.csv"); cc_of = P.drop_duplicates("city").set_index("city").cc.to_dict()
    for (d, c, g), b in best.items():
        if g not in GW5 or cc_of.get(c) not in STUDY:
            continue
        A = [(t, x) for (d2, c2, g2, p), (t, x, _) in att.items() if (d2, c2, g2) == (d, c, g)]
        inb = [x for t, x in A if t <= lam]
        rows.append(dict(day=d, city=c, gw=g, best=b, in_budget=b <= lam, n_ev=len(A), n_ev_inb=len(inb),
                         nu_opt=nufun(inb, "opt"), nu_con=nufun(inb, "con")))
    return pd.DataFrame(rows)


def denominators(PT, rule):
    out = []
    for d, g in PT.groupby("day"):
        ib = g[g.in_budget]
        test = ib[(ib.n_ev >= 2) if rule == "original" else (ib.n_ev_inb >= 2)]
        out.append(dict(rule=rule, day=d, pairs=len(g), in_budget=len(ib), insufficient=len(ib) - len(test),
                        testable=len(test), opt_pass=int((test.nu_opt >= 2).sum()), opt_fail=int((test.nu_opt < 2).sum()),
                        con_pass=int((test.nu_con >= 2).sum()), con_fail=int((test.nu_con < 2).sum())))
    return pd.DataFrame(out)


att, tau = load_attachments()
PT = pair_table(att, tau)
assert (PT.groupby("day").size() == 50).all(), PT.groupby("day").size()
DEN = pd.concat([denominators(PT, "original"), denominators(PT, "within_budget")])
DEN.to_csv(OUT / "denominators.csv", index=False)
orig = DEN[DEN.rule == "original"].set_index("day")
assert list(orig.loc[["2026-12-02", "2026-12-10", "2026-12-13", "2026-12-16"], "opt_pass"]) == [9, 8, 7, 6], orig
assert list(orig.testable) == [15, 16, 17, 17]

# persistent pairs (optimistic, all four days)
pp = PT[PT.in_budget & (PT.nu_opt >= 2)].groupby(["city", "gw"]).day.nunique()
pers = pp[pp == 4].reset_index()[["city", "gw"]]
pers.to_csv(OUT / "persistent_pairs.csv", index=False)
assert len(pers) == 6

# ------------------------------------------------------------------ case table, 2 December
A = pd.read_csv(ROOT / "anchors_all.csv").set_index("probe")
R2 = pd.read_csv(ROOT / "latency_raw_free.csv"); R2["city"] = R2.city.replace(FIX)
tw = R2.groupby(["gw", "probe"]).t.agg(["min", "max"])
H1 = pd.read_csv(ROOT / "trace_hops_full_annotated.csv")
h1 = H1[H1.hop == 1].drop_duplicates(["probe"]).set_index("probe")
ext = OUT / "ext_trace_times_2dec.csv"
TT = pd.read_csv(ext) if ext.exists() else None
pdb = OUT / "ext_peeringdb_netixlan.csv"
PDB = pd.read_csv(pdb).set_index("ip") if pdb.exists() else None
EX = pd.read_csv(ROOT / "trace_hops_full_annotated.csv"); EX = EX[EX.netname.isin(REG)]
rows = []
for _, r in PT[(PT.day == "2026-12-02") & PT.in_budget & (PT.nu_opt >= 2)].iterrows():
    cand = [(p, x) for (d, c, g, p), (t, x, n) in att.items() if (d, c, g) == ("2026-12-02", r.city, r.gw) and t <= LAM]
    k, chosen = packing([x for _, x in cand])
    used = set()
    for x in chosen:
        p = next(p for p, y in cand if y == x and p not in used); used.add(p)
        ex = EX[(EX.probe == p) & (EX.gw == r.gw)]
        ips = ";".join(sorted(set(ex.ip)))
        member = ";".join(f"{ip}=AS{int(PDB.loc[ip, 'asn'])}@{PDB.loc[ip, 'ix_name']}" for ip in sorted(set(ex.ip))
                          if PDB is not None and ip in PDB.index) if PDB is not None else ""
        t0, t1 = tw.loc[(r.gw, p)] if (r.gw, p) in tw.index else (np.nan, np.nan)
        tr = ""
        if TT is not None:
            q = TT[(TT.gw == r.gw) & (TT.probe == p)]
            tr = f"{q.t_first.min()}-{q.t_last.max()}" if len(q) else "not matched"
        rows.append(dict(city=r.city, gateway=r.gw, nu_opt=r.nu_opt, nu_con=r.nu_con, probe=p,
                         anchor_asn=int(A.loc[p, "asn"]), anchor_ip=A.loc[p, "ip"],
                         facility_evidence=(f"hop1 {h1.loc[p, 'ip']} {h1.loc[p, 'netname']}" if p in h1.index else "none"),
                         ping_t_first=int(t0) if pd.notna(t0) else "", ping_t_last=int(t1) if pd.notna(t1) else "",
                         tau_ms=round(att[("2026-12-02", r.city, r.gw, p)][0], 1),
                         transit_countries=",".join(sorted(x)) or "direct",
                         exchanges=";".join(sorted(att[("2026-12-02", r.city, r.gw, p)][2])), exchange_ips=ips,
                         peeringdb_member=member, trace_time_window=tr))
CT = pd.DataFrame(rows)
CT["same_anchor_for_both"] = CT.groupby(["city", "gateway"]).probe.transform("nunique") == 1
CT["same_asn_for_both"] = CT.groupby(["city", "gateway"]).anchor_asn.transform("nunique") == 1
CT.to_csv(OUT / "case_table_2dec.csv", index=False)
assert CT.groupby(["city", "gateway"]).ngroups == 9

# ------------------------------------------------------------------ Dubai network cases (2 December)
AT = pd.read_csv(RES / "m4_asn_pair_thresholds.csv")
a = AT[(AT.day == "2026-12-02") & AT.gw.str.startswith("AE_Dubai") & AT.cc.isin(STUDY)]
rows = []
for c, g in a.groupby("city"):
    flag = g[g.gw == "AE_Dubai"]
    b = g.loc[g.L_nu1.idxmin()]
    f = float(flag.L_nu1.iloc[0]) if len(flag) else np.inf
    fe = int(flag.n_evidenced.iloc[0]) if len(flag) else 0
    rows.append(dict(city=c, as15412_ms=round(f, 1), as15412_evidenced=fe, best_network=b.network, best_ms=round(b.L_nu1, 1),
                     best_evidenced=int(b.n_evidenced), passes_200_as15412=f <= LAM, passes_200_any=b.L_nu1 <= LAM,
                     testable_original_rule=(b.L_nu1 <= LAM) and (g.n_evidenced.max() >= 2),
                     testable_within_budget_rule=bool(((g.L_nu1 <= LAM) & (g.n_evidenced >= 2)).any())))
DN = pd.DataFrame(rows); DN.to_csv(OUT / "dubai_network_cases.csv", index=False)
assert sorted(DN[DN.passes_200_any & ~DN.passes_200_as15412].city) == ["Chuka", "Johannesburg"]

# ------------------------------------------------------------------ reconciliations
GU = pd.read_csv(RH / "gateways_used.csv")
far = {"AE_Dubai_AS215024": "registered 7 km from the other Dubai anchors", "AE_Dubai_AS36236": "registered 91 km away"}
GU["in_table_gateways"] = ~GU.gw.isin(far)
GU["in_dubai_control_5"] = GU.gw.isin(["AE_Dubai", "AE_Dubai_AS15802", "AE_Dubai_AS3491", "AE_Dubai_AS42473", "AE_Dubai_AS57187"])
GU["in_asn_sensitivity_any_network"] = GU.gw.str.startswith("AE_Dubai")
GU["note"] = GU.gw.map(far).fillna("")
GU.to_csv(OUT / "reconcile_gateways.csv", index=False)
S = pd.read_csv(RH / "stability.csv")
nodes = sorted(pd.read_csv(RES / "latency_by_node_gateway.csv").city.unique())
grid = pd.MultiIndex.from_product([nodes, sorted(GU.gw)], names=["city", "gw"]).to_frame(index=False)
m = grid.merge(S, on=["city", "gw"], how="left", indicator=True)
m["status"] = np.where(m._merge == "both", "record", "no ping result on any repeat day")
m.drop(columns="_merge").to_csv(OUT / "reconcile_d2.csv", index=False)
print("D2 records", (m.status == "record").sum(), "of", len(m), "; empty cells by gateway:",
      m[m.status != "record"].gw.value_counts().to_dict())

# ------------------------------------------------------------------ capacity shares (unrounded)
MW = pd.read_csv(ROOT / "node_it_mw.csv").set_index("city").it_mw
P0 = PT[PT.day == "2026-12-02"].copy(); P0["mw"] = P0.city.map(MW).fillna(0.0)
tot = MW.sum()
rows = [dict(measure="pair-average, nu_opt", value=(P0.mw * (P0.in_budget & (P0.nu_opt >= 2))).sum() / (5 * tot)),
        dict(measure="pair-average, nu_con", value=(P0.mw * (P0.in_budget & (P0.nu_con >= 2))).sum() / (5 * tot)),
        dict(measure="any-gateway node share, nu_opt", value=MW[P0[P0.in_budget & (P0.nu_opt >= 2)].city.unique()].sum() / tot)]
for g in GW5:
    q = P0[(P0.gw == g) & P0.in_budget & (P0.nu_opt >= 2)]
    rows.append(dict(measure=f"buyer tied to {g}, nu_opt", value=MW[q.city.unique()].sum() / tot if len(q) else 0.0))
CS = pd.DataFrame(rows); CS["percent_1dp"] = (100 * CS.value).round(1); CS.to_csv(OUT / "capacity_shares.csv", index=False)
print(CS.to_string(index=False))

# ------------------------------------------------------------------ label sensitivity
res = []
for name, kw in [("as registered", {}), ("ambiguous dropped", {"drop": AMBIG}), ("ambiguous as shared", {"wildcard": AMBIG})]:
    a2, t2 = load_attachments(**kw)
    P2 = pair_table(a2, t2, nufun=nu_wild if "wildcard" in kw else nu)
    for d, g in P2.groupby("day"):
        ib = g[g.in_budget]
        res.append(dict(labels=name, day=d, opt_pass=int((ib.nu_opt >= 2).sum()), con_pass=int((ib.nu_con >= 2).sum()),
                        opt_pairs=";".join(f"{c}>{w}" for c, w in ib[ib.nu_opt >= 2][["city", "gw"]].values)))
LS = pd.DataFrame(res); LS.to_csv(OUT / "nu_sensitivity_labels.csv", index=False)
print(LS[["labels", "day", "opt_pass", "con_pass"]].to_string(index=False))
usage = EX.groupby("netname").agg(paths=("probe", lambda s: 0), ips=("ip", "nunique"))
print("exchange hop-rows by label (2 Dec):", EX.netname.value_counts().to_dict())

# ------------------------------------------------------------------ screen vs landing-distance rule
PL = pd.read_csv(RES / "physical_vs_logical.csv").set_index("city")
cities = sorted(set(PT.city))
truth = {}
for d in ["2026-12-10", "2026-12-13", "2026-12-16"]:
    g = PT[PT.day == d]
    for c in cities:
        q = g[g.city == c]
        two = bool((q.in_budget & (q.nu_opt >= 2)).any())
        unk = (not two) and bool((q.in_budget & (q.n_ev_inb < 2)).any())
        truth[(d, c)] = "pass" if two else ("unknown" if unk else "fail")
s2 = PT[PT.day == "2026-12-02"]
screen = {c: bool((s2[s2.city == c].in_budget & (s2[s2.city == c].nu_opt >= 2)).any()) for c in cities}
rows = []
for rule, pred in [("screen (2 Dec, nu_opt>=2 at 200 ms)", screen)] + [
        (f"landing within {k} km", {c: PL.loc[c, "km_nearest_landing"] <= k for c in cities}) for k in (25, 50, 100)]:
    fi = fe = un = tp = tn = 0
    for (d, c), t in truth.items():
        if t == "unknown":
            un += 1
        elif pred[c] and t == "fail":
            fi += 1
        elif (not pred[c]) and t == "pass":
            fe += 1
        elif pred[c]:
            tp += 1
        else:
            tn += 1
    rows.append(dict(rule=rule, city_days=len(truth), correct_include=tp, correct_exclude=tn, false_inclusion=fi,
                     false_exclusion=fe, unknown=un))
SV = pd.DataFrame(rows); SV.to_csv(OUT / "screen_vs_landing_rule.csv", index=False)
print(SV.to_string(index=False))
print("ALL r1 CHECKS PASSED")


# ------------------------------------------------------------------ label validation (PeeringDB membership)
PDBF = pd.read_csv(OUT / "ext_peeringdb_netixlan.csv")
T2 = pd.read_csv(ROOT / "trace_hops_full_annotated.csv")
TL = pd.read_csv(RH / "trace_hops.csv")
Kn = pd.concat([pd.read_csv(RH / "hop_names.csv"), T2[["ip", "netname", "descr"]]]).drop_duplicates("ip")
allx = pd.concat([T2[["ip"]], TL[["ip"]]]).drop_duplicates().merge(Kn, on="ip", how="left")
allx = allx[allx.netname.isin(REG) | allx.ip.isin(PDBF.ip)]
LV = allx.merge(PDBF, on="ip", how="left")
LV["registry_country"] = LV.netname.map(REG)
LV["peeringdb_confirms_exchange"] = LV.ix_name.notna()
LV["country_agrees"] = LV.registry_country == LV.ix_country
LV["ambiguous"] = LV.netname.isin(AMBIG) | (LV.ix_cities.fillna(1) > 1)
LV["note"] = np.select([LV.netname == "NL-OPEN-PEERING", LV.netname == "NL-ix", LV.netname.isna() & LV.ix_name.notna()],
                       ["prefix not in PeeringDB; country from RIPE registration only",
                        "PeeringDB lists NL-ix in 12 cities in several countries; country uncertain",
                        "unnamed in RIPEstat; PeeringDB member port"], "")
LV.to_csv(OUT / "label_validation.csv", index=False)
print("label validation:", len(LV), "addresses;", int(LV.peeringdb_confirms_exchange.sum()), "confirmed as member ports;",
      int(LV.ambiguous.sum()), "ambiguous;", "disagreements:", int((LV.peeringdb_confirms_exchange & ~LV.country_agrees & LV.netname.isin(REG)).sum()))

# ------------------------------------------------------------------ matched windows (repeat days): both attachments in the same window
G = pd.read_csv(RH / "ping_raw.csv"); G["city"] = G.city.replace(FIX)
tauw = G.groupby(["day", "window", "city", "gw", "probe"]).rtt.min()
TW = TL.merge(Kn, on="ip", how="left"); TW["city"] = TW.city.replace(FIX); TW = TW[TW.cc.isin(STUDY)]
TW = TW[TW.netname.isin(REG) & ((TW.rtt < 1000) | TW.rtt.isna())]
attw = {k: frozenset(s.netname.map(REG)) - {k[3].split("_")[0]} for k, s in TW.groupby(["day", "window", "city", "gw", "probe"])}
rows = []
P = PT[PT.day != "2026-12-02"]
for _, r in P[P.in_budget & (P.nu_opt >= 2)].iterrows():
    wins = sorted({k[1] for k in tauw.index if k[0] == r.day} & {k[1] for k in attw if k[0] == r.day})
    ok_o = ok_c = 0
    for w in wins:
        I = [x for (d, ww, c, g, p), x in attw.items() if (d, ww, c, g) == (r.day, w, r.city, r.gw)
             and tauw.get((d, ww, c, g, p), np.inf) <= LAM]
        ok_o += nu(I, "opt") >= 2; ok_c += nu(I, "con") >= 2
    rows.append(dict(day=r.day, city=r.city, gw=r.gw, pooled_nu_opt=r.nu_opt, pooled_nu_con=r.nu_con,
                     matched_windows=len(wins), windows_both_qualify_opt=ok_o, windows_both_qualify_con=ok_c))
MWD = pd.DataFrame(rows); MWD.to_csv(OUT / "matched_windows_repeat_days.csv", index=False)
print("matched windows (repeat days, pooled optimistic passes):", len(MWD), "pair-days;",
      int(MWD.matched_windows.sum()), "pair-windows; both qualify in the same window (opt):",
      int(MWD.windows_both_qualify_opt.sum()), "; pair-days with >=1 simultaneous window:", int((MWD.windows_both_qualify_opt > 0).sum()))
print(MWD.to_string(index=False))

# ------------------------------------------------------------------ frontier under both testability rules, 2 December
P0 = pd.read_csv(RES / "m4_pair_thresholds.csv"); ccm = P0.drop_duplicates("city").set_index("city").cc.to_dict()
rows = []
for lam in [50, 100, 150, 200, 250, 400, 800]:
    q = pair_table(att, tau, lam=lam)
    q = q[q.day == "2026-12-02"]; q["cc"] = q.city.map(ccm)
    for cc, g in q.groupby("cc"):
        ib = g[g.in_budget]
        rows.append(dict(cc=cc, lambda_ms=lam, pairs=len(g), latency=len(ib), nu2_opt=int((ib.nu_opt >= 2).sum()),
                         nu2_con=int((ib.nu_con >= 2).sum()), untested_within_budget=int((ib.n_ev_inb < 2).sum()),
                         untested_original=int((ib.n_ev < 2).sum())))
FR = pd.DataFrame(rows); FR.to_csv(OUT / "frontier_both_rules.csv", index=False)
chk = FR[FR.lambda_ms == 200].sum(numeric_only=True)
assert (chk.latency, chk.nu2_opt, chk.nu2_con, chk.untested_original, chk.untested_within_budget) == (39, 9, 5, 24, 25), chk
print(FR.pivot_table(index="lambda_ms", values=["latency", "nu2_opt", "nu2_con", "untested_original", "untested_within_budget"], aggfunc="sum"))

# second-lowest evidenced-attachment tau per pair (2 Dec): the budget at which a pair becomes testable (within-budget rule)
rows = []
for (d, c, g), b in tau.groupby(level=[0, 1, 2]).min().items():
    if d != "2026-12-02" or g not in GW5 or ccm.get(c) not in STUDY:
        continue
    ts = sorted(t for (d2, c2, g2, p), (t, x, n) in att.items() if (d2, c2, g2) == (d, c, g))
    rows.append(dict(cc=ccm[c], city=c, gw=g, L_ev2=ts[1] if len(ts) >= 2 else np.inf))
TE = pd.DataFrame(rows).merge(P0[["city", "gw", "L_nu1", "L_nu2_opt", "L_nu2_con"]], on=["city", "gw"])
TE.to_csv(OUT / "pair_testability_2dec.csv", index=False)
assert int(((TE.L_nu1 <= 200) & (TE.L_ev2 > 200)).sum()) == 25

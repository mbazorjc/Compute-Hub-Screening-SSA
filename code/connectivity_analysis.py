"""connectivity_analysis.py -- steps 1 and 3 of the continuation plan, plus an audit.

Offline. Reads only the harvested CSVs beside this script (or in the folder
given as the first argument) and writes tables to results/.

    python3 connectivity_analysis.py [data_folder] [output_folder]

  results/audit_manuscript_numbers.csv   every quoted number, recomputed
  results/latency_by_node_gateway.csv    17 normalised nodes x 5 gateways
  results/dubai_by_destination_asn.csv   destination-network control, normalised
  results/distance_models.csv            R2 with and without gateway / Dubai
  results/nu_conventions.csv             nu_opt and nu_con per node x gateway
  results/nu_rarefaction.csv             nu expected with k vantages per node
  results/m4_frontier.csv                qualified node-gateway pairs vs latency budget
  results/landing_clusters.csv           landings grouped within 25 km, cables counted
  results/physical_vs_logical.csv        reachable landing clusters vs nu
  results/closure_landing.csv            pairs stranded by closing one landing cluster
  results/closure_pivot.csv              pairs cut by closing one exchange country

No cost, demand or capacity value enters here. The unit throughout is the
qualified node-gateway pair. To weight pairs by IT load, put a file
node_it_mw.csv (columns city, it_mw, source) beside the data: m4_frontier.csv
then gains an it_mw column. The script never invents those weights.
"""
import itertools, json, sys
from pathlib import Path
import numpy as np, pandas as pd

HERE = Path(__file__).resolve().parent if "__file__" in globals() else Path(".")
DATA = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE
OUT = (Path(sys.argv[2]) if len(sys.argv) > 2 else HERE) / "results"
OUT.mkdir(parents=True, exist_ok=True)

FIX = {"Abuja, Nigeria": "Abuja", "Kano, Nigeria": "Kano",
       "Johannesburg, South Africa": "Johannesburg", "Ebene, Mauritius": "Ebene"}
SWEEP = [50, 100, 150, 200, 250, 400, 800]          # ms RTT, from the project conventions
D_MAX = [25, 50, 100, 250, 500, 750, 1000]          # km, terrestrial reach to a landing
STUDY = {"NG": "Nigeria", "KE": "Kenya", "ZA": "South Africa"}
DEST = {"AE_Dubai": "AE", "GB_Slough": "GB", "NL_Amsterdam": "NL",
        "PT_Lisbon": "PT", "PT_Sines": "PT"}


def hav(lo1, la1, lo2, la2):
    p1, p2 = np.radians(la1), np.radians(la2)
    a = np.sin((p2 - p1) / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(np.radians(np.asarray(lo2) - lo1) / 2) ** 2
    return 2 * 6371.0 * np.arcsin(np.sqrt(np.minimum(1, a)))


def packing(sets):
    """Largest number of pairwise-disjoint sets (exhaustive; at most a handful of variants)."""
    V = sorted(set(sets), key=sorted)
    for k in range(len(V), 0, -1):
        if any(all(not (a & b) for a, b in itertools.combinations(c, 2))
               for c in itertools.combinations(V, k)):
            return k
    return 0


def nu_opt(sets):
    """Direct arrival at the destination's own exchange counts as one more alternative."""
    return packing(sets)


def nu_con(sets):
    """Direct arrival earns no extra credit: only paths with a named third-country pivot are packed.
    A node-gateway pair with any evidenced path still has at least one path."""
    return max(packing([s for s in sets if s]), 1) if len(sets) else 0


# ------------------------------------------------------------------ load
O = pd.read_csv(DATA / "latency_obs_free.csv"); O["city"] = O.city.replace(FIX)
AP = pd.read_csv(DATA / "attachment_paths.csv", keep_default_na=False)
AP["I"] = AP.intermediates.map(lambda s: frozenset(x for x in str(s).split(";") if x))
C = pd.read_csv(DATA / "dubai_asn_control.csv"); C["city"] = C.city.replace(FIX)
A = pd.read_csv(DATA / "anchors_all.csv"); A = A[A.live.astype(str).str.lower() == "true"].copy()
A["city"] = A.city.replace(FIX)
P = pd.read_csv(DATA / "probes_focus.csv")
LAN = pd.read_csv(DATA / "landings.csv")
JOIN = pd.read_csv(DATA / "anchor_landing_join.csv")
TH = pd.read_csv(DATA / "trace_hops_full_annotated.csv"); TH["city"] = TH.city.replace(FIX)
PS = pd.read_csv(DATA / "path_summary.csv")

# ------------------------------------------------------------------ latency tensor, 17 nodes
tau = O.groupby(["cc", "city", "gw"]).agg(
    tau_best=("rtt_min", "min"), tau_worst=("rtt_min", "max"),
    n_vantage=("probe", "nunique"), km=("km", "first")).reset_index()
tau["rho"] = tau.tau_best / (tau.km / 100)           # 2d / (2e5 km/s) = d/100 ms
tau["hairpin_ms"] = tau.tau_best - tau.km / 100
tau["spread_ms"] = tau.tau_worst - tau.tau_best
tau.to_csv(OUT / "latency_by_node_gateway.csv", index=False)
wide = tau.pivot(index="city", columns="gw", values="tau_best")
Pi = wide.max(axis=1) - wide.min(axis=1)

asn = C.groupby(["city", "dst_asn"]).rtt_min.min().unstack()
asn["n_asn"] = asn.notna().sum(axis=1)
cols = [c for c in asn if c.startswith("AS")]
asn["best_ms"] = asn[cols].min(axis=1); asn["worst_ms"] = asn[cols].max(axis=1)
asn["spread_ms"] = asn.worst_ms - asn.best_ms
dubai = (55.1868599, 25.0264601)
ctr = A.groupby("city")[["lon", "lat"]].mean()
asn["km"] = [hav(ctr.lon[c], ctr.lat[c], *dubai) for c in asn.index]
asn["rho_best"] = asn.best_ms / (asn.km / 100); asn["rho_worst"] = asn.worst_ms / (asn.km / 100)
asn.round(3).to_csv(OUT / "dubai_by_destination_asn.csv")
per_probe = C.pivot_table(index="probe", columns="dst_asn", values="rtt_min")
per_probe = per_probe[per_probe.notna().sum(axis=1) >= 2]
probe_spread = per_probe.max(axis=1) - per_probe.min(axis=1)

# ------------------------------------------------------------------ distance models
dm = lambda s: pd.get_dummies(s.astype(str), drop_first=True).values.astype(float)


def ols(df, *X):
    y = df.rtt_min.values.astype(float); M = np.column_stack([np.ones(len(y)), *X]) if X else np.ones((len(y), 1))
    b, *_ = np.linalg.lstsq(M, y, rcond=None); e = y - M @ b; k = np.linalg.matrix_rank(M)
    r2 = 1 - e @ e / ((y - y.mean()) @ (y - y.mean()))
    return r2, 1 - (1 - r2) * (len(y) - 1) / (len(y) - k), k


km = O.km.values.astype(float); cell = O.gw + "|" + O.city
nd = O[O.gw != "AE_Dubai"]
rows = [("gateway", O, [dm(O.gw)]), ("node", O, [dm(O.city)]), ("gateway + node", O, [dm(O.gw), dm(O.city)]),
        ("gateway x node", O, [dm(cell)]), ("gateway x node + distance", O, [dm(cell), km]),
        ("distance", O, [km]), ("gateway + distance", O, [dm(O.gw), km]),
        ("distance, Dubai excluded", nd, [nd.km.values]),
        ("gateway, Dubai excluded", nd, [dm(nd.gw)]),
        ("gateway + distance, Dubai excluded", nd, [dm(nd.gw), nd.km.values])]
DM = pd.DataFrame([(n, len(d), *ols(d, *X)) for n, d, X in rows], columns=["model", "n", "r2", "r2_adj", "k"])
# node-clustered bootstrap: vantages in one city are not independent
rng = np.random.default_rng(20261216); cities = O.city.unique(); B = {m: [] for m in ("all", "nd", "partial")}
byc = {c: g for c, g in O.groupby("city")}
for _ in range(4000):
    s = pd.concat([byc[c] for c in rng.choice(cities, len(cities))]); n2 = s[s.gw != "AE_Dubai"]
    B["all"].append(np.corrcoef(s.km, s.rtt_min)[0, 1] ** 2)
    B["nd"].append(np.corrcoef(n2.km, n2.rtt_min)[0, 1] ** 2)
    g = s.gw; rk = s.km - s.km.groupby(g).transform("mean"); rt = s.rtt_min - s.rtt_min.groupby(g).transform("mean")
    B["partial"].append(np.corrcoef(rk, rt)[0, 1] ** 2)
ci = {k: np.percentile(v, [2.5, 97.5]) for k, v in B.items()}
rk = O.km - O.km.groupby(O.gw).transform("mean"); rt = O.rtt_min - O.rtt_min.groupby(O.gw).transform("mean")
partial = np.corrcoef(rk, rt)[0, 1] ** 2
DM.loc[len(DM)] = ["distance, share of within-gateway variance", len(O), partial, np.nan, np.nan]
DM["ci95_lo"] = np.nan; DM["ci95_hi"] = np.nan
for name, key in (("distance", "all"), ("distance, Dubai excluded", "nd"), ("distance, share of within-gateway variance", "partial")):
    DM.loc[DM.model == name, ["ci95_lo", "ci95_hi"]] = ci[key]
DM.round(4).to_csv(OUT / "distance_models.csv", index=False)
sp = []
for gw, g in O.groupby("gw"):
    sp.append((gw, len(g), g.km.rank().corr(g.rtt_min.rank()), np.polyfit(g.km, g.rtt_min, 1)[0]))
SP = pd.DataFrame(sp, columns=["gw", "n", "spearman", "ols_slope_ms_per_km"])

# ------------------------------------------------------------------ nu conventions and what limits them
nv = O.groupby("city").probe.nunique()
ccof = O.groupby("city").cc.first()
rows = []
for (c, g), s in AP.groupby(["city", "gw"]):
    rows.append(dict(city=c, gw=g, n_evidenced=s.probe.nunique(), variants=" | ".join(sorted({",".join(sorted(i)) or "direct" for i in s.I})),
                     nu_opt=nu_opt(list(s.I)), nu_con=nu_con(list(s.I))))
NU = pd.DataFrame(rows); NU.insert(0, "cc", NU.city.map(ccof)); NU["n_vantage"] = NU.city.map(nv)
NU.to_csv(OUT / "nu_conventions.csv", index=False)
node = pd.DataFrame({"cc": ccof, "n_vantage": nv})
H = pd.read_csv(DATA / "hub_sets_verified.csv").set_index("city"); node["union"] = H.n_countries
node["nu_opt"] = NU.groupby("city").nu_opt.max(); node["nu_con"] = NU.groupby("city").nu_con.max()
node["n_evidenced_max"] = NU.groupby("city").n_evidenced.max()
node = node.fillna(0).astype({k: int for k in ("union", "nu_opt", "nu_con", "n_evidenced_max")})

rows = []
for c in node.index[node.n_vantage >= 2]:
    pr = sorted(O[O.city == c].probe.unique()); a = AP[AP.city == c]
    for k in range(1, len(pr) + 1):
        vals = {"opt": [], "con": []}
        for sub in itertools.combinations(pr, k):
            s = a[a.probe.isin(sub)]
            vals["opt"].append(max([nu_opt(list(x.I)) for _, x in s.groupby("gw")], default=0))
            vals["con"].append(max([nu_con(list(x.I)) for _, x in s.groupby("gw")], default=0))
        rows.append(dict(city=c, k=k, n_subsets=len(vals["opt"]),
                         nu_opt_mean=np.mean(vals["opt"]), share_nu_opt_ge2=np.mean(np.array(vals["opt"]) >= 2),
                         nu_con_mean=np.mean(vals["con"]), share_nu_con_ge2=np.mean(np.array(vals["con"]) >= 2)))
RF = pd.DataFrame(rows); RF.round(4).to_csv(OUT / "nu_rarefaction.csv", index=False)

# ------------------------------------------------------------------ M4 frontier
M = O.merge(AP[["city", "probe", "gw", "I"]], on=["city", "probe", "gw"], how="left")
M["evid"] = M.I.map(lambda v: isinstance(v, frozenset))
pairs = []
for (cc, c, g), s in M[M.cc.isin(STUDY)].groupby(["cc", "city", "gw"]):
    ev = s[s.evid].sort_values("rtt_min"); rec = dict(cc=cc, city=c, gw=g, n_vantage=len(s), n_evidenced=len(ev),
                                                      L_nu1=s.rtt_min.min())
    for name, f in (("opt", nu_opt), ("con", nu_con)):
        for v in (2, 3):
            rec[f"L_nu{v}_{name}"] = next((ev.rtt_min.iloc[i] for i in range(len(ev)) if f(list(ev.I.iloc[:i + 1])) >= v), np.inf)
    pairs.append(rec)
PR = pd.DataFrame(pairs); PR.to_csv(OUT / "m4_pair_thresholds.csv", index=False)
mwf = DATA / "node_it_mw.csv"; mw = pd.read_csv(mwf).set_index("city").it_mw if mwf.exists() else None
rows = []
for cc, s in PR.groupby("cc"):
    for L in SWEEP:
        for col, lab in (("L_nu1", "nu>=1"), ("L_nu2_opt", "nu>=2 opt"), ("L_nu2_con", "nu>=2 con"), ("L_nu3_opt", "nu>=3 opt"), ("L_nu3_con", "nu>=3 con")):
            ok = s[s[col] <= L]
            r = dict(cc=cc, lambda_ms=L, requirement=lab, qualified=len(ok), pairs=len(s), share=len(ok) / len(s),
                     testable=int((s.n_evidenced >= (2 if "2" in lab else 3 if "3" in lab else 0)).sum()),
                     nodes=ok.city.nunique(), which="; ".join(f"{a}>{b}" for a, b in zip(ok.city, ok.gw)) if "nu>=1" not in lab else "")
            if mw is not None: r["it_mw"] = ok.drop_duplicates("city").city.map(mw).sum()
            rows.append(r)
M4 = pd.DataFrame(rows); M4.to_csv(OUT / "m4_frontier.csv", index=False)
# Dubai sensitivity: best destination network instead of the single mesh anchor (AS15412)
PRb = PR.copy(); ix = PRb.gw == "AE_Dubai"
PRb.loc[ix, "L_nu1"] = [min(v, asn.best_ms.get(c, np.inf)) for v, c in zip(PRb.L_nu1[ix], PRb.city[ix])]

# ------------------------------------------------------------------ landings: clusters and cables
S = LAN[LAN.landing.str.contains("Nigeria|Kenya|South Africa")].rename(columns={"longitude": "lon", "latitude": "lat"}).reset_index(drop=True)
par = list(range(len(S)))
def root(i):
    while par[i] != i: i = par[i]
    return i
for i, j in itertools.combinations(range(len(S)), 2):
    if hav(S.lon[i], S.lat[i], S.lon[j], S.lat[j]) <= 25: par[root(j)] = root(i)
S["cl"] = [root(i) for i in range(len(S))]
S["cluster"] = S.cl.map(S.groupby("cl").landing.agg(lambda s: " / ".join(x.split(",")[0] for x in s)))
S["cc"] = S.landing.map(lambda x: {"Nigeria": "NG", "Kenya": "KE", "South Africa": "ZA"}[x.split(", ")[-1]])
proj = json.load(open(DATA / "submarine-internet-cables.geolibre.json", encoding="utf-8"))
cab = [(f["properties"]["cable"], np.array([p for part in f["geometry"]["coordinates"] for p in (part[0], part[-1])]),
        np.array([p for part in f["geometry"]["coordinates"] for p in part]))
       for L in proj["layers"] for f in L.get("geojson", {}).get("features", []) if f["geometry"]["type"] == "MultiLineString"]
# topology only: a cable is attached to a landing point when one of its drawn vertices coincides with it.
# 5 km absorbs rounding in the stylised map (SEACOM is drawn 3.4 km from Mtunzini), so counts are read per
# 25 km cluster, never per landing; no cable length is ever computed. The layer mixes in-service and planned systems.
S["cables"] = [sorted({n for n, _, v in cab if hav(lo, la, v[:, 0], v[:, 1]).min() <= 5.0}) for lo, la in zip(S.lon, S.lat)]
anchors_near = []
for lo, la, cc in zip(S.lon, S.lat, S.cc):
    d = hav(lo, la, A.lon.values, A.lat.values); i = d.argmin(); dom = np.where(A.cc.values == cc, d, np.inf); j = dom.argmin()
    pd_ = hav(lo, la, P.lon.values, P.lat.values)
    anchors_near.append((A.city.iloc[i], A.cc.iloc[i], d[i], A.city.iloc[j], dom[j], int((d <= 25).sum()), int(np.nansum(pd_ <= 25)), np.nanmin(pd_)))
S[["nearest_anchor", "nearest_anchor_cc", "nearest_anchor_km", "nearest_domestic_anchor", "nearest_domestic_km", "anchors_25km", "probes_25km", "nearest_probe_km"]] = anchors_near
LC = S.groupby(["cc", "cluster"]).agg(
    n_landings=("landing", "size"), cables=("cables", lambda s: sorted(set().union(*s))),
    nearest_anchor_km=("nearest_anchor_km", "min"), anchors_25km=("anchors_25km", "max"), probes_25km=("probes_25km", "max")).reset_index()
LC["n_cables"] = LC.cables.map(len); LC["cables"] = LC.cables.map("; ".join)
LC.round(1).to_csv(OUT / "landing_clusters.csv", index=False)
S.drop(columns=["cl", "cables"]).round(2).to_csv(OUT / "landings_study.csv", index=False)

# ------------------------------------------------------------------ reach: node -> landing cluster
AL = LAN.rename(columns={"longitude": "lon", "latitude": "lat"})
D = {}
for c in node.index:
    for cl, s in S.groupby("cluster"):
        D[c, cl] = (hav(ctr.lon[c], ctr.lat[c], s.lon.values, s.lat.values).min(), s.cc.iloc[0])
def reach(c, d, domestic=True):
    return [cl for (n, cl), (k, cc) in D.items() if n == c and k <= d and (cc == ccof[c] or not domestic)]
study_nodes = [c for c in node.index if ccof[c] in STUDY]
PL = node.loc[study_nodes].copy()
PL["km_to_landing"] = [min(v for (n, _), (v, cc) in D.items() if n == c and cc == ccof[c]) for c in study_nodes]
for d in D_MAX: PL[f"clusters_{d}km"] = [len(reach(c, d)) for c in study_nodes]
allpt = node.copy()                                    # all 17 nodes against all 1,925 landings
allpt["landings_50km"] = [int((hav(ctr.lon[c], ctr.lat[c], AL.lon.values, AL.lat.values) <= 50).sum()) for c in node.index]
allpt["km_nearest_landing"] = [hav(ctr.lon[c], ctr.lat[c], AL.lon.values, AL.lat.values).min() for c in node.index]
allpt.join(PL[[f"clusters_{d}km" for d in D_MAX]]).round(1).to_csv(OUT / "physical_vs_logical.csv")

# ------------------------------------------------------------------ closures, in qualified pairs
rows = []
for d in D_MAX:
    R_ = {c: reach(c, d) for c in study_nodes}
    for cl, cc in S.drop_duplicates("cluster")[["cluster", "cc"]].values:
        only = [c for c in study_nodes if R_[c] == [cl]]
        for L in SWEEP:
            q = PR[(PR.L_nu1 <= L)]; served = q[q.city.map(lambda c: len(R_[c]) > 0)]
            rows.append(dict(d_max_km=d, cluster=cl, cc=cc, lambda_ms=L, stranded_nodes="; ".join(only),
                             pairs_stranded=int(q.city.isin(only).sum()), pairs_served_before=len(served)))
CL = pd.DataFrame(rows); CL.to_csv(OUT / "closure_landing.csv", index=False)
rows = []
for x in sorted(set().union(*AP.I)):
    for scope, sub in (("17 nodes", AP), ("study countries", AP[AP.city.map(ccof).isin(STUDY)])):
        cut = deg = tot = 0; names = []
        for (c, g), s in sub.groupby(["city", "gw"]):
            if DEST[g] == x: continue
            tot += 1; hit = s.I.map(lambda i: x in i)
            if hit.all(): cut += 1; names.append(f"{c}>{g}")
            elif hit.any(): deg += 1
        rows.append(dict(pivot=x, scope=scope, pairs_not_destined_there=tot, pairs_cut=cut, pairs_degraded=deg, cut="; ".join(names)))
PV = pd.DataFrame(rows); PV.to_csv(OUT / "closure_pivot.csv", index=False)

# ------------------------------------------------------------------ audit of quoted numbers
pr_ = TH.groupby(["city", "probe", "gw"]).private.mean()
kw = S[S.landing.str.startswith("Kwa Ibo")].iloc[0]; mt = S[S.landing.str.startswith("Mtwapa")].iloc[0]
via = AP[AP.I.map(len) > 0]
aud = [
 ("Live African anchors", "40", f"{int(A.cc.isin('DZ AO BJ BW BF BI CM CV CF TD KM CG CD CI DJ EG GQ ER SZ ET GA GM GH GN GW KE LS LR LY MG MW ML MR MU YT MA MZ NA NE NG RE RW ST SN SC SL SO ZA SS SD TZ TG TN UG ZM ZW'.split()).sum())} in all Africa; {int(A.cc.isin(['NG','KE','ZA','GH','TZ','MU','MZ','UG']).sum())} in the eight sampled countries", "reword"),
 ("Connected probes NG / KE / ZA", "17 / 17 / 147 (=181, text says 184)", " / ".join(str((P.cc == c).sum()) for c in STUDY) + f" = {len(P)}", "correct"),
 ("Traceroute hop-rows behind the 585 addresses", "1,828", f"{len(TH):,} (five gateways, {TH.groupby(['probe','gw']).ngroups} paths, {TH.ip.nunique()} addresses); 1,828 is the earlier four-gateway harvest ({len(PS)} paths)", "correct"),
 ("Private hop share", "3.4%", f"{100*TH.private.mean():.1f}% in the five-gateway harvest", "correct"),
 ("Opaque paths (>50% private)", "1 of 156", f"{int((pr_>.5).sum())} of {len(pr_)}", "correct"),
 ("Private hops, Kano / Quatre Bornes", "47.8% / 17.1%", " / ".join(f"{100*pr_[c].mean():.1f}%" for c in ("Kano", "Quatre Bornes")), "correct"),
 ("Node count for rho, H, Pi", "19", str(O.city.nunique()) + " after label normalisation", "correct"),
 ("Range of rho", "1.31-11.46", f"{tau.rho.min():.2f}-{tau.rho.max():.2f}", "ok"),
 ("Range of H (ms)", "26.8-411.7", f"{tau.hairpin_ms.min():.1f}-{tau.hairpin_ms.max():.1f}", "ok"),
 ("Range of Pi (ms)", "98.8-276.3", f"{Pi.min():.1f}-{Pi.max():.1f}", "ok"),
 ("Variance table, six R2 values", "0.6210 0.1900 0.8139 0.8844 0.8908 0.0070", " ".join(f"{v:.4f}" for v in DM.r2[:6]), "ok"),
 ("Distance-only R2 without Dubai", "not reported", f"{DM.r2[7]:.4f} [{ci['nd'][0]:.2f}, {ci['nd'][1]:.2f}]", "add"),
 ("Distance, share of within-gateway variance", "not reported", f"{partial:.4f} [{ci['partial'][0]:.2f}, {ci['partial'][1]:.2f}]", "add"),
 ("Spearman Dubai / Slough / Lisbon / Sines", "+0.011 / +0.447 / +0.375 / +0.297", " / ".join(f"{SP.set_index('gw').spearman[g]:+.3f}" for g in ("AE_Dubai", "GB_Slough", "PT_Lisbon", "PT_Sines")) + f"; Amsterdam {SP.set_index('gw').spearman['NL_Amsterdam']:+.3f}", "correct"),
 ("Dubai OLS slope (ms/km)", "-0.0058", f"{SP.set_index('gw').ols_slope_ms_per_km['AE_Dubai']:.4f}", "correct"),
 ("Largest spread across Dubai destination networks", "208.2 ms (Accra)", f"{asn.spread_ms.max():.1f} ms ({asn.spread_ms.idxmax()}); range {asn.spread_ms.min():.1f}-{asn.spread_ms.max():.1f}", "correct"),
 ("Dar es Salaam to Dubai", "451.0 ms, rho 11.46", f"{asn.worst_ms['Dar es Salaam']:.1f} ms via AS15412 but {asn.best_ms['Dar es Salaam']:.1f} ms via AS42473 (rho {asn.rho_best['Dar es Salaam']:.2f})", "correct"),
 ("Anchors within 5 km of a landing", "133 of 1,117", f"{int((JOIN.dist_km<=5).sum())} of {len(JOIN)}", "ok"),
 ("Figure caption: co-located under 20 km", "133", f"{int((JOIN.dist_km<20).sum())} under 20 km; 133 is the 5 km count", "correct"),
 ("Nearest anchor to Kwa Ibo", "Abuja, 507.1 km", f"{kw.nearest_anchor} ({kw.nearest_anchor_cc}), {kw.nearest_anchor_km:.1f} km; Abuja is the nearest domestic anchor", "correct"),
 ("Nearest anchor to Mtwapa", "Nairobi, 432.3 km", f"{mt.nearest_anchor} ({mt.nearest_anchor_cc}), {mt.nearest_anchor_km:.1f} km; Nairobi is the nearest domestic anchor", "correct"),
 ("KwaZulu-Natal landings", "not matched", f"matched: Umbogintwini, Durban anchor at {JOIN[JOIN.anchor_city=='Durban'].dist_km.min():.1f} km", "correct"),
 ("London as pivot", "every node and every market", f"{int(via.I.map(lambda i: 'GB' in i).sum())} of {len(via)} third-country attachments; NL {int(via.I.map(lambda i: 'NL' in i).sum())}, DE {int(via.I.map(lambda i: 'DE' in i).sum())}, ES {int(via.I.map(lambda i: 'ES' in i).sum())}", "correct"),
 ("Nodes with nu>=2", "5 of 17", f"{int((node.nu_opt>=2).sum())} of the {int((node.n_vantage>=2).sum())} nodes with two or more vantages (nu_con: {int((node.nu_con>=2).sum())}); the other {int((node.n_vantage<2).sum())} have one vantage and cannot exceed 1", "correct"),
 ("Attachment paths with exchange evidence", "101", f"{len(AP)} of {TH.groupby(['probe','gw']).ngroups} traced", "reword"),
]
AUD = pd.DataFrame(aud, columns=["quantity", "manuscript_or_notes", "recomputed", "action"])
AUD.to_csv(OUT / "audit_manuscript_numbers.csv", index=False)

if __name__ == "__main__":
    pd.set_option("display.width", 230, "display.max_colwidth", 130, "display.max_columns", 40, "display.max_rows", 200)
    print(AUD.to_string(), "\n"); print(DM.round(4).to_string(), "\n"); print(SP.round(4).to_string(), "\n")
    print(asn.round(1).to_string()); print("per-probe spread over >=2 networks: n=%d median %.1f max %.1f\n" % (len(probe_spread), probe_spread.median(), probe_spread.max()))
    print(node.to_string(), "\n"); print(NU.to_string(), "\n"); print(RF[RF.k <= 3].round(2).to_string(), "\n")
    print(M4[M4.requirement != "x"].pivot_table(index=["cc", "requirement"], columns="lambda_ms", values="qualified").to_string())
    print(M4.groupby(["cc", "requirement"])[["pairs", "testable"]].first().to_string())
    for L in SWEEP: print("Dubai best-network sensitivity", L, {c: (int((PR[PR.cc == c].L_nu1 <= L).sum()), int((PRb[PRb.cc == c].L_nu1 <= L).sum())) for c in STUDY})
    print(LC.to_string(), "\n"); print(S[["landing", "cluster", "nearest_anchor", "nearest_anchor_km", "anchors_25km", "probes_25km"]].round(1).to_string(), "\n")
    print(PL.round(1).to_string(), "\n"); print(allpt.round(1).to_string());
    print("Spearman nu_opt~landings50 (17):", round(allpt.landings_50km.rank().corr(allpt.nu_opt.rank()), 3), " nu_opt~n_vantage:", round(allpt.n_vantage.rank().corr(allpt.nu_opt.rank()), 3))
    print(CL[(CL.lambda_ms == 200) & (CL.pairs_stranded > 0)].to_string(), "\n"); print(PV.to_string())

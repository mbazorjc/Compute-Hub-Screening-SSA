"""check_paper_numbers.py -- the main numbers quoted in the paper, each recomputed from the rebuilt tables or raw data.
Run by run_all.py. Prints one line per number; exit status 1 if any differs."""
import sys
from pathlib import Path
import numpy as np, pandas as pd

H = Path(__file__).resolve().parent; R = H / "results"; V = R / "rev1"; E = V / "ext28"; bad = 0; n = 0


def chk(what, paper, got, tol=0.0):
    global bad, n
    n += 1; ok = (abs(float(got) - float(paper)) <= tol + 1e-9) if isinstance(paper, (int, float)) else str(got) == str(paper)
    bad += not ok; print(f"  {'ok ' if ok else 'BAD'} {what}: paper {paper}, rebuilt {round(float(got), 4) if isinstance(paper, (int, float)) else got}")


print("Lead result: destination network (28 days)")
P = pd.read_csv(H / "data/raw/atlas_28d_ping.csv"); T = pd.read_csv(H / "data/raw/atlas_28d_trace_ixhits.csv")
chk("ping results", 59980, len(P)); chk("traceroutes", 27166, T.drop_duplicates(["gateway", "probe", "timestamp"]).shape[0])
F = pd.read_csv(E / "frontier_per_window.csv"); chk("windows", 112, len(F))
chk("study cities within 200 ms via AS15412, any window", 0, F.n_study_cities_AS15412_le200.max())
chk("European gateway, cities per window, min", 9, F.n_any_european_gateway_le200.min()); chk("same, max", 10, F.n_any_european_gateway_le200.max())
C = pd.read_csv(E / "temporal_city_gateway.csv").set_index(["city", "gw"])
for city, g, med, p95, share in (("Johannesburg", "AE_Dubai_AS57187", 107.0, 107.8, 1.0), ("Chuka", "AE_Dubai_AS15802", 162.5, 210.8, .705),
                                 ("Lagos", "AE_Dubai_AS42473", 214.0, 222.1, .134), ("Dar es Salaam", "AE_Dubai_AS57187", 59.9, 60.0, 1.0),
                                 ("Johannesburg", "AE_Dubai", 260.6, 266.5, 0.0), ("Dar es Salaam", "AE_Dubai", 451.0, 466.1, 0.0)):
    r = C.loc[(city, g)]; chk(f"{city} via {g}: median ms", med, r.median_ms); chk("   p95 ms", p95, r.p95_ms); chk("   share within 200 ms", share, r.share_le200_all)
N = pd.read_csv(E / "network_vs_market_contrasts.csv").set_index("contrast")
for k, m, a, b in (("dubai_5_networks", 109.0, 71.3, 144.6), ("AS12008_3_markets", 18.7, 15.3, 31.8), ("portugal_sines_vs_lisbon", 7.2, 3.7, 12.5), ("europe_7_gateways", 45.7, 36.7, 62.7)):
    chk(f"spread {k}: median", m, N.loc[k].median_ms); chk("   p25", a, N.loc[k].p25_ms); chk("   p75", b, N.loc[k].p75_ms)
S = pd.read_csv(E / "dubai_per_source.csv"); S = S[S.cc.isin(["NG", "KE", "ZA"])]
chk("study anchors", 31, len(S)); chk("median spread above 50 ms", 29, (S.median_dubai_spread_ms > 50).sum()); chk("above 100 ms", 17, (S.median_dubai_spread_ms > 100).sum())
O = C.reset_index(); O = O[O.gw.isin(["PT_Sines", "PT_Lisbon", "GB_Slough", "NL_Amsterdam"]) & (O.city != "Dar es Salaam")]
chk("European study pairs within 200 ms in >= 97% of windows, of 40", 36, (O.share_le200_all >= .97).sum())
W = pd.read_csv(E / "simultaneous_per_window.csv")
for k, lab, v in (("inb", "within 200 ms", (26, 39, 40)), ("test", "testable", (8, 13, 16)), ("opt", "optimistic passes", (4, 7, 10)), ("con", "conservative passes", (1, 3, 5))):
    x = W[f"as_registered_{k}"]; chk(f"pairs per window, {lab}: min/median/max", "/".join(map(str, v)), f"{x.min()}/{int(x.median())}/{x.max()}")

print("2 December and the repeat days")
D = pd.read_csv(H / "dubai_asn_control.csv"); D["city"] = D.city.replace({"Abuja, Nigeria": "Abuja", "Johannesburg, South Africa": "Johannesburg", "Kano, Nigeria": "Kano", "Ebene, Mauritius": "Ebene"})
q = D.groupby(["city", "dst_asn"]).rtt_min.min()
chk("Johannesburg AS42473 ms", 106.8, q["Johannesburg", "AS42473"], .05); chk("Chuka AS15802 ms", 162.6, q["Chuka", "AS15802"], .05); chk("Chuka AS15412 ms", 287.5, q["Chuka", "AS15412"], .05)
B = pd.read_csv(R / "latency_by_node_gateway.csv"); pt = pd.read_csv(R / "m4_pair_thresholds.csv"); st = pt[pt.cc.isin(["NG", "KE", "ZA"])]
chk("European pairs within 200 ms, of 40", 39, ((st.gw != "AE_Dubai") & (st.L_nu1 <= 200)).sum()); chk("Dubai AS15412 pairs within 200 ms, of 10", 0, ((st.gw == "AE_Dubai") & (st.L_nu1 <= 200)).sum())
chk("Durban-Sines ms", 204.2, st[(st.city == "Durban") & (st.gw == "PT_Sines")].L_nu1.iloc[0], .05); chk("Johannesburg-Dubai AS15412 ms", 261.2, st[(st.city == "Johannesburg") & (st.gw == "AE_Dubai")].L_nu1.iloc[0], .16)
raw = pd.read_csv(R / "reharvest" / "ping_raw.csv"); near = ["AE_Dubai", "AE_Dubai_AS15802", "AE_Dubai_AS3491", "AE_Dubai_AS42473", "AE_Dubai_AS57187"]
x = raw[(raw.city == "Dar es Salaam") & raw.gw.isin(near) & (raw.day == "2026-12-13")].groupby("gw").rtt.min(); chk("Dar es Salaam spread, 13 Dec, ms", 400.8, x.max() - x.min(), .05)
x = q["Dar es Salaam"]; chk("Dar es Salaam spread, 2 Dec, ms", 390.9, x.max() - x.min(), .06)
d = pd.read_csv(V / "denominators.csv").set_index(["rule", "day"])
for rule, tab in (("within_budget", {"2026-12-02": (39, 25, 14, 9, 5, 5, 9), "2026-12-10": (40, 26, 14, 8, 6, 2, 12), "2026-12-13": (40, 24, 16, 7, 9, 3, 13), "2026-12-16": (40, 25, 15, 6, 9, 2, 13)}),
                  ("original", {"2026-12-02": (39, 24, 15, 9, 6, 5, 10), "2026-12-10": (40, 24, 16, 8, 8, 2, 14), "2026-12-13": (40, 23, 17, 7, 10, 3, 14), "2026-12-16": (40, 23, 17, 6, 11, 2, 15)})):
    for day, v in tab.items():
        r = d.loc[(rule, day)]; chk(f"denominators {rule} {day}", "/".join(map(str, v)), "/".join(str(int(r[c])) for c in ("in_budget", "insufficient", "testable", "opt_pass", "opt_fail", "con_pass", "con_fail")))
chk("pairs passing on all four days", 6, len(pd.read_csv(V / "persistent_pairs.csv")))
ct = pd.read_csv(V / "case_table_2dec.csv"); chk("case-table attachments", 23, len(ct)); chk("passes resting on a single anchor", 0, ct.same_anchor_for_both.sum())
co = pd.read_csv(V / "ext_cooccurrence_2dec.csv"); chk("fewest shared 15-min slots (Cape Town-Lisbon)", 1, co.slots_two_labelled_together.min()); chk("pairs with six or more shared slots", 7, (co.slots_two_labelled_together >= 6).sum())
L = pd.read_csv(V / "label_validation.csv"); chk("exchange addresses confirmed in PeeringDB", 36, L.peeringdb_confirms_exchange.astype(bool).sum()); chk("ambiguous assignments", 7, L.ambiguous.astype(bool).sum())
A = pd.read_csv(V / "frontier_dubai_indexed_both_rules.csv"); A = A[(A.day == "2026-12-02") & (A.lam == 200) & (A.rule == "within_budget")].set_index("dubai")
chk("untested, Dubai single / indexed", "25/27", f"{int(A.untested['single'])}/{int(A.untested['indexed'])}")
sv = pd.read_csv(V / "screen_vs_landing_rule.csv"); chk("landing rule: correct inclusions, screen/25/50/100 km", "12/4/7/7", "/".join(map(str, sv.correct_include)))

print("Models, topology, capacity, bias")
m = pd.read_csv(R / "distance_models.csv"); print("  (distance models:", "; ".join(" ".join(map(str, r)) for r in m.round(4).values.tolist())[:600], ")")
obs = pd.read_csv(H / "latency_obs_free.csv"); obs["city"] = obs.city.replace({"Abuja, Nigeria": "Abuja", "Johannesburg, South Africa": "Johannesburg", "Kano, Nigeria": "Kano", "Ebene, Mauritius": "Ebene"}); y = obs.rtt_min.values.astype(float)


def r2(cols, km=False, s=slice(None)):
    o = obs[s] if not isinstance(s, slice) else obs; yy = o.rtt_min.values.astype(float); X = [np.ones(len(o))]
    for c in cols: X += list(pd.get_dummies(c[o.index], drop_first=True).values.astype(float).T)
    if km: X.append(o.km.values)
    X = np.column_stack(X); b, *_ = np.linalg.lstsq(X, yy, rcond=None); e = yy - X @ b; return 1 - e @ e / ((yy - yy.mean()) ** 2).sum()


cell = obs.gw + "|" + obs.city
for lab, v, got in (("gateway", .6210, r2([obs.gw])), ("node", .1900, r2([obs.city])), ("gateway + node", .8139, r2([obs.gw, obs.city])), ("gateway x node", .8844, r2([cell])),
                    ("gateway x node + distance", .8908, r2([cell], True)), ("distance only", .0070, r2([], True)), ("distance, Dubai excluded", .2165, r2([], True, obs.gw != "AE_Dubai"))): chk(f"R2 {lab}", v, got, 5e-5)
cl = pd.read_csv(R / "closure_pivot.csv"); u = cl[(cl.iloc[:, 0] == "GB") & (cl.iloc[:, 1] == "study countries")].iloc[0]; chk("UK closure, study countries: pairs/cut/degraded", "23/8/7", "/".join(str(int(v)) for v in u.iloc[2:5]))
cc = pd.read_csv(V / "cable_clusters_active.csv"); chk("clusters with 2Africa, planned systems removed, of 8", 7, cc.active_has_2africa.sum()); chk("cluster-system pairs in service", 31, cc.n_active.sum())
K = pd.read_csv(H / "node_it_mw.csv"); chk("built capacity MW", 410.3, K.it_mw.sum(), .05)
cs = pd.read_csv(V / "capacity_shares.csv").set_index("measure").percent_1dp
for k, v in (("pair-average, nu_opt", 44.5), ("pair-average, nu_con", 26.4), ("any-gateway node share, nu_opt", 78.1), ("buyer tied to NL_Amsterdam, nu_opt", 73.0), ("buyer tied to GB_Slough, nu_opt", 71.2)): chk(k + " %", v, cs[k])
ad = pd.read_csv(H / "ADC_reconciled.csv"); w = ad[(ad.base_mw > 0) & ad.source.isna()]; chk("capacity without an independent source, MW", 8.0, w.base_mw.sum(), .05); chk("   sites", 10, len(w))
b = pd.read_csv(V / "bias_offset.csv").set_index("delta_ms"); chk("offset 10/30/50 ms, latency only", "37/31/22", "/".join(str(b.latency_only[i]) for i in (10, 30, 50))); chk("   optimistic", "7/6/1", "/".join(str(b.two_paths_opt[i]) for i in (10, 30, 50)))
s = pd.read_csv(V / "bias_untested_scenarios.csv"); chk("if untested pairs passed: all; outside Nigeria", "34/30; 24/20", "; ".join(f"{a}/{c}" for a, c in zip(s.two_paths_opt[1:], s.two_paths_con[1:])))
print(f"{n - bad} of {n} numbers agree with the paper"); sys.exit(1 if bad else 0)

"""r1_ext28_analysis.py -- the 28-day analyses and the 2 December timing check, from the raw RIPE Atlas results.

Inputs (data/raw/):
  atlas_28d_ping.csv               one row per ping result: gateway, probe, timestamp, window_stop, sent, rcvd, rtts_ms
  atlas_28d_trace_ixhits.csv       one row per hop on an exchange peering LAN (one empty row for a trace without any)
  atlas_2dec_trace_recovered.csv   2 December 18:00-24:00 UTC traceroutes, with time and full address sequence
  peeringdb_ix_20261223.csv        PeeringDB exchange objects (id, name, city, country, region) seen in the traces
and anchors_all.csv (probe -> city), results/rev1/case_table_2dec.csv (written by r1_analyses.py).
Writes results/rev1/ext28/*.csv, results/rev1/ext_trace_times_2dec_labelled.csv, results/rev1/ext_cooccurrence_2dec.csv.
"""
import sys
from pathlib import Path
import datetime as dt
from decimal import Decimal, ROUND_HALF_UP
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
RAW = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data" / "raw"
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "results" / "rev1"
(OUT / "ext28").mkdir(parents=True, exist_ok=True)
FIX = {"Abuja, Nigeria": "Abuja", "Kano, Nigeria": "Kano", "Johannesburg, South Africa": "Johannesburg", "Ebene, Mauritius": "Ebene"}
CITIES = ["Lagos", "Abuja", "Kano", "Nairobi", "Chuka", "Johannesburg", "Cape Town", "Durban", "Pretoria", "Gqeberha", "Dar es Salaam"]
STUDY = CITIES[:10]
DUB = ["AE_Dubai", "AE_Dubai_AS15802", "AE_Dubai_AS3491", "AE_Dubai_AS42473", "AE_Dubai_AS57187"]
A12 = ["FR_Paris", "ES_Madrid", "DE_Frankfurt"]
EUR = ["PT_Sines", "PT_Lisbon", "GB_Slough", "NL_Amsterdam", "FR_Paris", "ES_Madrid", "DE_Frankfurt"]
GW5 = ["PT_Sines", "PT_Lisbon", "GB_Slough", "NL_Amsterdam", "AE_Dubai"]
S0 = 1795575600
STOPS = [S0 + i * 21600 for i in range(112)]
LAM = 200.0


def q(a, p):
    """Linear-interpolation quantile (same rule as the browser code and numpy's default)."""
    return float(np.quantile(np.asarray(a, float), p)) if len(a) else float("nan")


def fx(x, n):
    """Fixed decimals, exact binary value, ties away from zero (the rule used for the published tables)."""
    return "" if not np.isfinite(x) else str(Decimal(float(x)).quantize(Decimal(1).scaleb(-n), rounding=ROUND_HALF_UP))


def f1(x):
    return fx(x, 1)


anc = pd.read_csv(ROOT / "anchors_all.csv")
LOC = {int(r.probe): (r.cc, FIX.get(r.city, r.city)) for r in anc.itertuples()}

# ------------------------------------------------------------------ ping: window minimum per gateway x probe x stop
P = pd.read_csv(RAW / "atlas_28d_ping.csv", dtype={"rtts_ms": str})
P["rmin"] = P.rtts_ms.fillna("").map(lambda s: min((float(x) for x in s.split(";") if x != ""), default=np.inf))
W = P.groupby(["gateway", "probe", "window_stop"]).agg(min=("rmin", "min"), sent=("sent", "sum"), rcvd=("rcvd", "sum"))
Wmin = W["min"].to_dict()


def get(g, p, s):
    v = Wmin.get((g, p, s))
    return v if v is not None and np.isfinite(v) else None


# best vantage per city x gateway x stop, and sent / received
Wr = W.reset_index()
Wr["city"] = Wr.probe.map(lambda p: LOC.get(p, ("", ""))[1])
Wc = Wr[Wr.city.isin(CITIES)]
S = Wc.groupby(["city", "gateway", "window_stop"]).agg(sent=("sent", "sum"), rcvd=("rcvd", "sum"))
Bfin = Wc[np.isfinite(Wc["min"])].groupby(["city", "gateway", "window_stop"])["min"].min()
B = Bfin.to_dict()

rows = []
for (c, g), grp in S.reset_index().groupby(["city", "gateway"]):
    n = len(grp); v = []; slot = {}; wk = {"we": [0, 0], "wd": [0, 0]}
    for s in grp.window_stop:
        d = dt.datetime.fromtimestamp(int(s), dt.timezone.utc)
        h = d.hour; we = "we" if d.weekday() >= 5 else "wd"
        slot.setdefault(h, [0, 0]); slot[h][1] += 1; wk[we][1] += 1
        b = B.get((c, g, s))
        if b is not None:
            v.append(b)
            if b <= LAM:
                slot[h][0] += 1; wk[we][0] += 1
    sh = lambda o: fx(o[0] / o[1], 3) if o and o[1] else ""
    within = sum(1 for x in v if x <= LAM)
    rows.append([c, g, n, len(v), f1(min(v)) if v else "", f1(q(v, .5)), f1(q(v, .95)),
                 fx(1 - grp.rcvd.sum() / grp.sent.sum(), 4), fx(within / n, 3), sh(slot.get(3)), sh(slot.get(9)),
                 sh(slot.get(15)), sh(slot.get(21)), sh(wk["wd"]), sh(wk["we"])])
TC = pd.DataFrame(rows, columns="city,gw,windows,windows_with_reply,min_ms,median_ms,p95_ms,loss,share_le200_all,"
                  "share_le200_03utc,share_le200_09utc,share_le200_15utc,share_le200_21utc,share_le200_weekday,"
                  "share_le200_weekend".split(",")).sort_values(["city", "gw"])
TC.to_csv(OUT / "ext28" / "temporal_city_gateway.csv", index=False)

# ------------------------------------------------------------------ paired contrasts at a fixed source anchor and window
D = {"dub": [], "best15412": [], "a12": [], "pt": [], "eur": []}; per = []
for p in sorted(W.index.get_level_values("probe").unique()):
    if p not in LOC:
        continue
    cc, city = LOC[p]; pp = dict(p=p, city=city, cc=cc, dub=[], n15412=0, nany=0, nw=0)
    for s in STOPS:
        dv = [get(g, p, s) for g in DUB]
        if all(x is not None for x in dv):
            sp = max(dv) - min(dv); D["dub"].append(sp); pp["dub"].append(sp); D["best15412"].append(dv[0] - min(dv))
            pp["nw"] += 1; pp["n15412"] += dv[0] <= LAM; pp["nany"] += min(dv) <= LAM
        av = [get(g, p, s) for g in A12]
        if all(x is not None for x in av):
            D["a12"].append(max(av) - min(av))
        a, b = get("PT_Sines", p, s), get("PT_Lisbon", p, s)
        if a is not None and b is not None:
            D["pt"].append(abs(a - b))
        ev = [get(g, p, s) for g in EUR]
        if all(x is not None for x in ev):
            D["eur"].append(max(ev) - min(ev))
    per.append(pp)
lab = [("dubai_5_networks", "destination network (5)", "market (Dubai) and source anchor", "dub"),
       ("dubai_AS15412_minus_best", "destination network", "market (Dubai) and source anchor", "best15412"),
       ("AS12008_3_markets", "market (Paris/Madrid/Frankfurt)", "destination network (AS12008) and source anchor", "a12"),
       ("portugal_sines_vs_lisbon", "network and city within one country", "country and source anchor", "pt"),
       ("europe_7_gateways", "market and network", "source anchor", "eur")]
NC = pd.DataFrame([[k, v, fixed, len(D[key]), f1(q(D[key], .5)), f1(q(D[key], .25)), f1(q(D[key], .75)), f1(q(D[key], .95)),
                    f1(max(D[key]))] for k, v, fixed, key in lab],
                  columns="contrast,what_varies,what_is_fixed,n_probe_windows,median_ms,p25_ms,p75_ms,p95_ms,max_ms".split(","))
NC.to_csv(OUT / "ext28" / "network_vs_market_contrasts.csv", index=False)
pm = sorted([x for x in per if x["dub"]], key=lambda x: (x["cc"], x["city"], x["p"]))
DS = pd.DataFrame([[x["p"], x["city"], x["cc"], x["nw"], f1(q(x["dub"], .5)), fx(x["n15412"] / x["nw"], 3),
                    fx(x["nany"] / x["nw"], 3)] for x in pm],
                  columns="source_probe,city,cc,windows_all5,median_dubai_spread_ms,share_windows_AS15412_le200,"
                          "share_windows_any_dubai_le200".split(","))
DS.to_csv(OUT / "ext28" / "dubai_per_source.csv", index=False)
study = [x for x in pm if x["cc"] in ("NG", "KE", "ZA")]
summ = {lab_: dict(n=len(st), gt50=sum(q(x["dub"], .5) > 50 for x in st), gt100=sum(q(x["dub"], .5) > 100 for x in st),
                   gt150=sum(q(x["dub"], .5) > 150 for x in st), any_ge50=sum(x["nany"] / x["nw"] >= .5 for x in st),
                   as15412_ge50=sum(x["n15412"] / x["nw"] >= .5 for x in st)) for lab_, st in [("all", pm), ("study", study)]}
pd.DataFrame(summ).T.to_csv(OUT / "ext28" / "dubai_per_source_summary.csv")

# ------------------------------------------------------------------ per-window frontier
fr = []
for s in STOPS:
    a = sum(1 for c in STUDY if B.get((c, "AE_Dubai", s), np.inf) <= LAM)
    b = sum(1 for c in STUDY if min([B.get((c, g, s), np.inf) for g in DUB]) <= LAM)
    e = sum(1 for c in STUDY if min([B.get((c, g, s), np.inf) for g in EUR]) <= LAM)
    fr.append([dt.datetime.fromtimestamp(s, dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), a, b, e])
pd.DataFrame(fr, columns=["stop_utc", "n_study_cities_AS15412_le200", "n_any_dubai_network_le200",
                          "n_any_european_gateway_le200"]).to_csv(OUT / "ext28" / "frontier_per_window.csv", index=False)

# ------------------------------------------------------------------ simultaneous two-path test per window
IXT = pd.read_csv(RAW / "peeringdb_ix_20261223.csv").set_index("ix_id")
EU = set(IXT.index[IXT.region_continent == "Europe"]); IXC = IXT.country.to_dict()
TR = pd.read_csv(RAW / "atlas_28d_trace_ixhits.csv")
TR["ix_id"] = pd.to_numeric(TR.ix_id, errors="coerce")
TR = TR[TR.gateway.isin(GW5)]
TR["city"] = TR.probe.map(lambda p: LOC.get(p, ("", ""))[1]); TR = TR[TR.city.isin(STUDY)]
traces = {}
for (g, p, ts, s), grp in TR.groupby(["gateway", "probe", "timestamp", "window_stop"], sort=False):
    traces.setdefault((LOC[p][1], g, s), []).append((p, [int(x) for x in grp.ix_id.dropna()]))


def pack(sets):
    U = list({tuple(sorted(x)): x for x in sets}.values()); n = len(U); best = [0]

    def dis(a, b):
        if not a or not b:
            return True
        if "*" in a or "*" in b:
            return False
        return not (set(a) & set(b))

    def rec(i, ch):
        if len(ch) + (n - i) <= best[0]:
            return
        if i == n:
            best[0] = max(best[0], len(ch)); return
        if all(dis(c, U[i]) for c in ch):
            rec(i + 1, ch + [U[i]])
        rec(i + 1, ch)
    rec(0, []); return best[0]


modes = ["as_registered", "drop", "shared"]
res = {m: {} for m in modes}; perwin = {m: [] for m in modes}
for s in STOPS:
    cnt = {m: dict(inb=0, test=0, opt=0, con=0, tracewin=0) for m in modes}
    for c in STUDY:
        for g in GW5:
            best = B.get((c, g, s)); inb = best is not None and best <= LAM
            atts = traces.get((c, g, s), [])
            for m in modes:
                r = res[m].setdefault((c, g), dict(win=0, inb=0, tracewin=0, test=0, opt=0, con=0))
                r["win"] += 1
                if inb:
                    r["inb"] += 1; cnt[m]["inb"] += 1
                if atts:
                    r["tracewin"] += 1; cnt[m]["tracewin"] += 1
                sets = []
                for p, ids in atts:
                    tau = get(g, p, s)
                    if tau is None or tau > LAM:
                        continue
                    ids = [i for i in ids if i in EU]
                    if m == "drop":
                        ids = [i for i in ids if i != 64]
                    if not ids:
                        continue
                    cs = {("*" if (m == "shared" and i == 64) else IXC[i]) for i in ids}
                    cs.discard(g.split("_")[0]); sets.append(sorted(cs))
                if len(sets) >= 2:
                    r["test"] += 1; cnt[m]["test"] += 1
                    o = pack(sets); cn = max(1, pack([x for x in sets if x]))
                    if o >= 2:
                        r["opt"] += 1; cnt[m]["opt"] += 1
                    if cn >= 2:
                        r["con"] += 1; cnt[m]["con"] += 1
    for m in modes:
        perwin[m].append(cnt[m])
rows = []
for (c, g) in sorted(res["as_registered"]):
    a, d_, sh = res["as_registered"][(c, g)], res["drop"][(c, g)], res["shared"][(c, g)]
    if a["test"] == 0 and a["inb"] == 0:
        continue
    rows.append([c, g, a["win"], a["inb"], a["tracewin"], a["test"], a["opt"], a["con"], d_["con"], sh["con"]])
pd.DataFrame(rows, columns="city,gw,windows,windows_in_budget,windows_with_trace,windows_testable,windows_opt_pass,"
                           "windows_con_pass,windows_con_pass_ambig_dropped,windows_con_pass_ambig_shared".split(",")) \
    .to_csv(OUT / "ext28" / "simultaneous_nu_per_pair.csv", index=False)
pw = pd.DataFrame([dict(stop=s, **{f"{m}_{k}": perwin[m][i][k] for m in modes for k in ("inb", "test", "opt", "con")})
                   for i, s in enumerate(STOPS)])
pw.to_csv(OUT / "ext28" / "simultaneous_per_window.csv", index=False)
us = TR.merge(IXT[["region_continent"]], left_on="ix_id", right_index=True, how="left")
n_us = us[us.region_continent == "North America"].groupby(["gateway", "probe", "timestamp"]).ngroups

# ------------------------------------------------------------------ 2 December: recovered trace times for the case table
CT = pd.read_csv(OUT / "case_table_2dec.csv")
R2 = pd.read_csv(RAW / "atlas_2dec_trace_recovered.csv")
R2["ips"] = R2.ip_sequence.fillna("").str.split(" ")
lab_rows = []
for r in CT.itertuples():
    tr = R2[(R2.gateway == r.gateway) & (R2.probe == r.probe)]
    m = tr[tr.ips.map(lambda L: r.exchange_ips in L)]
    lab_rows.append([r.gateway, r.probe, len(tr), len(m), int(m.timestamp.min()), int(m.timestamp.max())])
LR = pd.DataFrame(lab_rows, columns="gateway,probe,traces_18_24utc,traces_with_label,label_t_first,label_t_last".split(","))
LR.to_csv(OUT / "ext_trace_times_2dec_labelled.csv", index=False)
co = []
for (c, g), grp in CT.groupby(["city", "gateway"], sort=False):
    T = []
    for r in grp.itertuples():
        tr = R2[(R2.gateway == g) & (R2.probe == r.probe) & R2.ips.map(lambda L: r.exchange_ips in L)]
        T.append([t for t in tr.timestamp if r.ping_t_first - 900 <= t <= r.ping_t_last + 900])
    bins = {}
    for i, ts in enumerate(T):
        for t in ts:
            bins.setdefault(t // 900, set()).add(i)
    co.append([c, g, ";".join(str(len(x)) for x in T), len(bins), sum(len(v) >= 2 for v in bins.values()),
               sum(len(v) == len(T) for v in bins.values())])
pd.DataFrame(co, columns="city,gateway,labelled_traces_in_ping_span,slots,slots_two_labelled_together,"
                         "slots_all_labelled_together".split(",")).to_csv(OUT / "ext_cooccurrence_2dec.csv", index=False)

# ------------------------------------------------------------------ headline checks printed for the record
st = lambda k, m="as_registered": (min(x[k] for x in perwin[m]), float(np.median([x[k] for x in perwin[m]])), max(x[k] for x in perwin[m]))
print("ping results", len(P), "| traces", TR.groupby(["gateway", "probe", "timestamp"]).ngroups, "(study probes, 5 gw)",
      "| 2 Dec recovered traces", len(R2))
print("per-window (min, median, max): in budget", st("inb"), "testable", st("test"), "opt", st("opt"), "con", st("con"),
      "| con, NL-ix dropped", st("con", "drop"))
print("frontier AS15412 max", max(x[1] for x in fr), "| any Dubai", (min(x[2] for x in fr), max(x[2] for x in fr)),
      "| any Europe", (min(x[3] for x in fr), max(x[3] for x in fr)))
print("study-probe traces crossing a North American exchange:", n_us)
print(NC[["contrast", "n_probe_windows", "median_ms", "p25_ms", "p75_ms"]].to_string(index=False))
print("per-source summary:", summ)

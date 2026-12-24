#!/usr/bin/env python3
"""
rise_all.py — single-file pipeline for the compute-hub / submarine-cable study.

FREE sections (1-5) need NO API key and produce all the scientific results.
PAID section (6) needs an Atlas key with 'create measurement' permission.

Usage:
    python3 rise_all.py                     # everything free, ~5-10 min
    python3 rise_all.py --gateways 10 --windows 6
    python3 rise_all.py --plan              # also print the paid measurement plan
    python3 rise_all.py --plan --create     # actually create (needs permission)
"""
import os, re, sys, json, math, time, argparse, warnings, urllib.request, urllib.error
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd

AP = argparse.ArgumentParser()
AP.add_argument("--gateways", type=int, default=6)
AP.add_argument("--windows",  type=int, default=3)
AP.add_argument("--max-ip",   type=int, default=40)
AP.add_argument("--plan",     action="store_true")
AP.add_argument("--create",   action="store_true")
AP.add_argument("--hours",    type=int, default=48)
A = AP.parse_args()

LOG = []
def log(*x):
    s = " ".join(str(v) for v in x); print(s); LOG.append(s)

AFR_CC = ["NG","KE","ZA","GH","TZ","MU","MZ","UG"]
GW_IPS = {  # label: anchor IP  (coords resolved from anchors_all.csv)
    "PT_Sines":"204.27.68.152", "AE_Dubai":"80.77.4.60",
    "GB_Slough":"90.223.193.3", "PT_Lisbon":"185.32.189.249",
    "FR_Marseille":"185.233.32.213", "NL_Amsterdam":"145.220.0.55",
    "GB_London":"140.235.74.68", "IN_Mumbai":"156.154.183.254",
    "SG_Singapore":"203.119.15.254", "FR_Paris":"192.134.1.25",
}
DUBAI = {"AS15412":"80.77.4.60","AS15802":"94.203.76.219","AS3491":"63.222.248.5",
         "AS42473":"37.252.245.94","AS57187":"94.207.43.2"}
MOM, NBO, CHU = [22215,1005929], [7369,7798], [7634]
TRACE_FOCUS = {7401,7623,7805,7587,7828,7369,7798,6882,7634,7463,7467,6569,6779}
BASE = "https://atlas.ripe.net/api/v2"

# ---------------------------------------------------------------- helpers
def http(url, timeout=30, method="GET", body=None, headers=None):
    h = {"User-Agent": "hub-study/1.0"}
    if headers: h.update(headers)
    data = json.dumps(body).encode() if body is not None else None
    if data is not None: h["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=h, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        try: return e.code, e.read().decode()
        except Exception: return e.code, ""
    except Exception as e:
        return None, f"{type(e).__name__}: {e}"

def jget(url, timeout=30, tries=2, quiet=False):
    for k in range(tries):
        st, txt = http(url, timeout)
        if st == 200:
            try: return json.loads(txt)
            except Exception: pass
        time.sleep(1.0 + k)
    if not quiet: log(f"  ! GET failed ({st}) {url[:95]} :: {str(txt)[:110]}")
    return None

def hav(lo1, la1, lo2, la2):
    R = 6371.0; p1, p2 = math.radians(la1), math.radians(la2)
    dp = p2 - p1; dl = math.radians(lo2 - lo1)
    v = math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*R*math.asin(math.sqrt(min(1.0, max(0.0, v))))

def mesh_msm(ip, mtype):
    """target_probe is IGNORED by the API; target_ip + description works."""
    u = (f"{BASE}/measurements/?target_ip={ip}&status=2&type={mtype}"
         f"&description__contains=Anchoring%20Mesh&page_size=3")
    d = jget(u, 25)
    if not d or not d.get("results"): return None, None
    m = d["results"][0]
    return m["id"], m.get("interval") or (240 if mtype == "ping" else 900)

def fetch_window(msm, start, stop):
    return jget(f"{BASE}/measurements/{msm}/results/?start={start}&stop={stop}&format=json",
                timeout=35, tries=2)

# ---------------------------------------------------------------- 1 diagnostics
log("="*72); log("SECTION 1 — environment & key diagnostics"); log("="*72)
log("python", sys.version.split()[0], "| cwd", os.getcwd())
KEY = os.environ.get("ATLAS_KEY", "")
UUID_OK = bool(re.fullmatch(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", KEY))
log("ATLAS_KEY present:", bool(KEY), "| length:", len(KEY), "| UUID format:", UUID_OK)
PERM = False
if not UUID_OK:
    log(">> No valid UUID key. FREE sections 2-5 will still run.")
    log(">> A 68-char value means you exported a Basic-auth blob, not an Atlas key.")
else:
    H = {"Authorization": f"Key {KEY}"}
    st, txt = http(f"{BASE}/anchors/?page_size=1", 25, headers=H)
    log("auth (GET anchors):", st)
    # safe permission probe: invalid body creates NOTHING. 403=perm, 400=perm OK
    st2, txt2 = http(f"{BASE}/measurements/", 30, method="POST", body=[{}], headers=H)
    log("permission probe (POST invalid body):", st2, str(txt2)[:160])
    if st2 == 403:
        log(">> KEY IS ACTIVE BUT LACKS CREATE PERMISSION.")
        log(">> Fix: atlas.ripe.net -> My Atlas -> API Keys -> edit key ->")
        log(">>       tick the 'create/schedule user-defined measurement' permission -> save.")
        log(">> No code change can fix this. Free sections continue.")
    elif st2 == 400:
        PERM = True; log(">> Permission OK. Paid creation is possible.")
    elif st2 in (401,):
        log(">> Key rejected. Re-create it in the UI.")

# ---------------------------------------------------------------- 2 tables
log(""); log("="*72); log("SECTION 2 — anchor / probe / pair tables"); log("="*72)
if os.path.exists("anchors_all.csv"):
    AA = pd.read_csv("anchors_all.csv"); log("loaded anchors_all.csv", AA.shape)
else:
    rows, u = [], f"{BASE}/anchors/?page_size=500"
    while u:
        d = jget(u, 40)
        if not d: break
        for a in d["results"]:
            g = a.get("geometry")
            if g: rows.append(dict(id=a["id"], probe=a["probe"], cc=a["country"],
                                   city=a.get("city"), lon=g["coordinates"][0],
                                   lat=g["coordinates"][1], asn=a.get("as_v4"),
                                   ip=a.get("ip_v4"), live=not a.get("is_disabled")))
        u = d.get("next"); time.sleep(0.3)
    AA = pd.DataFrame(rows); AA.to_csv("anchors_all.csv", index=False)
    log("fetched anchors_all.csv", AA.shape)

AA["live"] = AA["live"].astype(str).str.lower().isin(["true","1"])
LIVE = AA[AA.live]
AFR = LIVE[LIVE.cc.isin(AFR_CC)]
LOC = {int(r.probe): (r.cc, str(r.city), float(r.lon), float(r.lat)) for _, r in AFR.iterrows()}
IP2XY = {str(r.ip): (float(r.lon), float(r.lat)) for _, r in LIVE.iterrows() if pd.notna(r.ip)}
ANCH = set(int(p) for p in AA.probe)
log("live anchors:", len(LIVE), "| African anchors:", len(AFR))

if os.path.exists("probes_focus.csv"):
    PF = pd.read_csv("probes_focus.csv"); log("loaded probes_focus.csv", PF.shape)
else:
    rows = []
    for cc in ("NG","KE","ZA"):
        d = jget(f"{BASE}/probes/?country_code={cc}&status=1&page_size=300", 40)
        for p in (d or {}).get("results", []):
            g = p.get("geometry")
            if g: rows.append(dict(id=p["id"], cc=cc, asn=p.get("asn_v4"),
                                   lon=g["coordinates"][0], lat=g["coordinates"][1]))
        time.sleep(0.3)
    PF = pd.DataFrame(rows); PF.to_csv("probes_focus.csv", index=False)
    log("fetched probes_focus.csv", PF.shape)

if os.path.exists("pairs_candidate.csv"):
    PC = pd.read_csv("pairs_candidate.csv"); log("loaded pairs_candidate.csv", PC.shape)
else:
    rows = []
    for _, p in PF.iterrows():
        for _, g in LIVE.iterrows():
            if g.cc not in AFR_CC and g.cc not in ("PT","GB","FR","NL","AE","IN","SG"): continue
            kind = "terr" if g.cc == p.cc else "intl"
            rows.append(dict(kind=kind, src=int(p.id), src_cc=p.cc, src_lon=p.lon, src_lat=p.lat,
                             dst_probe=int(g.probe), dst_ip=g.ip, dst_cc=g.cc, dst_city=g.city,
                             km=round(hav(p.lon, p.lat, g.lon, g.lat), 1)))
    PC = pd.DataFrame(rows); PC.to_csv("pairs_candidate.csv", index=False)
    log("built pairs_candidate.csv", PC.shape)

# ---------------------------------------------------------------- 3 free ping
log(""); log("="*72); log("SECTION 3 — FREE ping harvest (no key)"); log("="*72)
rows = []
gws = list(GW_IPS.items())[:A.gateways]
for lab, ip in gws:
    msm, iv = mesh_msm(ip, "ping")
    if not msm: log(f"{lab:14s} no mesh found"); continue
    xy = IP2XY.get(ip)
    if xy is None: log(f"{lab:14s} no coords for {ip}, skipping"); continue
    glon, glat = xy; now = int(time.time()); got = 0
    for k in range(A.windows):
        stop = now - k*3600; start = stop - max(260, iv + 20)
        res = fetch_window(msm, start, stop)
        if not res: continue
        for s in res:
            pid = s.get("prb_id")
            if pid in LOC:
                cc, city, lo, la = LOC[pid]
                for h in s.get("result", []):
                    if "rtt" in h:
                        rows.append(dict(gw=lab, msm=msm, probe=pid, cc=cc, city=city,
                                         t=s.get("timestamp"), rtt=h["rtt"],
                                         km=hav(lo, la, glon, glat)))
                        got += 1
        time.sleep(0.4)
    log(f"{lab:14s} msm {msm}  samples {got}")

RAW = pd.DataFrame(rows)
RAW.to_csv("latency_raw_free.csv", index=False)
OBS = pd.DataFrame()
if len(RAW):
    OBS = RAW.groupby(["gw","cc","city","probe"]).agg(
        n=("rtt","size"), rtt_min=("rtt","min"),
        rtt_p05=("rtt", lambda v: float(np.percentile(v, 5))),
        rtt_med=("rtt","median"), km=("km","first")).reset_index()
    OBS["rho"] = OBS.rtt_min / OBS.km / 0.01
    OBS.to_csv("latency_obs_free.csv", index=False)
    log("\nobservations:", len(OBS))
    log(OBS.to_string(index=False, float_format=lambda x: f"{x:.2f}"))

    def analyse(S):
        y = S.rtt_min.values.astype(float); sst = ((y-y.mean())**2).sum()
        dm = lambda s: pd.get_dummies(s.astype(str), drop_first=True).values.astype(float)
        def fit(X):
            X = np.c_[np.ones(len(y)), X]
            b, *_ = np.linalg.lstsq(X, y, rcond=None)
            return 1-((y-X@b)**2).sum()/sst if sst > 0 else float("nan")
        cell = S.gw.astype(str)+"|"+S.city.astype(str); km = S.km.values.astype(float)
        d = dict(n=len(y), R2_gateway=fit(dm(S.gw)), R2_city=fit(dm(S.city)),
                 R2_gw_plus_city=fit(np.c_[dm(S.gw), dm(S.city)]), R2_cell=fit(dm(cell)),
                 R2_cell_plus_dist=fit(np.c_[dm(cell), km]), R2_dist_only=fit(km.reshape(-1,1)))
        b, *_ = np.linalg.lstsq(np.c_[np.ones(len(y)), km], y, rcond=None)
        d["ols_a"], d["ols_b"] = float(b[0]), float(b[1])
        d["spearman_km_rtt"] = float(S.km.rank().corr(S.rtt_min.rank()))
        return d

    log("\n--- per-gateway regression ---")
    for gw, g in OBS.groupby("gw"):
        if len(g) >= 5:
            d = analyse(g)
            log(f"{gw:14s} n={d['n']:3d} a={d['ols_a']:7.1f} b={d['ols_b']:+.5f} "
                f"R2={d['R2_dist_only']:.3f} spearman={d['spearman_km_rtt']:+.3f}")
    if OBS.gw.nunique() > 1 and len(OBS) >= 12:
        d = analyse(OBS)
        log("\n--- POOLED variance decomposition (RTT min) ---")
        for k in ["n","R2_gateway","R2_city","R2_gw_plus_city","R2_cell",
                  "R2_cell_plus_dist","R2_dist_only","ols_a","ols_b","spearman_km_rtt"]:
            log(f"  {k:22s} {d[k]:.4f}" if isinstance(d[k], float) else f"  {k:22s} {d[k]}")
        sp = OBS.groupby(["city","gw"]).rtt_min.agg(["count","min","max"])
        sp["spread"] = sp["max"] - sp["min"]
        log("\n--- within-city spread (ms), same city + same gateway ---")
        log(sp["spread"].unstack("gw").round(1).to_string())
        sp.reset_index().to_csv("within_city_spread.csv", index=False)
        best = OBS.groupby(["city","gw"]).rtt_min.min().unstack("gw")
        log("\n--- best-case RTT (ms) city x gateway ---")
        log(best.round(1).to_string())
        best.to_csv("best_case_matrix.csv")
else:
    log("no ping samples collected — check network / retry later")

# ---------------------------------------------------------------- 4 free traceroute
log(""); log("="*72); log("SECTION 4 — FREE traceroute harvest + hop identity"); log("="*72)
trows = []
for lab, ip in gws[:4]:
    msm, iv = mesh_msm(ip, "traceroute")
    if not msm: log(f"{lab:14s} no traceroute mesh"); continue
    now = int(time.time())
    res = fetch_window(msm, now - iv - 90, now)
    if not res: log(f"{lab:14s} msm {msm} window empty"); continue
    n = 0
    for s in res:
        pid = s.get("prb_id")
        if pid not in LOC: continue
        cc, city, _, _ = LOC[pid]
        for h in s.get("result", []):
            rt = [x["rtt"] for x in h.get("result", []) if "rtt" in x]
            ips = [x["from"] for x in h.get("result", []) if x.get("from")]
            if not ips: continue
            trows.append(dict(gw=lab, msm=msm, probe=pid, cc=cc, city=city,
                              hop=h.get("hop"), rtt_min=min(rt) if rt else None, ip=ips[0]))
            n += 1
    log(f"{lab:14s} msm {msm} hop-rows {n}")
    time.sleep(0.4)

TR = pd.DataFrame(trows)
if len(TR):
    focus = TR[TR.probe.isin(TRACE_FOCUS)]
    uniq = list(dict.fromkeys(focus.ip.tolist()))[:A.max_ip]
    log(f"annotating {len(uniq)} hop IPs via RIPEstat ...")
    cache = {}
    for ip in uniq:
        asn = holder = net = ""
        d = jget(f"https://stat.ripe.net/data/prefix-overview/data.json?resource={ip}", 20, 1, True)
        if d:
            a = d.get("data", {}).get("asns", [])
            if a: asn, holder = a[0].get("asn"), str(a[0].get("holder",""))[:45]
        d = jget(f"https://stat.ripe.net/data/whois/data.json?resource={ip}", 20, 1, True)
        if d:
            for rec in d.get("data", {}).get("records", []):
                for e in rec:
                    if e.get("key") in ("netname","descr") and not net:
                        net = str(e.get("value",""))[:45]
        cache[ip] = (asn, holder, net); time.sleep(0.35)
    TR["asn"]     = TR.ip.map(lambda x: cache.get(x, ("","",""))[0])
    TR["holder"]  = TR.ip.map(lambda x: cache.get(x, ("","",""))[1])
    TR["netname"] = TR.ip.map(lambda x: cache.get(x, ("","",""))[2])
    TR["ixp"] = TR.netname.str.contains("LINX|PEER|IX", case=False, na=False)
    TR.to_csv("trace_hops_annotated.csv", index=False)
    ix = TR[TR.ixp][["gw","cc","city","probe","hop","ip","netname"]].drop_duplicates()
    log("\n--- IXP hops detected (hairpin evidence) ---")
    log(ix.to_string(index=False) if len(ix) else "none in this window")
    log("\n--- example ladders ---")
    for (gw, pid), g in TR[TR.probe.isin(TRACE_FOCUS)].groupby(["gw","probe"]):
        if gw not in ("AE_Dubai","GB_Slough"): continue
        g = g.sort_values("hop")
        log(f"\n{gw} <- probe {pid} ({g.cc.iloc[0]} {g.city.iloc[0]})")
        for _, r in g.iterrows():
            log(f"  {int(r.hop):>2} {str(round(r.rtt_min,1) if pd.notna(r.rtt_min) else '*'):>8} "
                f"{r.ip:<16} {r.netname}")
else:
    log("no traceroute rows")

# ---------------------------------------------------------------- 5 Dubai ASN control
log(""); log("="*72); log("SECTION 5 — FREE destination-ASN control (co-located Dubai anchors)"); log("="*72)
crows = []
for lab, ip in DUBAI.items():
    msm, iv = mesh_msm(ip, "ping")
    if not msm: log(f"{lab:10s} no mesh"); continue
    now = int(time.time()); res = fetch_window(msm, now - max(260, iv+20), now)
    n = 0
    for s in (res or []):
        pid = s.get("prb_id")
        if pid in LOC:
            rt = [h["rtt"] for h in s.get("result", []) if "rtt" in h]
            if rt:
                crows.append(dict(dst_asn=lab, probe=pid, cc=LOC[pid][0],
                                  city=LOC[pid][1], rtt_min=min(rt))); n += 1
    log(f"{lab:10s} msm {msm} African sources {n}")
    time.sleep(0.4)
CT = pd.DataFrame(crows)
if len(CT):
    CT.to_csv("dubai_asn_control.csv", index=False)
    piv = CT.pivot_table(index="city", columns="dst_asn", values="rtt_min")
    piv["spread_ms"] = piv.max(axis=1) - piv.min(axis=1)
    log("\nSAME destination point, DIFFERENT destination ASN — RTT min (ms):")
    log(piv.round(1).to_string())
    log("\nIf spread is small (<10 ms) the gateway effect is geographic;")
    log("if large, the model tensor needs a destination-ASN index too.")
    piv.to_csv("dubai_asn_spread.csv")

# ---------------------------------------------------------------- 6 paid plan
if A.plan:
    log(""); log("="*72); log("SECTION 6 — paid measurement plan"); log("="*72)
    P = PC[(PC.src != PC.dst_probe) & (PC.km > 5)].copy()
    def pick(srcs=None, dp=None, dc=None):
        m = P[P.src.isin(srcs)] if srcs is not None else P
        if dp is not None: m = m[m.dst_probe.isin(dp)]
        if dc is not None: m = m[m.dst_city.isin(dc)]
        return m.drop_duplicates(["src","dst_probe"])
    s1 = pd.concat([pick(MOM, dp=NBO), pick([22215], dp=CHU)])
    s2 = pd.concat([pick([22215], dc=["Dubai","Sines","Slough"]),
                    pick([1005929], dc=["Dubai","Sines"])])
    lg = PF[(PF.cc=="NG") & PF.lon.between(3.3,3.7) & ~PF.id.isin(ANCH)]
    lg = lg.drop_duplicates("asn").head(3).id.tolist()
    s3 = pick(lg, dc=["Sines","Dubai"])
    jp = PF[(PF.cc=="ZA") & PF.lon.between(27.8,28.4) & ~PF.id.isin(ANCH)]
    jp = jp.drop_duplicates("asn").head(3).id.tolist()
    s4 = pick(jp, dc=["Slough","Dubai"])
    ping = pd.concat([s1,s2,s3,s4]).drop_duplicates(["src","dst_probe"])
    trace = pd.concat([pick([22215], dp=[7369]), pick([22215], dc=["Dubai","Sines"]),
                       pick(lg[:2], dc=["Dubai"]).groupby("src").head(1),
                       pick(lg[:1], dc=["Sines"]),
                       pick(jp[:1], dc=["Slough","Dubai"])]).drop_duplicates(["src","dst_probe"])
    plan = [(r,"ping") for _,r in ping.iterrows()] + [(r,"traceroute") for _,r in trace.iterrows()]
    log(f"PLAN: {len(ping)} ping recurring {A.hours}h + {len(trace)} traceroute one-off")
    for r,t in plan:
        log(f"  {t:10s} {int(r.src)} ({r.src_cc}) -> {r.dst_city} ({r.dst_cc}) {r.km:.0f} km")
    if A.create and not PERM:
        log("\n>> --create ignored: permission probe did not return 400. Fix the key first.")
    elif A.create and PERM:
        H = {"Authorization": f"Key {KEY}"}; made = []
        for r,t in plan:
            one = (t == "traceroute")
            d = dict(target=r.dst_ip, af=4, type=t, is_oneoff=one,
                     description=f"hub {t} {int(r.src)}->{r.dst_city}")
            d.update(dict(packets=3, size=48, interval=900) if t=="ping"
                     else dict(packets=3, protocol="ICMP", first_hop=1, max_hops=32,
                               response_timeout=4000))
            body = {"definitions":[d],
                    "probes":[{"value":str(int(r.src)),"type":"probes","requested":1}]}
            if not one: body["stop_time"] = int(time.time()) + A.hours*3600
            st, txt = http(f"{BASE}/measurements/", 45, "POST", [body], H)
            if st in (200,201):
                mid = json.loads(txt)["measurements"][0]
                made.append(dict(msm=mid, type=t, **r.to_dict()))
                log("created", mid, t, int(r.src), "->", r.dst_city)
            else:
                log("FAIL", st, str(txt)[:300])
                if st in (401,403): break
            time.sleep(1.0)
        pd.DataFrame(made).to_csv("my_measurements.csv", index=False)
        log("created", len(made), "measurements")

# ---------------------------------------------------------------- 7 report
with open("REPORT.txt","w") as f: f.write("\n".join(LOG))
log(""); log("="*72)
log("Wrote REPORT.txt plus any of: anchors_all.csv, probes_focus.csv, pairs_candidate.csv,")
log("latency_raw_free.csv, latency_obs_free.csv, within_city_spread.csv, best_case_matrix.csv,")
log("trace_hops_annotated.csv, dubai_asn_control.csv, dubai_asn_spread.csv")
log("Send back REPORT.txt (it contains everything I need).")
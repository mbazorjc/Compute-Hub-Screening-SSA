"""reharvest.py -- step 4: three-day stability, three more gateways, Mombasa.

Run this on your own machine; atlas.ripe.net and stat.ripe.net must be reachable.

    python3 reharvest.py harvest                      # no key, no credits
    python3 reharvest.py harvest --only DE_Frankfurt  # redo one gateway, same days, merged into the files
    python3 reharvest.py report                       # offline: the checks the paper needs -> report.txt
    python3 reharvest.py paths                        # names new hop addresses, then disjoint paths per day
    python3 reharvest.py mombasa                      # prints the request and stops
    python3 reharvest.py mombasa --create             # spends credits; asks for the key, hidden
    python3 reharvest.py mombasa --fetch              # about 10 minutes later: downloads the results

Files go to results/reharvest/, or to reharvest/ if they are already there. A gateway is kept only if African anchors
returned samples to it. AS36236 is labelled Dubai in the registry but its
coordinates are 91 km away, and AS215024 is 7 km away, so report leaves both out of
the Dubai comparison. The other five lie within 0.6 km of one another.
The key is used for one request, never stored or printed.
"""
import argparse, getpass, itertools, json, os, time, urllib.parse, urllib.request
from pathlib import Path
import pandas as pd

HERE = Path(__file__).resolve().parent; OUT = HERE / "results" / "reharvest"
if not (OUT / "ping_raw.csv").exists() and (HERE / "reharvest" / "ping_raw.csv").exists(): OUT = HERE / "reharvest"
OUT.mkdir(parents=True, exist_ok=True)
API = "https://atlas.ripe.net/api/v2/"
FIX = {"Abuja, Nigeria": "Abuja", "Kano, Nigeria": "Kano", "Johannesburg, South Africa": "Johannesburg", "Ebene, Mauritius": "Ebene"}
GW = {"PT_Sines": "204.27.68.152", "PT_Lisbon": "185.32.189.249", "GB_Slough": "90.223.193.3", "NL_Amsterdam": "145.220.0.55", "AE_Dubai": "80.77.4.60"}
NEW = {"DE_Frankfurt": ("DE", "Frankfurt"), "FR_Paris": ("FR", "Paris"), "ES_Madrid": ("ES", "Madrid")}
SAMPLED = ["NG", "KE", "ZA", "GH", "TZ", "MU", "MZ", "UG"]


def get(path, tries=4):
    for k in range(tries):
        try:
            q = urllib.request.Request(path if path.startswith("http") else API + path, headers={"User-Agent": "hub-study/2.0"})
            return json.loads(urllib.request.urlopen(q, timeout=60).read())
        except Exception as e:
            if k == tries - 1: print("   gave up:", type(e).__name__); return None
            time.sleep(3 * (k + 1))


def anchors():
    A = pd.read_csv(HERE / "anchors_all.csv"); A = A[A.live.astype(str).str.lower() == "true"].copy(); A["city"] = A.city.replace(FIX); return A


def gateways(A):
    g = dict(GW)
    for lab, (cc, city) in NEW.items():
        s = A[(A.cc == cc) & A.city.str.contains(city, case=False, na=False) & A.ip.notna()]
        g[lab] = list(s.ip)[:12]                     # candidates; the first that African anchors reach is kept
    for r in A[(A.cc == "AE") & (A.city == "Dubai")].itertuples():
        if r.ip != GW["AE_Dubai"]: g[f"AE_Dubai_AS{int(r.asn)}"] = r.ip
    return g


def mesh(ip, kind):
    q = urllib.parse.urlencode({"target_ip": ip, "status": 2, "type": kind, "description__contains": "Anchoring Mesh", "page_size": 2})
    d = get("measurements/?" + q)
    if not d or not d.get("results"): return None
    m = d["results"][0]; return m["id"], m.get("interval") or (240 if kind == "ping" else 900)


def stops(days, gap):
    base = int(time.time()) // 86400 * 86400 - 3600        # 23:00 UTC yesterday
    return [base - d * gap * 86400 for d in range(days)]


def collect(msm, iv, kind, ends, loc, lab):
    rows = []
    for end in ends:
        for w in range(3 if kind == "ping" else 4):
            stop = end - w * 3600; start = stop - (max(260, iv + 20) if kind == "ping" else iv + 90)
            for s in get(f"measurements/{msm}/results/?start={start}&stop={stop}&format=json") or []:
                p = s.get("prb_id")
                if p not in loc: continue
                cc, city = loc[p]; common = dict(day=time.strftime("%Y-%m-%d", time.gmtime(end)), window=w, gw=lab, probe=p, cc=cc, city=city)
                if kind == "ping": rows += [dict(common, rtt=x["rtt"]) for x in s.get("result", []) if "rtt" in x]
                else:
                    for h in s.get("result", []):
                        ok = [x for x in h.get("result", []) if x.get("from")]
                        if ok: rows.append(dict(common, hop=h.get("hop"), ip=ok[0]["from"], rtt=min((x["rtt"] for x in ok if "rtt" in x), default=None)))
            time.sleep(.4)
    return rows


def harvest(days, gap, only):
    A = anchors(); loc = {int(r.probe): (r.cc, r.city) for r in A[A.cc.isin(SAMPLED)].itertuples()}
    G = gateways(A); ends = stops(days, gap); new = dict(gateways_used=[], ping_raw=[], trace_hops=[])
    if only:
        bad = set(only) - set(G)
        if bad: raise SystemExit(f"unknown gateway {sorted(bad)}; choose from {sorted(G)}")
        G = {k: G[k] for k in only}
        if (OUT / "ping_raw.csv").exists():                # same days as the files already there
            ds = sorted(pd.read_csv(OUT / "ping_raw.csv").day.unique(), reverse=True)
            ends = [int(pd.Timestamp(d, tz="UTC").timestamp()) + 23 * 3600 for d in ds]
    for lab, ips in G.items():
        for ip in ([ips] if isinstance(ips, str) else ips):
            mp, mt = mesh(ip, "ping"), mesh(ip, "traceroute")
            if not (mp and mt): continue
            got = collect(*mp, "ping", ends, loc, lab)
            if got: break
        else: print(f"{lab:22s} no anchor here returned African samples"); continue
        new["gateways_used"].append(dict(gw=lab, ip=ip, ping=mp[0], traceroute=mt[0])); new["ping_raw"] += got
        new["trace_hops"] += collect(*mt, "traceroute", ends, loc, lab)
        print(f"{lab:22s} ping {mp[0]}  traceroute {mt[0]}  samples {len(got)}")
    for n, rows in new.items():
        f = OUT / f"{n}.csv"; d = pd.DataFrame(rows)
        if only and f.exists():
            old = pd.read_csv(f); d = pd.concat([old[~old.gw.isin(d.gw.unique() if len(d) else [])], d])
        d.to_csv(f, index=False)


def report():
    """Offline. Answers, in order: is it stable, is the 60 ms route real, does the 200 ms count hold."""
    out = []; say = lambda *x: out.append(" ".join(str(v) for v in x))
    R = pd.read_csv(OUT / "ping_raw.csv"); R["city"] = R.city.replace(FIX)
    day = R.groupby(["city", "gw", "day"]).rtt.min().unstack("day"); days = list(day.columns)
    S = pd.DataFrame(dict(days=day.notna().sum(axis=1), best=day.min(axis=1), range_ms=day.max(axis=1) - day.min(axis=1))); S["range_pct"] = 100 * S.range_ms / S.best
    S = S[S.days >= 2]; S.round(2).to_csv(OUT / "stability.csv")
    say("DAYS", *days); say("SAMPLES", R.groupby("gw").size().to_dict())
    say("\n1. RANGE ACROSS DAYS (ms), pairs", len(S), "median", S.range_ms.median().round(1), "p90", S.range_ms.quantile(.9).round(1), "max", S.range_ms.max().round(1))
    say(S.sort_values("range_ms", ascending=False).head(12).round(1).to_string())
    say("\n2. DAR ES SALAAM TO DUBAI, best RTT per day, with sample counts")
    d = R[(R.city == "Dar es Salaam") & R.gw.str.startswith("AE_Dubai")]
    say(d.pivot_table(index="gw", columns="day", values="rtt", aggfunc=["min", "count"]).round(1).to_string())
    near = day[[g.startswith("AE_Dubai") and g not in ("AE_Dubai_AS36236", "AE_Dubai_AS215024") for g in day.index.get_level_values("gw")]]
    sp = near.groupby("city").max() - near.groupby("city").min(); say("\nSpread across Dubai networks per day (ms)"); say(sp.round(1).to_string())
    O = pd.read_csv(HERE / "latency_obs_free.csv"); O["city"] = O.city.replace(FIX); first = O.groupby(["city", "gw"]).rtt_min.min()
    both = pd.DataFrame(dict(first=first, now=day.min(axis=1))).dropna(); both["change"] = both.now - both["first"]
    say("\n3. AGAINST THE 2 DECEMBER HARVEST, pairs", len(both), "median absolute change", both.change.abs().median().round(1), "ms"); say(both.loc[both.change.abs().sort_values(ascending=False).index].head(12).round(1).to_string())
    cc = O.groupby("city").cc.first(); st = [c for c in cc.index if cc[c] in ("NG", "KE", "ZA")]
    say("\n4. STUDY-COUNTRY PAIRS WITHIN 200 MS, original five gateways"); P = day[[c in st and g in GW for c, g in day.index]]
    f5 = first[[c in st and g in GW for c, g in first.index]]; say("2 December:", int((f5 <= 200).sum()), "of", len(f5))
    for x in days: say(x + ":", int((P[x] <= 200).sum()), "of", int(P[x].notna().sum()))
    flip = P[(P.min(axis=1) <= 200) & (P.max(axis=1) > 200)]; say("Pairs that cross 200 ms between days:"); say(flip.round(1).to_string() if len(flip) else "none")
    txt = "\n".join(out); (OUT / "report.txt").write_text(txt, encoding="utf-8"); print(txt)


# exact whois netname -> exchange country (the registry of fix.py)
REG = {"LINX-PEER-LON1": "GB", "LINX-PEER-LON2": "GB", "LONAP-PEERING": "GB", "NL-AMSIX-PEERINGLAN1": "NL", "NL-ix": "NL", "Frys-IX-PEERINGLAN-IPV4": "NL", "NL-OPEN-PEERING": "NL",
       "DE-CIX-LIS-IXP-IPv4": "PT", "PTSERVIDOR-AT-GIGAPIX-1": "PT", "DE-CIX-FRA-IXP": "DE", "DE-CIX-MAD-IXP-IPV4": "ES"}
PAT = r"IXP|IX-|-IX|PEERING|PEER-LAN|LINX|AMSIX|DECIX|DE-CIX|FRANCE-IX|ESPANIX|MIX-|NETNOD|SWISSIX|BCIX|INEX"


def packing(sets):
    V = sorted(set(sets), key=sorted)
    for k in range(len(V), 0, -1):
        if any(all(not (a & b) for a, b in itertools.combinations(c, 2)) for c in itertools.combinations(V, k)): return k
    return 0


def paths():
    T = pd.read_csv(OUT / "trace_hops.csv"); T["city"] = T.city.replace(FIX); T = T[(T.rtt < 1000) | T.rtt.isna()]; cf = OUT / "hop_names.csv"
    K = pd.read_csv(HERE / "trace_hops_full_annotated.csv")[["ip", "netname", "descr"]].drop_duplicates("ip")
    if cf.exists(): K = pd.concat([pd.read_csv(cf), K]).drop_duplicates("ip")
    todo = sorted(set(T.ip) - set(K.ip)); print(len(set(T.ip)), "hop addresses,", len(todo), "new"); rows, failed = [], 0
    for n, ip in enumerate(todo):
        w = get(f"https://stat.ripe.net/data/whois/data.json?resource={ip}", 2); name = desc = ""
        if w is None: failed += 1; continue                # left out of the cache, so a rerun tries it again
        for rec in (w.get("data") or {}).get("records", []):
            for e in rec:
                if e.get("key") == "netname" and not name: name = str(e.get("value", ""))
                elif e.get("key") == "descr" and not desc: desc = str(e.get("value", ""))
        rows.append(dict(ip=ip, netname=name, descr=desc)); time.sleep(.3)
        if (n + 1) % 50 == 0: print("  ", n + 1, "named")
    K = pd.concat([K, pd.DataFrame(rows, columns=["ip", "netname", "descr"])]); K.to_csv(cf, index=False)
    if failed: print("!!", failed, "addresses could not be named; run paths again before using the counts")
    T = T.merge(K, on="ip", how="left"); T["netname"] = T.netname.fillna("").astype(str).str.strip()
    ix = (T.netname + " " + T.descr.fillna("").astype(str)).str.upper().str.contains(PAT, regex=True)
    u = T[ix & ~T.netname.isin(REG)].groupby(["netname", "descr"], dropna=False).agg(addresses=("ip", "nunique"), max_hop=("hop", "max"), gateways=("gw", lambda s: ",".join(sorted(set(s)))[:60])).reset_index()
    if len(u): print("Exchange-like names outside the registry. African ones are expected; a European one must be added to REG:"); print(u.to_string(index=False))
    E = T[T.netname.isin(REG)].copy(); E["x"] = E.netname.map(REG); rows = []
    for (d, c, g), s in E.groupby(["day", "city", "gw"]):
        dest = g.split("_")[0]; I = [frozenset(q.x) - {dest} for _, q in s.groupby("probe")]
        rows.append(dict(day=d, city=c, gw=g, n_evidenced=len(I), nu_opt=packing(I), nu_con=max(1, packing([i for i in I if i]))))
    N = pd.DataFrame(rows); N.to_csv(OUT / "nu_by_day.csv", index=False)
    for col in ("nu_opt", "nu_con"): print(f"\n{col}, best gateway per node and day, five original gateways"); print(N[N.gw.isin(GW)].groupby(["city", "day"])[col].max().unstack("day").to_string())
    w = N[N.gw.isin(GW)].pivot_table(index=["city", "gw"], columns="day", values="nu_opt"); ch = w[(w.max(axis=1) != w.min(axis=1)) & (w.notna().sum(axis=1) > 1)]
    print(f"\nPairs whose nu_opt changes between days: {len(ch)} of {len(w)}"); print(ch.to_string() if len(ch) else "none")


def mombasa_fetch():
    f = OUT / "mombasa_ids.json"
    if not f.exists(): raise SystemExit("no mombasa_ids.json: run mombasa --create first")
    rows = []
    for m in json.loads(f.read_text())["measurements"]:
        meta = get(f"measurements/{m}/") or {}; lab = meta.get("description", "").replace("Mombasa to ", "")
        for s in get(f"measurements/{m}/results/?format=json") or []:
            if meta.get("type") == "ping": rows += [dict(msm=m, kind="ping", gw=lab, probe=s["prb_id"], hop=None, ip=s.get("dst_addr"), rtt=x["rtt"]) for x in s.get("result", []) if "rtt" in x]
            else: rows += [dict(msm=m, kind="traceroute", gw=lab, probe=s["prb_id"], hop=h.get("hop"), ip=x["from"], rtt=x.get("rtt")) for h in s.get("result", []) for x in h.get("result", [])[:1] if x.get("from")]
    d = pd.DataFrame(rows, columns=["msm", "kind", "gw", "probe", "hop", "ip", "rtt"]); d.to_csv(OUT / "mombasa.csv", index=False)
    if not len(d): print("no results yet; try again in a few minutes"); return
    print(d[d.kind == "ping"].groupby(["gw", "probe"]).rtt.agg(["count", "min"]).round(1).to_string())


def mombasa(create):
    if create and (OUT / "mombasa_ids.json").exists(): raise SystemExit("already created once (mombasa_ids.json exists); use --fetch")
    nbo = anchors().query("city=='Nairobi'").ip.iloc[0]; defs = []
    for lab, ip in {"KE_Nairobi": nbo, **GW}.items():
        defs += [dict(type="ping", af=4, target=ip, packets=10, description=f"Mombasa to {lab}"), dict(type="traceroute", af=4, target=ip, protocol="ICMP", paris=16, description=f"Mombasa to {lab}")]
    body = dict(definitions=defs, probes=[dict(type="probes", value="22215,1005929", requested=2)], is_oneoff=True)
    print(json.dumps(body, indent=1))
    if not create: print(f"\n{len(defs)} one-off measurements, 2 probes. Nothing was sent. Add --create to spend credits."); return
    key = os.environ.get("ATLAS_KEY") or getpass.getpass("RIPE Atlas key (hidden, not stored): ").strip()
    if not key: raise SystemExit("no key given; nothing was sent")
    q = urllib.request.Request(API + "measurements/", data=json.dumps(body).encode(), headers={"Authorization": "Key " + key, "Content-Type": "application/json"})
    r = json.loads(urllib.request.urlopen(q, timeout=60).read()); (OUT / "mombasa_ids.json").write_text(json.dumps(r)); print("created", r)


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("cmd", choices=["harvest", "report", "stability", "paths", "mombasa"]); a.add_argument("--days", type=int, default=3)
    a.add_argument("--gap", type=int, default=3, help="days between sampled days"); a.add_argument("--only", nargs="+", help="gateway labels to redo")
    a.add_argument("--create", action="store_true"); a.add_argument("--fetch", action="store_true"); v = a.parse_args()
    if v.cmd == "harvest": harvest(v.days, v.gap, v.only)
    elif v.cmd in ("report", "stability"): report()
    elif v.cmd == "paths": paths()
    else: mombasa_fetch() if v.fetch else mombasa(v.create)

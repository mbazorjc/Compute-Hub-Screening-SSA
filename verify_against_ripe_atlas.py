"""verify_against_ripe_atlas.py -- checks the shipped raw measurements against the public RIPE Atlas archive.

    python3 verify_against_ripe_atlas.py              40 random windows (a few minutes)
    python3 verify_against_ripe_atlas.py --n 200      more windows
    python3 verify_against_ripe_atlas.py --all        every window (slow: about 2,400 requests)
    python3 verify_against_ripe_atlas.py --seed 7     another random draw

Needs internet access to atlas.ripe.net; no key. Each window is downloaded again and every shipped value of that window
must be in the archive. Extra archive results are counted but are not an error: probes can deliver results late."""
import argparse, json, random, sys, time, urllib.request
from collections import Counter
from pathlib import Path
import pandas as pd

D = Path(__file__).resolve().parent / "data"; API = "https://atlas.ripe.net/api/v2/measurements/"
MSM = {"PT_Sines": (91695155, 91695154), "PT_Lisbon": (10590227, 10590226), "GB_Slough": (15556036, 15556035),
       "NL_Amsterdam": (130457252, 130457251), "AE_Dubai": (34466562, 34466561), "FR_Paris": (29706273, 29706272),
       "ES_Madrid": (29691816, 29691815), "DE_Frankfurt": (29656930, 29656929), "AE_Dubai_AS15802": (29535586, 29535585),
       "AE_Dubai_AS3491": (51454782, 51454781), "AE_Dubai_AS42473": (15872959, 15872958), "AE_Dubai_AS57187": (89460888, 89460887),
       "AE_Dubai_AS215024": (82189855, 82189854), "AE_Dubai_AS36236": (25492369, 25492368)}


def get(msm, start, stop, probes):
    u = f"{API}{msm}/results/?start={start}&stop={stop}&probe_ids={','.join(map(str, probes))}&format=json"
    for k in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "paper-verification"}), timeout=90) as r: return json.load(r)
        except Exception as e:
            err = e; time.sleep(2 * (k + 1))
    raise SystemExit(f"RIPE Atlas not reachable ({err}); nothing was verified")


pings = lambda s: [x["rtt"] for x in s.get("result", []) if x.get("rtt") is not None]


def hops(s):
    """First replying address of each hop, as in the harvest scripts."""
    out = []
    for h in s.get("result", []):
        a = [x["from"] for x in h.get("result", []) if x.get("from")]
        if a: out.append((h.get("hop"), a[0]))
    return out


def sequence(s):
    """Address sequence of a traceroute, '*' for a hop without a reply."""
    return " ".join(next((x["from"] for x in h.get("result", []) if x.get("from")), "*") for h in s.get("result", []))


def tasks():
    T = []
    for (g, day, w), s in pd.read_csv(D / "ripe_atlas_repeat/ping_raw.csv").groupby(["gw", "day", "window"]):
        stop = int(pd.Timestamp(day, tz="UTC").timestamp()) + 23 * 3600 - w * 3600
        T.append((f"repeat ping {g} {day} window {w}", MSM[g][0], stop - 260, stop, s.probe.unique(), Counter((int(p), round(r, 3)) for p, r in zip(s.probe, s.rtt)),
                  lambda J: Counter((s["prb_id"], round(r, 3)) for s in J for r in pings(s))))
    for (g, day, w), s in pd.read_csv(D / "ripe_atlas_repeat/trace_hops.csv").groupby(["gw", "day", "window"]):
        stop = int(pd.Timestamp(day, tz="UTC").timestamp()) + 23 * 3600 - w * 3600
        T.append((f"repeat traceroute {g} {day} window {w}", MSM[g][1], stop - 990, stop, s.probe.unique(), Counter((int(p), int(h), i) for p, h, i in zip(s.probe, s.hop, s.ip)),
                  lambda J: Counter((s["prb_id"], h, i) for s in J for h, i in hops(s))))
    R = pd.read_csv(D / "ripe_atlas_2dec/latency_raw_free.csv")
    for (g, w), s in R.groupby(["gw", R.t // 3600]):
        T.append((f"2 December ping {g} {pd.Timestamp(int(s.t.min()), unit='s'):%H:%M}", MSM[g][0], int(s.t.min()), int(s.t.max()), s.probe.unique(),
                  Counter((int(p), int(t), round(r, 3)) for p, t, r in zip(s.probe, s.t, s.rtt)), lambda J: Counter((s["prb_id"], s["timestamp"], round(r, 3)) for s in J for r in pings(s))))
    C = pd.read_csv(D / "ripe_atlas_2dec/dubai_asn_control.csv")
    for a, s in C.groupby("dst_asn"):                      # one window each, 22:50-23:00 UTC; the file keeps the minimum per result
        g = "AE_Dubai" if a == "AS15412" else f"AE_Dubai_{a}"; stop = int(pd.Timestamp("2026-12-02 23:00", tz="UTC").timestamp())
        T.append((f"2 December Dubai control {a}", MSM[g][0], stop - 600, stop, s.probe.unique(), Counter((int(p), round(r, 3)) for p, r in zip(s.probe, s.rtt_min)),
                  lambda J: Counter((s["prb_id"], round(min(pings(s)), 3)) for s in J if pings(s))))
    X = pd.read_csv(D / "ripe_atlas_2dec/atlas_2dec_trace_recovered.csv")
    for (g, h), s in X.groupby(["gateway", X.timestamp // 3600]):
        T.append((f"2 December traceroute {g} hour {pd.Timestamp(int(h) * 3600, unit='s'):%H} UTC", MSM[g][1], int(s.timestamp.min()), int(s.timestamp.max()), s.probe.unique(),
                  Counter((int(p), int(t), str(q)) for p, t, q in zip(s.probe, s.timestamp, s.ip_sequence)),
                  lambda J: Counter((s["prb_id"], s["timestamp"], sequence(s)) for s in J)))
    P = pd.read_csv(D / "ripe_atlas_28d/atlas_28d_ping.csv", dtype={"rtts_ms": str})
    for (g, w), s in P.groupby(["gateway", "window_stop"]):
        T.append((f"28-day ping {g} {pd.Timestamp(int(w), unit='s'):%d %b %H:%M}", MSM[g][0], int(w) - 300, int(w), s.probe.unique(),
                  Counter((int(p), int(t), int(a), int(b)) for p, t, a, b in zip(s.probe, s.timestamp, s.sent, s.rcvd)) + Counter((int(p), int(t), float(v)) for p, t, q in zip(s.probe, s.timestamp, s.rtts_ms.fillna("")) for v in q.split(";") if v),
                  "ping28"))
    L = pd.read_csv(D / "ripe_atlas_28d/atlas_28d_trace_ixhits.csv")
    for (g, w), s in L.groupby(["gateway", "window_stop"]):
        h = s.dropna(subset=["ip"])
        T.append((f"28-day traceroute {g} {pd.Timestamp(int(w), unit='s'):%d %b %H:%M}", MSM[g][1], int(w) - 990, int(w), s.probe.unique(),
                  Counter((int(p), int(t), int(a), i) for p, t, a, i in zip(h.probe, h.timestamp, h.hop, h.ip)), lambda J: Counter((s["prb_id"], s["timestamp"], h, i) for s in J for h, i in hops(s))))
    return T


def compare(task, fetch=get):
    """Returns (shipped values, shipped values absent from the archive, archive values not shipped)."""
    lab, msm, a, b, probes, have, f = task; J = fetch(msm, a, b, sorted(int(p) for p in probes))
    if f != "ping28": live = f(J); return sum(have.values()), sum((have - live).values()), sum((live - have).values())
    live = Counter((s["prb_id"], s["timestamp"], s["sent"], s["rcvd"]) for s in J); miss = 0; pool = {}
    for s in J: pool.setdefault((s["prb_id"], s["timestamp"]), []).extend(pings(s))          # shipped with two decimals
    for k, c in have.items(): miss += max(0, c - live[k]) if len(k) == 4 else (0 if any(abs(k[2] - v) <= .00501 for v in pool.get(k[:2], [])) else c)
    return sum(have.values()), miss, max(0, sum(live.values()) - sum(c for k, c in have.items() if len(k) == 4))


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--n", type=int, default=40); a.add_argument("--all", action="store_true"); a.add_argument("--seed", type=int, default=1)
    v = a.parse_args(); T = tasks()
    print(len(T), "windows in the package;", "checking all" if v.all else f"checking {min(v.n, len(T))} at random (seed {v.seed})")
    if not v.all: random.seed(v.seed); T = random.sample(T, min(v.n, len(T)))
    tot = absent = late = 0
    for t in T:
        n, m, e = compare(t); tot += n; absent += m; late += e
        print(f"  {'ok ' if not m else 'BAD'} {t[0]:58s} {n:5d} values, {m} not in the archive" + (f", {e} extra in the archive" if e and "28-day trace" not in t[0] else "")); time.sleep(.3)
    print(f"{tot} shipped values checked, {absent} not found in the archive"); sys.exit(1 if absent else 0)

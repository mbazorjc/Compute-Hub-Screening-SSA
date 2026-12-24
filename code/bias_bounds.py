"""bias_bounds.py -- how far the sampling biases can move the 200 ms counts (paper: bias table). No cost input.

    python3 bias_bounds.py

Bias 1, exchange-hosted anchors. ASSUMED sensitivity: every round-trip time is raised by the same offset delta, which is
swept, not measured. Bias 2, vantage-limited evidence. CONDITIONAL scenarios: untested pairs (within-budget rule) are
counted as passing. Neither is an estimate.

Reads  results/m4_pair_thresholds.csv, results/rev1/pair_testability_2dec.csv, latency_raw_free.csv
Writes results/rev1/bias_offset.csv, results/rev1/bias_untested_scenarios.csv, results/m7_harvest_windows.csv
"""
import datetime as dt
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
RES = HERE / "results"; OUT = RES / "rev1"
LAM = 200.0


def harvest_windows():
    """Exact UTC windows. 2 December ping: from the sample timestamps. 10/13/16 December: from the rule in
    reharvest.py (stop = 23:00 UTC of the day minus w hours; ping 3 windows of max(260, 240+20) s, traceroute
    4 windows of 900+90 s). Local times from the IANA tz database (zoneinfo)."""
    rows = []
    r = pd.read_csv(HERE / "latency_raw_free.csv")
    r["ts"] = pd.to_datetime(r.t, unit="s", utc=True)
    for h, g in r.groupby(r.ts.dt.floor("h")):
        rows.append(dict(day="2026-12-02", kind="ping (samples)", source="latency_raw_free.csv timestamps",
                         start_utc=g.ts.min().to_pydatetime(), stop_utc=g.ts.max().to_pydatetime(), n=len(g)))
    for day in ("2026-12-10", "2026-12-13", "2026-12-16"):
        end = dt.datetime.fromisoformat(day).replace(hour=23, tzinfo=dt.timezone.utc)
        for w in range(3):
            stop = end - dt.timedelta(hours=w)
            rows.append(dict(day=day, kind="ping (window)", source="reharvest.py rule", start_utc=stop - dt.timedelta(seconds=260),
                             stop_utc=stop, n=np.nan))
        for w in range(4):
            stop = end - dt.timedelta(hours=w)
            rows.append(dict(day=day, kind="traceroute (window)", source="reharvest.py rule",
                             start_utc=stop - dt.timedelta(seconds=990), stop_utc=stop, n=np.nan))
    W = pd.DataFrame(rows)
    for lab, z in (("Lagos", "Africa/Lagos"), ("Nairobi", "Africa/Nairobi"), ("Johannesburg", "Africa/Johannesburg"),
                   ("London_Lisbon", "Europe/London"), ("Amsterdam", "Europe/Amsterdam"), ("Dubai", "Asia/Dubai")):
        tz = ZoneInfo(z)
        W[f"local_{lab}"] = [f"{a.astimezone(tz):%H:%M}-{b.astimezone(tz):%H:%M}" for a, b in zip(W.start_utc, W.stop_utc)]
    W["start_utc"] = [f"{a:%Y-%m-%d %H:%M:%S}" for a in W.start_utc]
    W["stop_utc"] = [f"{b:%Y-%m-%d %H:%M:%S}" for b in W.stop_utc]
    return W


def main():
    P = pd.read_csv(RES / "m4_pair_thresholds.csv"); P = P[P.cc.isin(["NG", "KE", "ZA"])]
    assert len(P) == 50
    rows = [dict(delta_ms=d, latency_only=int((P.L_nu1 + d <= LAM).sum()), two_paths_opt=int((P.L_nu2_opt + d <= LAM).sum()),
                 two_paths_con=int((P.L_nu2_con + d <= LAM).sum())) for d in list(range(0, 61, 5)) + [100]]
    B = pd.DataFrame(rows); B.to_csv(OUT / "bias_offset.csv", index=False); print(B.to_string(index=False))
    print("largest offset at which any pair keeps two paths (ms): opt", round(LAM - P.L_nu2_opt.min(), 1), "con", round(LAM - P.L_nu2_con.min(), 1))
    E = pd.read_csv(OUT / "pair_testability_2dec.csv")
    inb = E.L_nu1 <= LAM; unt = inb & ~(E.L_ev2 <= LAM); rows = []
    for lab, m in (("fail (as reported)", unt & False), ("pass, all pairs", unt), ("pass, outside Nigeria only", unt & (E.cc != "NG"))):
        rows.append(dict(untested_pairs=lab, untested=int(unt.sum()), counted_as_passing=int(m.sum()),
                         two_paths_opt=int(((E.L_nu2_opt <= LAM) | m).sum()), two_paths_con=int(((E.L_nu2_con <= LAM) | m).sum())))
    U = pd.DataFrame(rows); U.to_csv(OUT / "bias_untested_scenarios.csv", index=False); print(U.to_string(index=False))
    harvest_windows().to_csv(RES / "m7_harvest_windows.csv", index=False)


if __name__ == "__main__":
    main()

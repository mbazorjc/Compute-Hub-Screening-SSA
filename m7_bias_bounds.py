"""m7_bias_bounds.py  (finding M7: direction and size of the two sampling biases)

Bounds how far each sampling bias can move (a) the latency-resilience frontier and (b) the cost-of-requirement
headline, using the siting model's own structure. hub_milp.py is NOT modified or re-run: its per-node supply
costs are read from a cost file, and its eligibility rule is re-implemented here and checked against
results/vcl_cost.csv before anything else is written.

    cd /tmp && python3 -I /path/to/m7_bias_bounds.py [--costs results/hub_site_costs.csv] [--lambda 200] [--dmax 500]
                                                     [--thresholds results/m4_pair_thresholds.csv]
                                                     [--reach results/physical_vs_logical.csv]
    The check against results/vcl_cost.csv runs only with the default cost and threshold files.

Model structure used (hub_milp.py, vcl_table):
    node c eligible at (Lambda, requirement, d_max)  <=>  min_g L_req(c,g) <= Lambda  and  clusters_{d_max}km(c) >= 1
    Z*_req = min over eligible c of Z_c          (one hub, sites independent)
    headline H = Z*_two_paths - Z*_one_path       (48.66 M USD/yr at 200 ms, nu_opt, 500 km, grid import)

Bias 1, exchange-hosted anchors (latency favourable). ASSUMED sensitivity: a facility that buys transit instead of
sitting at the exchange sees every round-trip time raised by the same offset delta >= 0. Every threshold L_* of every
pair is raised by delta. delta is swept; it is not measured.

Bias 2, vantage-limited evidence (diversity a lower bound). DERIVED bounds: an "untested" pair (meets the budget,
fewer than two evidenced attachments; same definition as fig_m4_frontier.py) is treated as failing (as hub_milp.py
does) or as passing at its one-path threshold, for all nodes or for subsets.

Reads:  results/m4_pair_thresholds.csv, results/physical_vs_logical.csv, <costs>, results/vcl_cost.csv,
        latency_raw_free.csv (sample timestamps of the 2 December ping windows), reharvest.py window rule
Writes: results/m7_latency_offset.csv, results/m7_untested_bounds.csv, results/m7_lambda_band.csv,
        results/m7_bias_direction.csv, results/m7_harvest_windows.csv
"""
import argparse
import datetime as dt
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
RES = HERE / "results"
REQ = {"one": "L_nu1", "two_opt": "L_nu2_opt", "two_con": "L_nu2_con"}
DMAX = (25, 50, 100, 250, 500, 750, 1000)


def load(costs, thr, reach):
    P = pd.read_csv(thr)
    R = pd.read_csv(reach).set_index("city")
    S = pd.read_csv(costs)
    Z = {case: g.set_index("city").cost_musd_yr.to_dict() for case, g in S.groupby("case")}
    return P, R, Z


def thresholds(P, delta=0.0, untested="fail", lam=None):
    """Per-node thresholds (min over gateways) after the offset delta and the untested rule.
    untested: 'fail' | 'pass_all' | 'pass_non_NG' | 'pass_multi_vantage' | 'pass_multi_vantage_non_NG'."""
    Q = P.copy()
    for c in REQ.values():
        Q[c] = Q[c] + delta
    if untested != "fail":
        m = Q.n_evidenced < 2                                   # untested once the budget is met (fig_m4_frontier.py)
        if "non_NG" in untested:
            m &= Q.cc != "NG"
        if "multi_vantage" in untested:
            m &= Q.city.map(P.groupby("city").n_vantage.max()) >= 2
        for c in ("L_nu2_opt", "L_nu2_con"):
            Q.loc[m, c] = np.minimum(Q.loc[m, c], Q.loc[m, "L_nu1"])
    return Q, Q.groupby("city")[list(REQ.values())].min()


def zstar(T, R, Z, col, lam, d):
    el = [c for c in Z if c in T.index and T.loc[c, col] <= lam and R.loc[c, f"clusters_{d}km"] >= 1]
    if not el:
        return np.inf, "none eligible", ""
    z = min(Z[c] for c in el)
    best = sorted(c for c in el if Z[c] == z)
    return z, "; ".join(best), "; ".join(sorted(el))


def frontier(Q, lam):
    """Study-country frontier counts at budget lam (of 50 pairs)."""
    return dict(latency_only=int((Q.L_nu1 <= lam).sum()), two_opt=int((Q.L_nu2_opt <= lam).sum()),
                two_con=int((Q.L_nu2_con <= lam).sum()),
                untested=int(((Q.L_nu1 <= lam) & (Q.n_evidenced < 2)).sum()))


def headline(P, R, Z, case, est, lam, d, delta=0.0, untested="fail"):
    Q, T = thresholds(P, delta, untested)
    z1, b1, _ = zstar(T, R, Z[case], "L_nu1", lam, d)
    z2, b2, e2 = zstar(T, R, Z[case], REQ[est], lam, d)
    return dict(z_one=z1, best_one=b1, z_two=z2, best_two=b2, eligible_two=e2, headline=z2 - z1), Q


def check_against_vcl(P, R, Z):
    V = pd.read_csv(RES / "vcl_cost.csv")
    n = 0
    for (lam, req, d, case), g in V.groupby(["lambda_ms", "requirement", "d_max_km", "case"]):
        T = thresholds(P)[1]
        z, _, _ = zstar(T, R, Z[case], req, lam, d)
        assert abs(z - g.z_star_musd.iloc[0]) < 1e-9, (lam, req, d, case, z, g.z_star_musd.iloc[0])
        n += 1
    return n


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
    a = argparse.ArgumentParser()
    a.add_argument("--costs", default=str(RES / "hub_site_costs.csv"))
    a.add_argument("--lambda", dest="lam", type=float, default=200.0)
    a.add_argument("--dmax", type=int, default=500)
    a.add_argument("--thresholds", default=str(RES / "m4_pair_thresholds.csv"))
    a.add_argument("--reach", default=str(RES / "physical_vs_logical.csv"))
    A = a.parse_args()
    P, R, Z = load(A.costs, A.thresholds, A.reach)
    default_costs = (Path(A.costs).resolve() == (RES / "hub_site_costs.csv").resolve()
                     and Path(A.thresholds).resolve() == (RES / "m4_pair_thresholds.csv").resolve())
    if default_costs:
        print("eligibility rule reproduces vcl_cost.csv z_star in", check_against_vcl(P, R, Z), "cases")
    tag = "" if default_costs else "_" + (Path(A.costs).stem.replace("hub_site_costs", "").strip("_") or "alt")
    lam, d = A.lam, A.dmax

    # Bias 1: uniform latency offset (ASSUMED sensitivity)
    rows = []
    for delta in list(range(0, 61, 5)) + [100]:
        for case in Z:
            for est in ("two_opt", "two_con"):
                h, Q = headline(P, R, Z, case, est, lam, d, delta)
                rows.append(dict(delta_ms=delta, case=case, estimator=est, lambda_ms=lam, d_max_km=d, **h,
                                 **{f"frontier_{k}": v for k, v in frontier(Q, lam).items()}))
    LO = pd.DataFrame(rows)
    LO.to_csv(RES / f"m7_latency_offset{tag}.csv", index=False)
    # break-even offsets: the largest delta at which each node still qualifies at lam
    T0 = thresholds(P)[1]
    be = (lam - T0[["L_nu1", "L_nu2_opt", "L_nu2_con"]]).clip(lower=-np.inf)
    be = be[[R.loc[c, f"clusters_{d}km"] >= 1 for c in be.index]].round(2)
    print("\nlargest offset (ms) at which a node in reach still qualifies at", lam, "ms:\n", be.to_string())

    # Bias 2: untested treated as unknown (DERIVED bounds)
    rows = []
    for unt in ("fail", "pass_all", "pass_non_NG", "pass_multi_vantage", "pass_multi_vantage_non_NG"):
        for dd in DMAX:
            for case in Z:
                for est in ("two_opt", "two_con"):
                    h, Q = headline(P, R, Z, case, est, lam, dd, 0.0, unt)
                    f = frontier(Q, lam)
                    rows.append(dict(untested=unt, d_max_km=dd, case=case, estimator=est, lambda_ms=lam, **h,
                                     frontier_two=f["two_opt" if est == "two_opt" else "two_con"]))
    UB = pd.DataFrame(rows)
    UB.to_csv(RES / f"m7_untested_bounds{tag}.csv", index=False)

    # Lambda band in which the headline is non-zero, as a function of delta
    # The headline is piecewise constant in Lambda and changes only at a threshold (eligibility uses <=), so it is
    # evaluated exactly at every breakpoint threshold + delta within [50, 800] ms.
    brk = np.unique(np.concatenate([P[c].values for c in REQ.values()]))
    brk = brk[np.isfinite(brk)]
    rows = []
    for delta in (0, 10, 20, 30, 40, 50):
        grid = np.unique(np.concatenate([[50.0, 800.0], brk + delta]))
        grid = grid[(grid >= 50) & (grid <= 800)]
        for case in Z:
            for est in ("two_opt", "two_con"):
                v = np.array([headline(P, R, Z, case, est, L, d, delta)[0]["headline"] for L in grid])
                fin = np.isfinite(v)
                pos = fin & (v > 1e-9)
                lo = grid[pos].min() if pos.any() else np.nan
                after = grid[(grid > lo) & ~pos & fin] if pos.any() else []
                rows.append(dict(delta_ms=delta, case=case, estimator=est, d_max_km=d,
                                 first_feasible_lambda=grid[fin].min() if fin.any() else np.nan,
                                 band_lo_incl=lo, band_hi_excl=after.min() if len(after) else np.nan,
                                 band_note="" if len(after) else "headline positive up to 800 ms",
                                 headline_max=v[pos].max() if pos.any() else 0.0,
                                 headline_min_in_band=v[pos].min() if pos.any() else 0.0))
    LB = pd.DataFrame(rows)
    LB.to_csv(RES / f"m7_lambda_band{tag}.csv", index=False)

    # Summary: bias-direction table
    g = lambda D, **k: D[np.logical_and.reduce([D[a] == b for a, b in k.items()])].iloc[0]
    base = g(LO, delta_ms=0, case="grid", estimator="two_opt")
    s = []
    for delta in (10, 20, 30, 40, 50, 55):
        r = g(LO, delta_ms=delta, case="grid", estimator="two_opt"); rc = g(LO, delta_ms=delta, case="grid", estimator="two_con")
        s.append(dict(bias="exchange-hosted anchors", scenario=f"delta={delta} ms (ASSUMED)", status="ASSUMED input, DERIVED output",
                      latency_only=r.frontier_latency_only, two_opt=r.frontier_two_opt, two_con=r.frontier_two_con,
                      headline_opt_musd=r.headline, headline_con_musd=rc.headline,
                      best_two=r.best_two))
    for unt in ("pass_non_NG", "pass_all"):
        r = g(UB, untested=unt, d_max_km=d, case="grid", estimator="two_opt"); rc = g(UB, untested=unt, d_max_km=d, case="grid", estimator="two_con")
        s.append(dict(bias="vantage-limited evidence", scenario=f"untested={unt}", status="DERIVED",
                      latency_only=base.frontier_latency_only, two_opt=r.frontier_two, two_con=rc.frontier_two,
                      headline_opt_musd=r.headline, headline_con_musd=rc.headline, best_two=r.best_two))
    s.insert(0, dict(bias="none", scenario="base (as published)", status="DERIVED", latency_only=base.frontier_latency_only,
                     two_opt=base.frontier_two_opt, two_con=base.frontier_two_con, headline_opt_musd=base.headline,
                     headline_con_musd=g(LO, delta_ms=0, case="grid", estimator="two_con").headline, best_two=base.best_two))
    BD = pd.DataFrame(s)
    BD.to_csv(RES / f"m7_bias_direction{tag}.csv", index=False)
    print("\n", BD.round(2).to_string(index=False))

    W = harvest_windows()
    W.to_csv(RES / "m7_harvest_windows.csv", index=False)
    print("\n", W.drop(columns="source").to_string(index=False))


if __name__ == "__main__":
    main()

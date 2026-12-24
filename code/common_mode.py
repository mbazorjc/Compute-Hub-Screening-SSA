"""common_mode.py -- cable and landing common-mode exposure of the measured nodes (manuscript v9, Section 5).

Offline, read-only on its inputs. Writes three new tables and changes no existing file:

    python3 common_mode.py [data_folder]

  results/common_mode_clusters.csv   systems per landing cluster, and whether 2Africa is among them
  results/common_mode_by_node.csv    per node and reach d_max: reachable clusters, systems, 2Africa exposure
  results/common_mode_summary.csv    per d_max: nodes, qualified pairs (Lambda = 200 ms) and built MW exposed

What each quantity is:
  * systems per cluster      DERIVED from the TeleGeography layer (topology only), as in landing_clusters.csv.
                             The layer carries no service status: planned systems are counted.
  * reachable clusters       ASSUMED reach rule of connectivity_analysis.py: great-circle distance from the
                             node centroid (mean of its live anchors) to the nearest landing of a domestic
                             cluster <= d_max. Reproduced here and checked against physical_vs_logical.csv.
  * 2Africa at every cluster DERIVED: a failure of that one system removes a system from every cluster the node
                             is assumed to reach (common-mode exposure).
  * 2Africa sole system      DERIVED: 2Africa is the only system at the node's reachable clusters.
  * single cluster           DERIVED: the node is assumed to reach one cluster, so one landing outage is common
                             to all its paths.
  * cable-level nu           No traceroute reveals which cable carried a path, so no two paths of a node can be
                             shown to use different cables. The demonstrable number of cable-disjoint paths is
                             therefore 1 for every node with a reachable cluster. This is a statement about the
                             evidence, not about the network.
Qualified pairs are read from results/m4_pair_thresholds.csv (Lambda = 200 ms) and capacity from node_it_mw.csv.
"""
import sys
from pathlib import Path
import numpy as np, pandas as pd

HERE = Path(__file__).resolve().parent
DATA = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE
RES = DATA / "results"
FIX = {"Abuja, Nigeria": "Abuja", "Kano, Nigeria": "Kano",
       "Johannesburg, South Africa": "Johannesburg", "Ebene, Mauritius": "Ebene"}
D_MAX = [25, 50, 100, 250, 500, 750, 1000]
STUDY = ("NG", "KE", "ZA")
LAMBDA = 200
SYS = "2Africa"


def hav(lo1, la1, lo2, la2):
    lo1, la1, lo2, la2 = map(np.radians, (lo1, la1, lo2, la2))
    a = np.sin((la2 - la1) / 2) ** 2 + np.cos(la1) * np.cos(la2) * np.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371.0 * np.arcsin(np.sqrt(a))


A = pd.read_csv(DATA / "anchors_all.csv"); A = A[A.live.astype(str).str.lower() == "true"].copy()
A["city"] = A.city.replace(FIX)
LS = pd.read_csv(RES / "landings_study.csv")
LC = pd.read_csv(RES / "landing_clusters.csv")
PL = pd.read_csv(RES / "physical_vs_logical.csv").set_index("city")
PT = pd.read_csv(RES / "m4_pair_thresholds.csv")
MW = pd.read_csv(DATA / "node_it_mw.csv").set_index("city")

systems = {cl: set(s.split("; ")) for cl, s in zip(LC.cluster, LC.cables)}
cc_of_cluster = dict(zip(LC.cluster, LC.cc))
nodes = [c for c in PL.index if PL.loc[c, "cc"] in STUDY]
ctr = A.groupby("city")[["lon", "lat"]].mean()
cc_of = PL.cc.to_dict()

dist = {(c, cl): hav(ctr.lon[c], ctr.lat[c], s.lon.values, s.lat.values).min()
        for c in nodes for cl, s in LS.groupby("cluster")}


def reach(c, d):
    return sorted(cl for cl in systems if cc_of_cluster[cl] == cc_of[c] and dist[c, cl] <= d)


# check: the reach rule reproduces the cluster counts in physical_vs_logical.csv exactly
for d in D_MAX:
    for c in nodes:
        assert len(reach(c, d)) == int(PL.loc[c, f"clusters_{d}km"]), (c, d)

# ---------------------------------------------------------------- clusters
CL = LC[["cc", "cluster", "n_cables", "cables"]].copy()
CL["has_2africa"] = CL.cluster.map(lambda cl: SYS in systems[cl])
CL["only_2africa"] = CL.cluster.map(lambda cl: systems[cl] == {SYS})
CL["systems_other_than_2africa"] = CL.cluster.map(lambda cl: len(systems[cl] - {SYS}))
CL.to_csv(RES / "common_mode_clusters.csv", index=False)

# ---------------------------------------------------------------- nodes x reach
thr = PT[PT.cc.isin(STUDY)].copy()
pairs = {c: dict(nu1=int((g.L_nu1 <= LAMBDA).sum()), nu2_opt=int((g.L_nu2_opt <= LAMBDA).sum()),
                 nu2_con=int((g.L_nu2_con <= LAMBDA).sum())) for c, g in thr.groupby("city")}
rows = []
for d in D_MAX:
    for c in nodes:
        R = reach(c, d)
        U = set().union(*(systems[cl] for cl in R)) if R else set()
        common = set.intersection(*(systems[cl] for cl in R)) if R else set()
        mw = MW.it_mw.get(c, np.nan)
        rows.append(dict(
            d_max_km=d, city=c, cc=cc_of[c], n_clusters=len(R), clusters="; ".join(R), n_systems=len(U),
            systems_at_every_cluster="; ".join(sorted(common)),
            twoafrica_at_every_cluster=bool(R) and SYS in common,
            twoafrica_sole_system=bool(R) and U == {SYS},
            single_cluster=len(R) == 1,
            cable_nu_demonstrable=1 if R else 0,
            pairs_nu1=pairs[c]["nu1"], pairs_nu2_opt=pairs[c]["nu2_opt"], pairs_nu2_con=pairs[c]["nu2_con"],
            it_mw=mw, it_mw_low=MW.it_mw_low.get(c, np.nan), it_mw_high=MW.it_mw_high.get(c, np.nan)))
N = pd.DataFrame(rows)
N.to_csv(RES / "common_mode_by_node.csv", index=False)

# ---------------------------------------------------------------- summary per reach
S = []
for d, g in N.groupby("d_max_km"):
    r = g[g.n_clusters > 0]
    def tot(mask, col): return float(r.loc[mask, col].fillna(0).sum())
    for label, mask in (("reaching a cluster", r.n_clusters > 0), ("2Africa at every reachable cluster", r.twoafrica_at_every_cluster),
                        ("2Africa the only system", r.twoafrica_sole_system), ("one reachable cluster", r.single_cluster)):
        S.append(dict(d_max_km=d, group=label, nodes=int(mask.sum()), node_names="; ".join(r.loc[mask, "city"]),
                      pairs_nu1_200ms=int(tot(mask, "pairs_nu1")), pairs_nu2_opt_200ms=int(tot(mask, "pairs_nu2_opt")),
                      pairs_nu2_con_200ms=int(tot(mask, "pairs_nu2_con")),
                      it_mw=round(tot(mask, "it_mw"), 3), it_mw_low=round(tot(mask, "it_mw_low"), 3), it_mw_high=round(tot(mask, "it_mw_high"), 3)))
SM = pd.DataFrame(S)
SM.to_csv(RES / "common_mode_summary.csv", index=False)

if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 60)
    print(CL.drop(columns="cables").to_string(index=False), "\n")
    print(SM.to_string(index=False))
    print("\nTotals at Lambda = 200 ms: pairs nu1", sum(v["nu1"] for v in pairs.values()),
          "| nu2_opt", sum(v["nu2_opt"] for v in pairs.values()), "| nu2_con", sum(v["nu2_con"] for v in pairs.values()),
          "| built MW", round(MW.it_mw.sum(), 1))

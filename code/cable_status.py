"""cable_status.py -- landing clusters with planned systems removed (paper: cable topology).

Reads results/landing_clusters.csv (topology) and results/rev1/ext_cable_status.csv (TeleGeography system records).
Writes results/rev1/cable_clusters_active.csv
"""
from pathlib import Path
import pandas as pd

RES = Path(__file__).resolve().parent / "results"
C = pd.read_csv(RES / "landing_clusters.csv")
S = pd.read_csv(RES / "rev1" / "ext_cable_status.csv").set_index("cable").is_planned
rows = []
for r in C.itertuples():
    names = [x.strip() for x in r.cables.split(";")]
    assert all(n in S.index for n in names), names
    act = [n for n in names if not S[n]]
    rows.append(dict(cc=r.cc, cluster=r.cluster, n_cables=len(names), n_active=len(act), active_has_2africa="2Africa" in act,
                     active_only_2africa=act == ["2Africa"], planned=str([n for n in names if S[n]])))
D = pd.DataFrame(rows); D.to_csv(RES / "rev1" / "cable_clusters_active.csv", index=False)
print(D.to_string(index=False)); print("planned systems:", int(S.sum()), "of", len(S), "| 2Africa at", int(D.active_has_2africa.sum()), "of", len(D), "clusters")

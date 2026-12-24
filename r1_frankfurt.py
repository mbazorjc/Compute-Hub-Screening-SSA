"""Revision 1: recount Frankfurt/Paris/Madrid (AS12008) paths after PeeringDB identified 80.81.193.47 as a DE-CIX Frankfurt member port."""
import sys, itertools
from pathlib import Path
import pandas as pd, numpy as np
ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent
RH, OUT = ROOT/"results"/"reharvest", ROOT/"results"/"rev1"
REG = {"LINX-PEER-LON1": "GB", "LINX-PEER-LON2": "GB", "LONAP-PEERING": "GB", "NL-AMSIX-PEERINGLAN1": "NL", "NL-ix": "NL",
       "Frys-IX-PEERINGLAN-IPV4": "NL", "NL-OPEN-PEERING": "NL", "DE-CIX-LIS-IXP-IPv4": "PT", "PTSERVIDOR-AT-GIGAPIX-1": "PT",
       "DE-CIX-FRA-IXP": "DE", "DE-CIX-MAD-IXP-IPV4": "ES"}
FIX = {"Abuja, Nigeria": "Abuja", "Kano, Nigeria": "Kano", "Johannesburg, South Africa": "Johannesburg", "Ebene, Mauritius": "Ebene"}
def packing(sets):
    V = sorted(set(sets), key=sorted)
    for k in range(len(V), 0, -1):
        for c in itertools.combinations(V, k):
            if all(not (a & b) for a, b in itertools.combinations(c, 2)):
                return k
    return 0
TL = pd.read_csv(RH/"trace_hops.csv"); TL["city"] = TL.city.replace(FIX)
K = pd.read_csv(RH/"hop_names.csv").drop_duplicates("ip")
TL = TL.merge(K, on="ip", how="left"); TL["netname"] = TL.netname.fillna("").astype(str).str.strip()
TL.loc[TL.ip == "80.81.193.47", "netname"] = "DE-CIX-FRA-IXP"   # PeeringDB netixlan: AS16552 @ DE-CIX Frankfurt (accessed 23 Dec 2026)
TL = TL[TL.cc.isin(["NG", "KE", "ZA"]) & TL.gw.isin(["DE_Frankfurt", "FR_Paris", "ES_Madrid"])]
G = pd.read_csv(RH/"ping_raw.csv"); G["city"] = G.city.replace(FIX)
tau = G.groupby(["day", "city", "gw", "probe"]).rtt.min()
rows = []
for (d, c, g), s in TL.groupby(["day", "city", "gw"]):
    dest = {"DE_Frankfurt": "DE", "FR_Paris": "FR", "ES_Madrid": "ES"}[g]
    sets = []
    for p, sp in s.groupby("probe"):
        e = sp[sp.netname.isin(REG)]
        if e.empty or tau.get((d, c, g, p), np.inf) > 200: continue
        sets.append(frozenset(e.netname.map(REG)) - {dest})
    best = tau.loc[d, c, g].min() if (d, c, g) in tau.groupby(level=[0,1,2]).min().index else np.nan
    o = packing(sets) if sets else 0
    cn = max(1, packing([x for x in sets if x])) if sets else 0
    rows.append(dict(day=d, city=c, gw=g, best_ms=round(float(best), 1), evidenced_within_budget=len(sets),
                     testable=len(sets) >= 2, nu_opt=o, nu_con=cn,
                     sets=";".join(sorted("+".join(sorted(x)) or "dest-only" for x in sets))))
R = pd.DataFrame(rows); R.to_csv(OUT/"frankfurt_recount.csv", index=False)
print(R[R.testable].to_string(index=False)); print("testable pair-days:", int(R.testable.sum()), "opt passes:", int((R.nu_opt>=2).sum()), "con passes:", int((R.nu_con>=2).sum()))

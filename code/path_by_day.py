"""path_by_day.py -- path diversity per day for the repeat harvests, from the stored hop names (offline part of
"reharvest.py paths", which also looks up unnamed addresses online). Writes results/reharvest/nu_by_day.csv."""
import pandas as pd
import reharvest as H

T = pd.read_csv(H.OUT / "trace_hops.csv"); T["city"] = T.city.replace(H.FIX); T = T[(T.rtt < 1000) | T.rtt.isna()]
K = pd.concat([pd.read_csv(H.OUT / "hop_names.csv"), pd.read_csv(H.HERE / "trace_hops_full_annotated.csv")[["ip", "netname", "descr"]]]).drop_duplicates("ip")
print(T.ip.nunique(), "hop addresses,", len(set(T.ip) - set(K.ip)), "without a registered name")
T = T.merge(K, on="ip", how="left"); T["netname"] = T.netname.fillna("").astype(str).str.strip()
E = T[T.netname.isin(H.REG)].copy(); E["x"] = E.netname.map(H.REG); rows = []
for (d, c, g), s in E.groupby(["day", "city", "gw"]):
    dest = g.split("_")[0]; I = [frozenset(q.x) - {dest} for _, q in s.groupby("probe")]
    rows.append(dict(day=d, city=c, gw=g, n_evidenced=len(I), nu_opt=H.packing(I), nu_con=max(1, H.packing([i for i in I if i]))))
pd.DataFrame(rows).to_csv(H.OUT / "nu_by_day.csv", index=False)

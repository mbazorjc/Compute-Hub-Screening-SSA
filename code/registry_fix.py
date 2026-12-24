# registry_fix.py — offline. python3 registry_fix.py
import warnings, pandas as pd, numpy as np
warnings.filterwarnings("ignore")

CITY_FIX = {"Abuja, Nigeria":"Abuja", "Kano, Nigeria":"Kano",
            "Johannesburg, South Africa":"Johannesburg", "Ebene, Mauritius":"Ebene"}

# Curated registry: exact whois netname -> (exchange operator, country, region)
# Metro is deliberately NOT assigned: facility geolocation is unverified for
# NL-ix / Frys-IX / OpenPeering, so only operator- and country-level counts are reported.
REG = {
 "LINX-PEER-LON1":         ("LINX",             "GB", "EU"),
 "LINX-PEER-LON2":         ("LINX",             "GB", "EU"),   # same operator as LON1
 "LONAP-PEERING":          ("LONAP",            "GB", "EU"),
 "NL-AMSIX-PEERINGLAN1":   ("AMS-IX",           "NL", "EU"),
 "NL-ix":                  ("NL-ix",            "NL", "EU"),
 "Frys-IX-PEERINGLAN-IPV4":("Frys-IX",          "NL", "EU"),
 "NL-OPEN-PEERING":        ("OpenPeering",      "NL", "EU"),
 "DE-CIX-LIS-IXP-IPv4":    ("DE-CIX Lisbon",    "PT", "EU"),
 "PTSERVIDOR-AT-GIGAPIX-1":("GigaPix",          "PT", "EU"),   # Abuja was misclassified
 "DE-CIX-FRA-IXP":         ("DE-CIX Frankfurt", "DE", "EU"),
 "DE-CIX-MAD-IXP-IPV4":    ("DE-CIX Madrid",    "ES", "EU"),   # was mapped to Frankfurt
 "KIXP-NBO-MGMNT":         ("KIXP",             "KE", "AF"),
 "IXPN-MGMT-KANO":         ("IXPN",             "NG", "AF"),   # netname says KANO, probe is Lagos
 "NMBIX-MGMT":             ("NMBIX",            "ZA", "AF"),
 "Ghana-IX-mgmnt":         ("GIX",              "GH", "AF"),
 "TIXP-mgmnt":             ("TIXP",             "TZ", "AF"),
 "TISPA-AIXP-MNGNT":       ("AIXP",             "TZ", "AF"),
 "AIXP-NET":               ("AIXP",             "TZ", "AF"),
 "MIXP-mgmnt":             ("MIXP",             "MU", "AF"),
 "MIXP":                   ("MIXP",             "MU", "AF"),
 "UIXP-Mgmt":              ("UIXP",             "UG", "AF"),
}

T = pd.read_csv("trace_hops_full_annotated.csv")
T["city"] = T.city.replace(CITY_FIX)
T["rtt"] = pd.to_numeric(T.rtt, errors="coerce")
T = T[(T.rtt < 1000) | T.rtt.isna()]                      # ICMP artefacts
IX = T[T.is_ixp.astype(str).str.lower() == "true"].copy()

# FAIL LOUD: any IXP netname not in the registry is reported, never silently dropped
IX["key"] = IX.netname.astype(str).str.strip()
unknown = sorted(set(IX.key) - set(REG))
if unknown:
    print("!! UNCURATED IXP NETNAMES — add to REG before citing results:")
    for u in unknown:
        ex = IX[IX.key == u][["city","gw","ip","descr"]].drop_duplicates().head(2)
        print(f"   {u}\n{ex.to_string(index=False)}")
IX = IX[IX.key.isin(REG)]
IX["exchange"] = IX.key.map(lambda k: REG[k][0])
IX["ixp_country"] = IX.key.map(lambda k: REG[k][1])
IX["region"] = IX.key.map(lambda k: REG[k][2])
IX.to_csv("ixp_hops_verified.csv", index=False)

EU = IX[IX.region == "EU"]
rows = []
for c, g in IX.groupby("city"):
    e = g[g.region == "EU"]
    nc = e.ixp_country.nunique()
    rows.append(dict(city=c, n_operators=e.exchange.nunique(), n_countries=nc,
                     countries=";".join(sorted(e.ixp_country.unique())),
                     exchanges=";".join(sorted(e.exchange.unique())),
                     af_exchanges=";".join(sorted(g[g.region=="AF"].exchange.unique())),
                     tier="Multi" if nc >= 2 else ("Single" if nc == 1 else "Transit-only")))
allc = sorted(set(T.city))
for c in allc:
    if c not in [r["city"] for r in rows]:
        rows.append(dict(city=c, n_operators=0, n_countries=0, countries="", exchanges="",
                         af_exchanges="", tier="Transit-only"))
R = pd.DataFrame(rows).sort_values(["n_countries","n_operators","city"],
                                   ascending=[False,False,True])
R.to_csv("hub_sets_verified.csv", index=False)
print("\n=== CORRECTED EUROPEAN INTERCONNECTION DIVERSITY ===")
print(R.to_string(index=False))

M = EU.groupby(["city","gw"]).ixp_country.agg(lambda s: ";".join(sorted(set(s)))).unstack("gw")
M.to_csv("hub_matrix.csv")
print("\n=== European landing-countries traversed, by city x gateway ===")
print(M.to_string())

print("\n=== ASSUMPTION-SENSITIVE NODES (re-run counterfactuals on these) ===")
print(R[R.tier != "Multi"][["city","tier","countries"]].to_string(index=False))

# optional: variance decomposition on normalised city labels
try:
    O = pd.read_csv("latency_obs_free.csv"); O["city"] = O.city.replace(CITY_FIX)
    y = O.rtt_min.values.astype(float); sst = ((y-y.mean())**2).sum()
    dm = lambda s: pd.get_dummies(s.astype(str), drop_first=True).values.astype(float)
    def fit(X):
        X = np.c_[np.ones(len(y)), X]
        b, *_ = np.linalg.lstsq(X, y, rcond=None)
        return 1-((y-X@b)**2).sum()/sst
    cell = O.gw.astype(str)+"|"+O.city.astype(str)
    print("\n=== VARIANCE DECOMPOSITION (normalised cities, n=%d) ===" % len(O))
    for lab, X in [("gateway", dm(O.gw)), ("city", dm(O.city)),
                   ("gateway+city", np.c_[dm(O.gw), dm(O.city)]),
                   ("gateway x city", dm(cell)),
                   ("cell + distance", np.c_[dm(cell), O.km.values.astype(float)]),
                   ("distance only", O.km.values.astype(float).reshape(-1,1))]:
        print(f"  {lab:18s} R2 = {fit(X):.4f}")
except FileNotFoundError:
    print("\n(latency_obs_free.csv absent — skipping variance decomposition)")
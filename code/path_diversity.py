# path_diversity.py — offline. python3 path_diversity.py
import warnings, itertools, pandas as pd
warnings.filterwarnings("ignore")
REG = {"LINX-PEER-LON1":("LINX","GB"),"LINX-PEER-LON2":("LINX","GB"),
 "LONAP-PEERING":("LONAP","GB"),"NL-AMSIX-PEERINGLAN1":("AMS-IX","NL"),
 "NL-ix":("NL-ix","NL"),"Frys-IX-PEERINGLAN-IPV4":("Frys-IX","NL"),
 "NL-OPEN-PEERING":("OpenPeering","NL"),"DE-CIX-LIS-IXP-IPv4":("DE-CIX Lisbon","PT"),
 "PTSERVIDOR-AT-GIGAPIX-1":("GigaPix","PT"),"DE-CIX-FRA-IXP":("DE-CIX Frankfurt","DE"),
 "DE-CIX-MAD-IXP-IPV4":("DE-CIX Madrid","ES")}
DEST = {"AE_Dubai":"AE","GB_Slough":"GB","NL_Amsterdam":"NL","PT_Lisbon":"PT","PT_Sines":"PT"}
CITY_FIX={"Abuja, Nigeria":"Abuja","Kano, Nigeria":"Kano",
          "Johannesburg, South Africa":"Johannesburg","Ebene, Mauritius":"Ebene"}

T=pd.read_csv("trace_hops_full_annotated.csv"); T["city"]=T.city.replace(CITY_FIX)
T["rtt"]=pd.to_numeric(T.rtt,errors="coerce"); T=T[(T.rtt<1000)|T.rtt.isna()]
T["key"]=T.netname.astype(str).str.strip()
E=T[T.key.isin(REG)].copy()
E["ctry"]=E.key.map(lambda k:REG[k][1]); E["op"]=E.key.map(lambda k:REG[k][0])

rows=[]
for (city,probe,gw),g in E.groupby(["city","probe","gw"]):
    g=g.sort_values("hop")
    chain=list(dict.fromkeys(g.ctry))              # ordered, deduped
    inter=[c for c in chain if c!=DEST[gw]]        # exclude destination country
    rows.append(dict(city=city,probe=probe,gw=gw,dest=DEST[gw],
                     chain=">".join(chain),intermediates=";".join(inter),
                     n_inter=len(inter),serial=len(inter)>1,
                     status="direct_or_opaque" if not inter else "via"))
P=pd.DataFrame(rows); P.to_csv("attachment_paths.csv",index=False)
print("attachment-paths:",len(P),"| serial multi-country:",int(P.serial.sum()))
print("\nSerial paths (dependent on >1 intermediate country):")
print(P[P.serial][["city","probe","gw","chain"]].to_string(index=False))

# max pairwise-disjoint attachment variants per (city, gateway)
out=[]
for (city,gw),g in P.groupby(["city","gw"]):
    variants=sorted({frozenset(s.split(";")) - {""} for s in g.intermediates})
    best=0
    for k in range(len(variants),0,-1):
        if any(all(not (a & b) for a,b in itertools.combinations(c,2))
               for c in itertools.combinations(variants,k)):
            best=k; break
    out.append(dict(city=city,gw=gw,n_attachments=g.probe.nunique(),
                    n_variants=len(variants),max_disjoint=best))
D=pd.DataFrame(out); D.to_csv("path_disjointness.csv",index=False)
print("\nMax pairwise-disjoint European paths per city x gateway:")
print(D.pivot_table(index="city",columns="gw",values="max_disjoint").to_string())
print("\nCity-level maximum over gateways (procurable N-1 capability):")
print(D.groupby("city").max_disjoint.max().sort_values(ascending=False).to_string())
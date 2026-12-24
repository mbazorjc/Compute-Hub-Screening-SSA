# ixp_discover.py — free. Annotate EVERY hop IP; classify by whois, not by assumption.
import json, time, urllib.request, ipaddress, warnings, pandas as pd
warnings.filterwarnings("ignore")
def get(u,t=25):
    r=urllib.request.Request(u,headers={"User-Agent":"hub-study/1.0"})
    return json.loads(urllib.request.urlopen(r,timeout=t).read().decode())

T=pd.read_csv("trace_hops_complete.csv")
T["rtt"]=pd.to_numeric(T.rtt,errors="coerce")
T=T[(T.rtt<1000)|T.rtt.isna()]                      # drop ICMP artefacts
uniq=sorted(set(T.ip.dropna().astype(str)))
print("unique hop IPs:",len(uniq))
cache={}
for i,ip in enumerate(uniq):
    net=desc=cc=""
    try:
        d=get(f"https://stat.ripe.net/data/whois/data.json?resource={ip}")
        for rec in d["data"].get("records",[]):
            for e in rec:
                k,v=e.get("key"),str(e.get("value",""))
                if k=="netname" and not net: net=v
                elif k=="descr" and not desc: desc=v
                elif k=="country" and not cc: cc=v
    except Exception: pass
    cache[ip]=(net,desc,cc)
    if (i+1)%40==0: print(" ",i+1,"done")
    time.sleep(0.35)

T["netname"]=T.ip.map(lambda x:cache.get(str(x),("","",""))[0])
T["descr"]  =T.ip.map(lambda x:cache.get(str(x),("","",""))[1])
T["hop_cc"] =T.ip.map(lambda x:cache.get(str(x),("","",""))[2])
blob=(T.netname+" "+T.descr).str.upper()
T["is_ixp"]=blob.str.contains(r"IXP|IX-|-IX|PEERING|PEER-LAN|LINX|AMSIX|DECIX|DE-CIX|FRANCE-IX|ESPANIX|MIX-|NETNOD|SWISSIX|BCIX|INEX",regex=True,na=False)
T["private"]=T.ip.map(lambda x: ipaddress.ip_address(str(x)).is_private if str(x).count(".")==3 else False)
IX=T[T.is_ixp].copy()
# collapse peering LANs of the SAME exchange into ONE shared-risk group
def grp(r):
    s=(str(r.netname)+" "+str(r.descr)).upper()
    for k,v in [("LINX","London_LINX"),("AMSIX","Amsterdam_AMSIX"),("AMS-IX","Amsterdam_AMSIX"),
                ("DE-CIX-LIS","Lisbon_DECIX"),("DECIX-LIS","Lisbon_DECIX"),
                ("FRANCE-IX","Paris_FranceIX"),("ESPANIX","Madrid_ESPANIX"),
                ("DE-CIX","Frankfurt_DECIX"),("DECIX","Frankfurt_DECIX")]:
        if k in s: return v
    return f"{r.hop_cc}_{str(r.netname)[:18]}"
IX["hub"]=IX.apply(grp,axis=1)
T.to_csv("trace_hops_full_annotated.csv",index=False)
IX.to_csv("ixp_hops_verified.csv",index=False)
print("\n--- verified IXP hops (whois-derived) ---")
print(IX[["gw","cc","city","probe","hop","ip","netname","hub"]].drop_duplicates().to_string(index=False))
H=IX.groupby("city").hub.agg(lambda s:sorted(set(s)))
print("\n--- INDEPENDENT EUROPEAN HUBS PER CITY ---")
EU={"London_LINX","Amsterdam_AMSIX","Lisbon_DECIX","Frankfurt_DECIX","Paris_FranceIX","Madrid_ESPANIX"}
rows=[]
for c,v in H.items():
    eu=[x for x in v if x in EU]
    rows.append(dict(city=c,all_hubs=";".join(v),eu_hubs=";".join(eu),n_eu=len(eu)))
R=pd.DataFrame(rows); R.to_csv("hub_sets_verified.csv",index=False)
print(R.to_string(index=False))
print("\nTransit-only (no IXP hop at all):",sorted(set(T.city)-set(H.index)))
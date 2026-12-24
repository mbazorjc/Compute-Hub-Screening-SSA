# hub_complete.py — free, no key. Fixes cities, expands IXP table, harvests all gateways.
import json, time, math, ipaddress, urllib.request, warnings
import numpy as np, pandas as pd
warnings.filterwarnings("ignore")
def get(u,t=30):
    r=urllib.request.Request(u,headers={"User-Agent":"hub-study/1.0"})
    return json.loads(urllib.request.urlopen(r,timeout=t).read().decode())

CITY_FIX={"Abuja, Nigeria":"Abuja","Kano, Nigeria":"Kano",
          "Johannesburg, South Africa":"Johannesburg","Ebene, Mauritius":"Ebene"}
IXP={"195.66.224.0/23":"London_LINX","195.66.236.0/24":"London_LINX",   # SAME exchange
     "185.1.131.0/24":"Lisbon_DECIX","196.6.220.0/24":"Nairobi_KIXP",
     "196.49.32.0/24":"Lagos_IXPN","196.49.14.0/24":"Accra_GIX",
     "196.49.100.0/24":"Gqeberha_IX","196.49.9.0/24":"Mauritius_MIX",
     "196.49.5.0/24":"Dar_TIX","196.49.12.0/24":"Arusha_TIX",
     "196.223.0.0/16":"Africa_IX_space"}          # verify each before citing
NETS=[(ipaddress.ip_network(k),v) for k,v in IXP.items()]
def ixp(ip):
    try: a=ipaddress.ip_address(str(ip))
    except Exception: return ""
    for n,l in NETS:
        if a in n: return l
    return ""

GW={"PT_Sines":"204.27.68.152","AE_Dubai":"80.77.4.60","GB_Slough":"90.223.193.3",
    "PT_Lisbon":"185.32.189.249","NL_Amsterdam":"145.220.0.55"}
A=pd.read_csv("anchors_all.csv"); A=A[A.live.astype(str).str.lower()=="true"]
A["city"]=A.city.replace(CITY_FIX)
LOC={int(r.probe):(r.cc,r.city) for _,r in A[A.cc.isin(["NG","KE","ZA","GH","TZ","MU","MZ","UG"])].iterrows()}

rows=[]
for lab,ip in GW.items():                       # ALL five, not four
    d=get(f"https://atlas.ripe.net/api/v2/measurements/?target_ip={ip}&status=2"
          f"&type=traceroute&description__contains=Anchoring%20Mesh&page_size=2")
    if not d.get("results"): print("no mesh",lab); continue
    msm=d["results"][0]["id"]
    iv=get(f"https://atlas.ripe.net/api/v2/measurements/{msm}/").get("interval",900)
    now=int(time.time())
    for k in range(4):                          # FOUR windows, not one
        stop=now-k*3600; start=stop-iv-90
        try: res=get(f"https://atlas.ripe.net/api/v2/measurements/{msm}/results/"
                     f"?start={start}&stop={stop}&format=json")
        except Exception as e: print("skip",lab,k,type(e).__name__); continue
        for s in res:
            p=s.get("prb_id")
            if p not in LOC: continue
            for h in s.get("result",[]):
                ips=[x["from"] for x in h.get("result",[]) if x.get("from")]
                rt=[x["rtt"] for x in h.get("result",[]) if "rtt" in x]
                if ips: rows.append(dict(gw=lab,probe=p,cc=LOC[p][0],city=LOC[p][1],
                                         hop=h.get("hop"),ip=ips[0],
                                         rtt=min(rt) if rt else None,ixp=ixp(ips[0])))
        time.sleep(0.5)
    print(lab,"done")
T=pd.DataFrame(rows); T.to_csv("trace_hops_complete.csv",index=False)
EU=T[T.ixp.isin(["London_LINX","Lisbon_DECIX"])]
H=EU.groupby(["city","gw"]).ixp.agg(lambda s:";".join(sorted(set(s)))).unstack("gw")
print("\nEU hub per city x gateway:\n",H.to_string())
city_hubs=EU.groupby("city").ixp.agg(lambda s:sorted(set(s)))
print("\nINDEPENDENT EU HUBS PER CITY (LON1/LON2 merged):")
for c,v in city_hubs.items(): print(f"  {c:16s} {len(v)}  {v}")
print("\nCities with <2 hubs:",[c for c,v in city_hubs.items() if len(v)<2])
print("Cities with NO detection:",sorted(set(T.city)-set(city_hubs.index)))
pd.DataFrame([(c,";".join(v),len(v)) for c,v in city_hubs.items()],
             columns=["city","hubs","n_hubs"]).to_csv("hub_sets.csv",index=False)
# rise_analyse.py  — offline. python3 rise_analyse.py
import ipaddress, os, warnings, numpy as np, pandas as pd
warnings.filterwarnings("ignore")
L=[]
def log(*x):
    s=" ".join(str(v) for v in x); print(s); L.append(s)

IXP={"195.66.224.0/23":"LINX_London_LON1","195.66.236.0/24":"LINX_London_LON2",
     "185.1.131.0/24":"DE-CIX_Lisbon"}
NETS=[(ipaddress.ip_network(k),v) for k,v in IXP.items()]
def ixp_of(ip):
    try: a=ipaddress.ip_address(str(ip))
    except Exception: return ""
    for n,lab in NETS:
        if a in n: return lab
    return ""
def priv(ip):
    try: return ipaddress.ip_address(str(ip)).is_private
    except Exception: return False

# ---------- traceroutes ----------
if os.path.exists("trace_hops_annotated.csv"):
    T=pd.read_csv("trace_hops_annotated.csv")
    T["ixp"]=T.ip.map(ixp_of); T["private"]=T.ip.map(priv)
    T["artifact"]=pd.to_numeric(T.rtt_min,errors="coerce")>1000
    log("traceroute hop-rows:",len(T))
    log("IXP hops by PREFIX: %d   (old netname flag: %d)"%(
        (T.ixp!="").sum(), T.get("ixp_old",T.get("ixp",pd.Series(dtype=bool))).astype(str).str.lower().isin(["true"]).sum()))
    log("private/opaque hops: %.1f%%"%(100*T.private.mean()))
    log("ICMP artefacts >1000ms: %d"%T.artifact.sum())

    paths=T.groupby(["gw","probe","cc","city"])
    op=paths.agg(n_hops=("hop","size"), priv_frac=("private","mean"),
                 artefact=("artifact","any"), rtt_last=("rtt_min","max")).reset_index()
    hub=T[T.ixp!=""].groupby(["gw","probe","cc","city"]).ixp.agg(
        lambda s:";".join(sorted(set(s)))).reset_index().rename(columns={"ixp":"eu_hub"})
    P=op.merge(hub,on=["gw","probe","cc","city"],how="left")
    P["eu_hub"]=P.eu_hub.fillna("none_detected")
    P["opaque"]=P.priv_frac>0.5
    P.to_csv("path_summary.csv",index=False)
    log("\n--- European hub used, by origin city x destination gateway ---")
    log(P.pivot_table(index="city",columns="gw",values="eu_hub",
                      aggfunc=lambda s:";".join(sorted(set(s)))).to_string())
    log("\n--- path opacity (share private hops) by city ---")
    log(P.groupby("city").priv_frac.mean().round(3).to_string())
    log("\nopaque paths (>50%% private): %d / %d"%(P.opaque.sum(),len(P)))
    # first large RTT jump = intercontinental leg
    jumps=[]
    for (gw,pid,cc,city),g in paths:
        g=g.sort_values("hop"); r=pd.to_numeric(g.rtt_min,errors="coerce").values
        for i in range(1,len(r)):
            if np.isfinite(r[i]) and np.isfinite(r[i-1]) and r[i]-r[i-1]>50 and r[i]<1000:
                jumps.append(dict(gw=gw,probe=pid,cc=cc,city=city,hop=int(g.hop.iloc[i]),
                                  jump_ms=round(r[i]-r[i-1],1),ip=g.ip.iloc[i],
                                  ixp=ixp_of(g.ip.iloc[i])))
                break
    J=pd.DataFrame(jumps); J.to_csv("first_jump.csv",index=False)
    if len(J):
        log("\n--- first >50 ms jump (where the long-haul leg begins) ---")
        log(J.head(30).to_string(index=False))
else:
    log("trace_hops_annotated.csv missing")

# ---------- ping tensor ----------
if os.path.exists("latency_obs_free.csv"):
    O=pd.read_csv("latency_obs_free.csv")
else:
    R=pd.read_csv("latency_raw_free.csv")
    O=R.groupby(["gw","cc","city","probe"]).agg(
        n=("rtt","size"),rtt_min=("rtt","min"),
        rtt_p05=("rtt",lambda v:float(np.percentile(v,5))),
        rtt_med=("rtt","median"),km=("km","first")).reset_index()
O["rho"]=O.rtt_min/O.km/0.01
O.to_csv("latency_obs_free.csv",index=False)
log("\nping observations:",len(O))
y=O.rtt_min.values.astype(float); sst=((y-y.mean())**2).sum()
dm=lambda s: pd.get_dummies(s.astype(str),drop_first=True).values.astype(float)
def fit(X):
    X=np.c_[np.ones(len(y)),X]; b,*_=np.linalg.lstsq(X,y,rcond=None)
    return 1-((y-X@b)**2).sum()/sst
cell=O.gw.astype(str)+"|"+O.city.astype(str)
log("R2 gateway=%.3f  city=%.3f  gw+city=%.3f  cell=%.3f  cell+dist=%.3f  dist_only=%.3f"%(
    fit(dm(O.gw)),fit(dm(O.city)),fit(np.c_[dm(O.gw),dm(O.city)]),
    fit(dm(cell)),fit(np.c_[dm(cell),O.km.values]),fit(O.km.values.reshape(-1,1))))

# MODEL-READY TABLES
best=O.groupby(["cc","city","gw"]).agg(
    tau_best=("rtt_min","min"),tau_p05=("rtt_p05","min"),
    tau_worst=("rtt_min","max"),km=("km","first")).reset_index()
best["spread_ms"]=best.tau_worst-best.tau_best
best["rho_best"]=best.tau_best/best.km/0.01
best["hairpin_ms"]=best.tau_best-2*best.km/2e5*1000     # excess over physical minimum
best.to_csv("latency_tensor.csv",index=False)
log("\n--- MODEL TABLE: latency_tensor.csv (city x gateway) ---")
log(best.round(2).to_string(index=False))
piv=best.pivot_table(index="city",columns="gw",values="tau_best")
piv["gateway_penalty_ms"]=piv.max(axis=1)-piv.min(axis=1)
piv.to_csv("gateway_penalty.csv")
log("\n--- gateway-choice penalty (ms) ---")
log(piv["gateway_penalty_ms"].sort_values(ascending=False).round(1).to_string())
with open("REPORT2.txt","w") as f: f.write("\n".join(L))
log("\nWrote REPORT2.txt, path_summary.csv, first_jump.csv, latency_tensor.csv, gateway_penalty.csv")
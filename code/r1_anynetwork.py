"""Revision 1: frontier with the Dubai market indexed by destination network, under both testability rules.
original rule: a market is testable when some network has >=2 evidenced attachments (any latency);
within-budget rule: when some network has >=2 evidenced attachments each within the budget (consistent with Eq. qual).
Reuses the attachment loader of r1_analyses.py (executed up to its first analysis block)."""
import sys
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parent
src = open(ROOT / "r1_analyses.py").read().split("att, tau = load_attachments()")[0]
exec(compile(src, "r1_analyses_head", "exec"))
att, tau = load_attachments()
# 2 December: the four added Dubai networks were pinged (control) but not traced
D = pd.read_csv(ROOT / "dubai_asn_control.csv"); D["city"] = D.city.replace(FIX); D = D[D.dst_asn != "AS15412"]
D["gw"] = "AE_Dubai_" + D.dst_asn; D["day"] = "2026-12-02"
tau = pd.concat([tau, D.set_index(["day", "city", "gw", "probe"]).rtt_min])
DUB = ["AE_Dubai", "AE_Dubai_AS15802", "AE_Dubai_AS3491", "AE_Dubai_AS42473", "AE_Dubai_AS57187"]
P = pd.read_csv(RES / "m4_pair_thresholds.csv"); cc_of = P.drop_duplicates("city").set_index("city").cc.to_dict()
best = tau.groupby(level=[0, 1, 2]).min()
rows = []
for d in ["2026-12-02", "2026-12-10", "2026-12-13", "2026-12-16"]:
    cities = [c for c in cc_of if cc_of[c] in STUDY]
    for lam in (200, 250, 400):
        for mode in ("single", "indexed"):
            for rule in ("original", "within_budget"):
                n = dict(day=d, lam=lam, dubai=mode, rule=rule, latency=0, opt=0, con=0, untested=0)
                for c in cities:
                    for mk, nets in [("PT_Sines", ["PT_Sines"]), ("PT_Lisbon", ["PT_Lisbon"]), ("GB_Slough", ["GB_Slough"]),
                                     ("NL_Amsterdam", ["NL_Amsterdam"]), ("Dubai", DUB if mode == "indexed" else ["AE_Dubai"])]:
                        b = min([best.get((d, c, g), np.inf) for g in nets])
                        if b > lam: continue
                        n["latency"] += 1
                        o = cn = 0; testable = False
                        for g in nets:
                            A = [(t, x) for (d2, c2, g2, p), (t, x, _) in att.items() if (d2, c2, g2) == (d, c, g)]
                            inb = [x for t, x in A if t <= lam]
                            testable |= (len(A) >= 2) if rule == "original" else (len(inb) >= 2)
                            o = max(o, nu(inb, "opt")); cn = max(cn, nu(inb, "con"))
                        n["untested"] += int(not testable); n["opt"] += int(o >= 2); n["con"] += int(cn >= 2)
                rows.append(n)
R = pd.DataFrame(rows); R.to_csv(OUT / "frontier_dubai_indexed_both_rules.csv", index=False)
W = R.pivot_table(index=["day", "lam", "rule"], columns="dubai", values=["latency", "opt", "con", "untested"])
print(W.to_string())

d2 = R[(R.day == "2026-12-02") & (R.lam == 200) & (R.dubai == "indexed")].set_index("rule")
assert list(d2.loc[["original", "within_budget"], "untested"]) == [25, 27] and (d2.latency == 41).all()
print("2 Dec any-network untested: original 25, within-budget 27; latency 41")

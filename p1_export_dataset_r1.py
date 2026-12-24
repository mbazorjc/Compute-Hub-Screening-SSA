"""Revision 1 dataset: D1, D3-D11 as frozen; D2 regenerated (adds DE_Frankfurt); D12-D18 new. Writes dataset_r1/."""
import hashlib, shutil
from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parent; SRC = ROOT / "dataset"; OUT = ROOT / "dataset_r1"; R = ROOT / "results" / "rev1"
OUT.mkdir(exist_ok=True)
FIX = {"Abuja, Nigeria": "Abuja", "Kano, Nigeria": "Kano", "Johannesburg, South Africa": "Johannesburg", "Ebene, Mauritius": "Ebene"}
files = {}
for f in ["p1_latency_pairs.csv", "p1_dubai_network_control.csv", "p1_transit_paths.csv", "p1_path_diversity.csv",
          "p1_pair_thresholds.csv", "p1_transit_closure.csv", "p1_landing_clusters.csv", "p1_common_mode_by_node.csv",
          "p1_node_capacity.csv", "p1_node_screen.csv"]:
    shutil.copy(SRC / f, OUT / f)
# D2 regenerated from the repeat-harvest ping records, all 14 anchors
G = pd.read_csv(ROOT / "results" / "reharvest" / "ping_raw.csv"); G["city"] = G.city.replace(FIX)
d = G.groupby(["city", "gw", "day"]).rtt.min().reset_index()
S = d.groupby(["city", "gw"]).rtt.agg(n_days="count", tau_best_ms="min", mx="max").reset_index()
S["range_ms"] = (S.mx - S.tau_best_ms).round(2); S["range_pct"] = (100 * S.range_ms / S.tau_best_ms).round(2)
S["tau_best_ms"] = S.tau_best_ms.round(2)
S = S.drop(columns="mx").rename(columns={"city": "node", "gw": "gateway"})
old = pd.read_csv(SRC / "p1_latency_repeat.csv"); m = S.merge(old, on=["node", "gateway"], suffixes=("", "_v1"))
assert len(S) == 238 and len(m) == 221 and (abs(m.tau_best_ms - m.tau_best_ms_v1) < 0.011).all()
S["excluded_from_analysis"] = S.gateway.isin(["AE_Dubai_AS215024", "AE_Dubai_AS36236"])
S.to_csv(OUT / "p1_latency_repeat.csv", index=False)
E = R / "ext28"
shutil.copy(E / "temporal_city_gateway.csv", OUT / "p1_latency_28d.csv")                           # D12
src = pd.read_csv(E / "dubai_per_source.csv"); src.to_csv(OUT / "p1_network_contrast_by_source.csv", index=False)  # D13
shutil.copy(E / "network_vs_market_contrasts.csv", OUT / "p1_network_contrast_summary.csv")       # D13b
shutil.copy(E / "simultaneous_nu_per_pair.csv", OUT / "p1_simultaneous_diversity_28d.csv")        # D14
shutil.copy(R / "case_table_2dec.csv", OUT / "p1_case_table_2dec.csv")                            # D15
shutil.copy(R / "denominators.csv", OUT / "p1_denominators.csv")                                 # D16
shutil.copy(R / "label_validation.csv", OUT / "p1_exchange_label_validation.csv")                # D17
shutil.copy(R / "ext_cable_status.csv", OUT / "p1_cable_status.csv")                              # D18
for extra in ["frontier_dubai_indexed_both_rules.csv", "frontier_both_rules.csv", "frankfurt_recount.csv",
              "screen_vs_landing_rule.csv", "capacity_shares.csv", "nu_sensitivity_labels.csv", "persistent_pairs.csv",
              "matched_windows_repeat_days.csv", "ext_cooccurrence_2dec.csv", "ext_peeringdb_netixlan.csv"]:
    shutil.copy(R / extra, OUT / ("p1_r1_" + extra))
shutil.copy(E / "frontier_per_window.csv", OUT / "p1_r1_frontier_per_window_28d.csv")
rows = []
for f in sorted(OUT.glob("*.csv")):
    if f.name == "manifest.csv": continue
    rows.append(dict(file=f.name, rows=sum(1 for _ in open(f)) - 1, sha256=hashlib.sha256(f.read_bytes()).hexdigest()))
pd.DataFrame(rows).to_csv(OUT / "manifest.csv", index=False)
print(pd.DataFrame(rows)[["file", "rows"]].to_string(index=False))

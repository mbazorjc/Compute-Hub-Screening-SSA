"""export_dataset_r1.py -- assembles the released dataset D1-D18 in dataset_r1/ and writes its manifest.
D1 and D3-D11 come from p1_export_dataset.py; D2 is rebuilt from the repeat-harvest pings; D12-D18 are new."""
import hashlib, shutil
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent; SRC, OUT, R = ROOT / "dataset", ROOT / "dataset_r1", ROOT / "results" / "rev1"
OUT.mkdir(exist_ok=True); E = R / "ext28"
FIX = {"Abuja, Nigeria": "Abuja", "Kano, Nigeria": "Kano", "Johannesburg, South Africa": "Johannesburg", "Ebene, Mauritius": "Ebene"}
G = pd.read_csv(ROOT / "results" / "reharvest" / "ping_raw.csv"); G["city"] = G.city.replace(FIX)
d = G.groupby(["city", "gw", "day"]).rtt.min().reset_index()
S = d.groupby(["city", "gw"]).rtt.agg(n_days="count", tau_best_ms="min", mx="max").reset_index()
S["range_ms"] = (S.mx - S.tau_best_ms).round(2); S["range_pct"] = (100 * S.range_ms / S.tau_best_ms).round(2)
S["tau_best_ms"] = S.tau_best_ms.round(2); S = S.drop(columns="mx").rename(columns={"city": "node", "gw": "gateway"})
S["distant_dubai_anchor"] = S.gateway.isin(["AE_Dubai_AS215024", "AE_Dubai_AS36236"])
assert len(S) == 238
S.to_csv(OUT / "p1_latency_repeat.csv", index=False)
D = {"D1": (SRC / "p1_latency_pairs.csv", None), "D2": (OUT / "p1_latency_repeat.csv", None), "D3": (SRC / "p1_dubai_network_control.csv", None),
     "D4": (SRC / "p1_transit_paths.csv", None), "D5": (SRC / "p1_path_diversity.csv", None), "D6": (SRC / "p1_pair_thresholds.csv", None),
     "D7": (SRC / "p1_transit_closure.csv", None), "D8": (SRC / "p1_landing_clusters.csv", None), "D9": (SRC / "p1_common_mode_by_node.csv", None),
     "D10": (SRC / "p1_node_capacity.csv", None), "D11": (SRC / "p1_node_screen.csv", None),
     "D12": (E / "temporal_city_gateway.csv", "p1_latency_28d.csv"), "D13a": (E / "dubai_per_source.csv", "p1_network_contrast_by_source.csv"),
     "D13b": (E / "network_vs_market_contrasts.csv", "p1_network_contrast_summary.csv"),
     "D14": (E / "simultaneous_nu_per_pair.csv", "p1_simultaneous_diversity_28d.csv"), "D15": (R / "case_table_2dec.csv", "p1_case_table_2dec.csv"),
     "D16": (R / "denominators.csv", "p1_denominators.csv"), "D17": (R / "label_validation.csv", "p1_exchange_label_validation.csv"),
     "D18": (R / "ext_cable_status.csv", "p1_cable_status.csv")}
rows = []
for k, (src, name) in D.items():
    t = OUT / (name or src.name)
    if src != t: shutil.copy(src, t)
    rows.append(dict(table=k, file=t.name, rows=len(pd.read_csv(t)), sha256=hashlib.sha256(t.read_bytes()).hexdigest()))
M = pd.DataFrame(rows); M.to_csv(OUT / "manifest.csv", index=False); print(M[["table", "file", "rows"]].to_string(index=False))

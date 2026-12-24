"""it_load_mw.py -- city capacity from ADC_reconciled.csv.

    python it_load_mw.py            (run in the rise folder)

Reads ADC_reconciled.csv and results/m4_pair_thresholds.csv, and writes
node_it_mw.csv, which connectivity_analysis.py picks up. To change a decision,
edit low_mw, base_mw or high_mw in ADC_reconciled.csv and run this again.
The figure is drawn by figure_code/fig_it_load_mw.py.
"""
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
CITIES = ["Johannesburg", "Cape Town", "Lagos", "Pretoria", "Nairobi", "Durban", "Gqeberha", "Abuja", "Kano", "Chuka"]

R = pd.read_csv(HERE / "ADC_reconciled.csv")
G = R.groupby("city")[["base_mw", "low_mw", "high_mw"]].sum(min_count=1).reindex(CITIES).round(3)
G.columns = ["it_mw", "it_mw_low", "it_mw_high"]
blank = R[R.base_mw.isna() & ~R.action.str.contains("campus figure", na=False)].groupby("city").size()
G["sites_without_figure"] = blank.reindex(CITIES).fillna(0).astype(int)
G["source"] = np.where(G.it_mw.notna(), "ADC_reconciled.csv, facility by facility", "no published figure")
G.rename_axis("city").to_csv(HERE / "node_it_mw.csv")

P = pd.read_csv(HERE / "results" / "m4_pair_thresholds.csv")
T = P.groupby("city")[["L_nu1", "L_nu2_opt", "L_nu2_con"]].min().join(G)
for c in ("it_mw", "it_mw_low", "it_mw_high"):
    print(f"{c}: total {T[c].sum():.1f} MW, two paths within 200 ms {T[c][T.L_nu2_opt <= 200].sum():.1f} MW")

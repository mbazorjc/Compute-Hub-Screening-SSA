"""run_all.py -- rebuilds every result table from the raw data in a clean folder and compares it with the shipped one.

    python3 run_all.py            (about a minute; no network, no key)

It copies code/ and data/ into work/, runs each step, then compares work/ with results/ and dataset/ cell by cell.
Exit status 0 means every table was reproduced and every number checked against the paper agreed."""
import shutil, subprocess, sys, time
from pathlib import Path
import pandas as pd

HERE = Path(__file__).resolve().parent; W = HERE / "work"
if W.exists(): shutil.rmtree(W)
for d in ("results/reharvest", "results/rev1", "data/raw"): (W / d).mkdir(parents=True)
D = HERE / "data"
for f in (HERE / "code").glob("*.py"): shutil.copy(f, W)
for sub in ("ripe_atlas_2dec", "registries", "cables", "capacity"):
    for f in (D / sub).iterdir(): shutil.copy(f, W)
for f in (D / "ripe_atlas_repeat").iterdir(): shutil.copy(f, W / "results" / "reharvest")
for f in list((D / "ripe_atlas_28d").iterdir()) + [D / "ripe_atlas_2dec" / "atlas_2dec_trace_recovered.csv", D / "registries" / "peeringdb_ix_20261223.csv"]:
    shutil.copy(f, W / "data" / "raw")
for f in ("ext_peeringdb_netixlan.csv", "ext_cable_status.csv"): shutil.move(W / f, W / "results" / "rev1" / f)
STEPS = [("process_2dec.py", "2 December: pings to per-vantage minima; first-harvest path summary"),
         ("registry_fix.py", "exchange registry applied to the 2 December hops"),
         ("path_diversity.py", "evidenced paths and their transit countries"),
         ("connectivity_analysis.py .", "latency, distance models, thresholds, closures, landing clusters"),
         ("it_load_mw.py", "built capacity by node"),
         ("connectivity_analysis.py .", "same, now with capacity"),
         ("common_mode.py .", "2Africa and single-landing common mode"),
         ("reharvest.py report", "10, 13, 16 December: stability"),
         ("path_by_day.py", "10, 13, 16 December: path diversity by day"),
         ("capacity_by_day.py .", "qualified pairs and capacity by day"),
         ("thresholds_by_day.py", "lowest budget per pair and day; Nigerian qualification"),
         ("dubai_by_network.py", "Dubai market by destination network; market/network variance"),
         ("p1_export_dataset.py .", "dataset tables D1-D11"),
         ("r1_analyses.py", "denominators, case table, labels, landing rule, capacity shares"),
         ("r1_ext28_analysis.py", "28-day analyses and 2 December timing check"),
         ("r1_case_times.py", "case table: trace times"),
         ("r1_frankfurt.py", "Frankfurt, Paris, Madrid recount"),
         ("r1_anynetwork.py", "Dubai-indexed frontier under both testability rules"),
         ("cable_status.py", "landing clusters without planned systems"),
         ("bias_bounds.py", "bias table"),
         ("export_dataset_r1.py", "released dataset D1-D18")]
t0 = time.time()
for i, (cmd, what) in enumerate(STEPS, 1):
    a = cmd.split(); r = subprocess.run([sys.executable, *a], cwd=W, capture_output=True, text=True)
    (W / f"log_{i:02d}_{a[0][:-3]}.txt").write_text(r.stdout + r.stderr, encoding="utf-8")
    print(f"[{i:2d}/{len(STEPS)}] {a[0]:27s} {'ok' if r.returncode == 0 else 'FAILED'}  {what}")
    if r.returncode: print(r.stderr[-1500:]); sys.exit(1)


def same(a, b):
    x, y = pd.read_csv(a), pd.read_csv(b)
    if list(x.columns) != list(y.columns) or len(x) != len(y): return "shape differs"
    bad = 0
    for c in x.columns:
        p, q = x[c], y[c]
        if pd.api.types.is_numeric_dtype(p) and pd.api.types.is_numeric_dtype(q) and p.dtype != bool:
            p, q = p.astype(float), q.astype(float); ok = (p == q) | (p.isna() & q.isna()) | ((p - q).abs() <= 1e-9 * p.abs().clip(lower=1))
        else: ok = p.astype(object).where(p.notna(), "").astype(str) == q.astype(object).where(q.notna(), "").astype(str)
        bad += int((~ok).sum())
    return "" if not bad else f"{bad} cells differ"


print("\nComparison with the shipped tables"); fail = n = 0
for shipped, built in ((HERE / "results", W / "results"), (HERE / "dataset", W / "dataset_r1")):
    for f in sorted(shipped.rglob("*.csv")):
        if f.name == "manifest.csv": continue
        g = built / f.relative_to(shipped); n += 1; msg = same(f, g) if g.exists() else "not rebuilt"
        if msg: fail += 1; print("  DIFFERENT", f.relative_to(HERE), msg)
print(f"  {n - fail} of {n} tables reproduced")
r = subprocess.run([sys.executable, "check_paper_numbers.py"], cwd=W, capture_output=True, text=True); print("\n" + r.stdout + r.stderr[-1500:])
print(f"finished in {time.time() - t0:.0f} s"); sys.exit(1 if fail or r.returncode else 0)

# Paper 1 — IP-Layer Transit-Country Concentration and Compute-Hub Pre-Screening in Nigeria, Kenya and South Africa

Measurement and resilience paper, framed for *Sustainable Computing: Informatics and Systems* (Elsevier, cas-dc
template). Its product is a validated city-level connectivity and cable-resilience dataset that Paper 2 reads as an
eligibility mask. It contains no energy or cost result.

| Where | What |
|---|---|
| `manuscript/manuscript_p1.pdf`, `.tex` | The paper (23 pp.). Regenerate the .tex with `build_p1.py source_manuscript_v12.tex`, then `revise_p1b.py` (Paper-A brief), then `revise_p1c.py` (data on request, no script names), then `revise_p1d.py` (moves detail to `supplementary_p1.tex`), then `revise_p1e.py` (removes every file and folder name from both documents). Compile `supplementary_p1` and `manuscript_p1` alternately (pdflatex, bibtex, then pdflatex twice each) so the S-numbered cross-references resolve. |
| `manuscript/supplementary_p1.pdf`, `.tex` | Supplementary Material (5 pp.): S1 exchange registry and QC (Tables S1–S3), S2 claim status (Table S4), S3 supporting results (Tables S5–S7, Figure S1). |
| `dataset/` | The 11 released tables (D1–D11), `DATA_DICTIONARY.md`, `manifest.csv` (rows and SHA-256). |
| `figures/`, `figure_code/` | The 7 figures and the graphical abstract (`graphical_abstract_p1.*`), one script each. |
| `results/` | Analysis outputs, including `results/reharvest/` (repeat harvests: raw ping and traceroute). |
| top level | Analysis scripts and the public inputs they read. |
| `CONSOLIDATION_p1.md` | What changed from v12, what was verified, and what is still open. |

## Reproduce (Python 3.12, numpy, pandas, matplotlib; run from any directory)
```
python3 -I connectivity_analysis.py .        # latency, variance, transit closures, frontier, landing clusters
python3 -I common_mode.py .                  # 2Africa / single-landing common mode
python3 -I capacity_by_day.py .              # pre-screen capacity by day and estimator
python3 -I m1_requirement_cost.py --data . --costs placeholder_costs.csv   # per-day pair thresholds, Nigeria table
python3 -I m4_asn_sensitivity.py  --data . --costs placeholder_costs.csv   # Dubai indexed by network
python3 -I m7_bias_bounds.py --costs placeholder_costs.csv                 # bias bounds (frontier columns)
python3 -I p1_export_dataset.py .            # writes dataset/ and asserts the numbers quoted in the paper
python3 -I figure_code/<script>.py           # figures
```
- `reharvest.py` re-reads the RIPE Atlas archive for 10, 13 and 16 December. It needs network access to the RIPE
  Atlas API (no key).
- `m1`, `m4` and `m7` are shared with Paper 2 and also compute costs. With `placeholder_costs.csv` (every cost = 1),
  every output used by Paper 1 is byte-identical to the frozen one.
  - Ignore the cost outputs they also write (`m1_cost_*`, `m1_band_edges`, `m4_asn_model`, `m7_*_placeholder_costs`).

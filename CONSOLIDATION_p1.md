# Paper 1 consolidation note (18 Dec 2026)

## Decisions
- **Split.** Paper 1 is measurement plus resilience: a city-level connectivity and cable-resilience dataset. Paper 2
  (`../paper2/`) holds the coupled compute–energy siting work: the hourly supply model, power N−1, the cost of the
  requirement and the land metrics.
- **Title** (chosen by the author from the options offered): *IP-Layer Transit-Country Concentration and Compute-Hub
  Pre-Screening in Nigeria, Kenya and South Africa* (12 words).
  - The proposed "geospatial multi-criteria presiting" was not used. Paper 1 contains no GIS or multi-criteria model,
    and the project bars weighted MCDA scores.
  - "Pre-screening" names what the paper does produce: an eligibility mask.
- **"Transit country"** is defined in §1 and §4.2 as the country of a European exchange on the path, other than the
  destination country, in its geographic sense.
  - A reviewer may still read "transit" as paid BGP transit; the definition says explicitly that it does not mean that.
  - If a reviewer objects, "exchange country" is a drop-in replacement throughout.
- **Venue:** *Sustainable Computing: Informatics and Systems* (SUSCOM), as the author asked. The cas-dc template carries
  over.
  - SUSCOM's published scope is energy- and carbon-aware computing, including power-aware networking and data centres.
    The fit rests on framing the dataset as the connectivity constraint on carbon- and energy-aware placement of
    compute.
  - **Fit risk:** the paper has no energy result of its own. Computer Networks or IJCIP would take it as is.
  - Abstract-length and highlight rules were not verified from the current SUSCOM Guide for Authors. The paper follows
    general Elsevier practice: abstract 248 words; 5 highlights, each ≤ 85 characters.

## What changed from manuscript_v12 → manuscript_p1
| Change | Where |
|---|---|
| New title, abstract (dataset framing, no cost), graphical abstract (transit-country concentration and pre-screen), highlights, keywords | front matter |
| Introduction rewritten: sustainability motivation; four contributions (dataset, concentration, pre-screen, hazard); companion-study statement | §1 |
| Transit-country definition; concentration measured by closure | §2 units table, §4.2 |
| Node-level pre-screen e_c(Λ, ν) = max_g q_{c,g}, Eq. (screen) | §4.4 |
| Concentration stated: 58% of paths with a transit country cross the UK (32 of 55) | §6.2 |
| Dubai-by-network table: ΔZ columns and the siting paragraph removed | §6.5, Table 8 |
| **New §7 Dataset records** (Table 14: D1–D11) | §7 |
| **New §8 Technical validation** (6 checks) | §8 |
| **New §9 Use in compute-hub pre-screening** (4 rules for Paper 2) | §9 |
| Discussion: cost paragraph removed; fourth result on concentration; bias table cut to its frontier column | §10, Table 15 |
| Limitations 8–13 (energy) moved to Paper 2; new item 8 (mask only) | §11 |
| Conclusion and data availability rewritten | §12 |
| Appendix B: one claims table, energy rows removed and dataset rows added; Appendix C (land) moved to Paper 2 | App. B |
| Removed: §7 hourly model, Tables 9–13 (inputs, hub cost, reliability, cost by Λ, cost band), Figures hub cost and dispatch | → Paper 2 |

## New numbers (all DERIVED from existing files; none invented)
- **0 of 193** observations below the fibre floor. The minimum stretch is ρ = 1.313 (Cape Town → Lisbon), from
  `latency_obs_free.csv`.
- **Median p05 − min gap of 0.016 ms** (max 5.47 ms) over 193 observations, from `latency_obs_free.csv`.
- **Sines anchor 0.76 km** from the Sines landing (`anchor_landing_join.csv`).
- **32/55 = 58%** of paths with a transit country cross the UK (`attachment_paths.csv`).
- **18 day × budget × estimator cells** agree between `capacity_by_day.py` and `m1_requirement_cost.py`; the assert
  is in m1.
- **24/20** two-path pairs if only untested pairs outside Nigeria pass (`m7_untested_bounds.csv`, pass_non_NG).

## Verification (all PASS)
- **Clean re-run** of every Paper-1 script in a fresh copy. All result tables are byte-identical except
  `m4_frontier.csv` (extra `it_mw` column; shared columns equal) and `landings_study.csv` (row order only).
- **Independence from costs.** m1, m4 and m7 were run with constant placeholder costs. The thresholds,
  Nigeria-qualification, ASN frontier and latency, market–network variance and harvest windows are byte-identical,
  and the frontier columns of the latency-offset and untested-bounds tables are equal.
- **`p1_export_dataset.py` asserts** the following:
  - pair counts at 200 ms: 39 / 9 / 5 / 24;
  - 320.375 MW;
  - the 93.0–372.7 MW range;
  - every row of `capacity_by_day.csv`;
  - 2Africa at 7 of 8 clusters (the sole system at 2);
  - UK closure cuts 8 of 23; no other country cuts any;
  - 46 direct and 55 transit paths;
  - ρ range 1.31–11.46;
  - 410.3 MW in total.
- **LaTeX:** 27 pp., no undefined references or citations. The only warning is the template's known overfull box at
  `\maketitle`.
- **DO-NOT-TOUCH list:**
  - R² renders 0.0070;
  - Shavitt & Zilberman, Holterbach et al. and Yeo et al. are cited;
  - polylines are used for topology only;
  - RFC 1918 and RFC 6598 are flagged;
  - there is no Uptime, MLPerf or standard-mandated-ν claim;
  - Y.1541 is doubled to RTT, and ν and Λ are swept;
  - untested and fail are kept apart;
  - ν_opt and ν_con are reported together.

## Open for Paper 1 (not blocking a draft; blocking submission)
1. **Novelty search (finding M8).** The neighbour-and-gap analysis (`../ROLE.txt`) was interrupted: strand B is done;
   strands A, C and D and the three novelty queries are not.
2. **Frankfurt hop 80.81.193.47** is unnamed. If it is on the DE-CIX Frankfurt LAN, the Frankfurt counts may change.
3. **Formoso et al. 280 ms:** the page number is UNVERIFIED (cited by section, §V.A).
4. **Authors:** surnames, order, ORCID and CRediT roles are still TO CONFIRM (comment in the .tex).
5. **Dataset repository:** choose an archive with a DOI (e.g. Zenodo) and add the DOI to the Data availability
   section.
6. **Journal rules:** check the SUSCOM Guide for Authors for abstract length, highlights and a data-statement format.

# Paper 1, revision 1 (23 December 2026)

Response to the external review (Revision_Comments_Compute_Hubs.docx). The frozen first version (FREEZE_p1.md) is
untouched; every revision file has an r1 name or lives in results/rev1/ or dataset_r1/.

## Deliverables
- manuscript/manuscript_p1_r1.tex / .pdf (28 pp.), manuscript/supplementary_p1_r1.tex / .pdf (7 pp.),
  manuscript/references_r1.bib, manuscript/supp_r1_tables.tex (generated)
- RESPONSE_TO_REVIEWERS_p1.md (response by section)
- Case table: Supplementary Table S8 and dataset_r1/p1_case_table_2dec.csv (D15)
- Reproducible package: dataset_r1/ (D1-D18, manifest.csv, DATA_DICTIONARY_r1.md, SOURCES.md)

## Reproduce (from this folder)
python r1_analyses.py && python r1_case_times.py && python r1_frankfurt.py && python r1_anynetwork.py
python figure_code/fig_destination_network_r1.py && python figure_code/fig_frontier_r1.py
python manuscript/build_supp_r1_tables.py && python p1_export_dataset_r1.py
Compile: supplementary_p1_r1 -> manuscript_p1_r1 -> bibtex both -> pdflatex both twice (xr cross-references).
28-day RIPE Atlas read and 2 Dec trace-time recovery: r1_collect_28d.js in a browser console on atlas.ripe.net
(outputs in results/rev1/ext28/ and results/rev1/ext_*.csv).

## Headline after revision
Destination network decides which cities meet 200 ms: AS15412 qualified no study city in 112 windows; fastest Dubai
network: Johannesburg 112/112, Chuka 79, Lagos 15. Same source, same window: network spread median 109.0 ms vs market
spread (AS12008) 18.7 ms. 2 Dec: 39/50 within 200 ms; 25 insufficient evidence; of 14 testable, 9 opt / 5 con pass.
Capacity shares 44.5% / 26.4%; any-gateway 78.1%. Cable disjointness unknown.

## Note for Paper 2
The pre-screen mask itself (D11) is unchanged; the within-budget testability rule changes only the untested
counts (24 -> 25 on 2 Dec). Paper 2 reads D11 and does not need re-running, but should cite the r1 wording
("candidate connections", "cable disjointness unknown") and may add the per-network view (D12/D13).

## Data and code release (added later on 23 December 2026)
- `zenodo_upload_p1_r1.zip`: the package to upload. It replaces dataset_r1/, the r1_*.py scripts and r1_collect_28d.js
  in this folder for release purposes: it starts from raw data, uses no cost file, and was rebuilt from scratch.
- `plotting_files_p1_r1.zip`: figure scripts and figures, kept by the authors.
- Corrected in the manuscript after the audit: 3,585 recovered traceroutes (not 3,337); the two distant Dubai anchors are
  left out of every count but remain in D2, D5 and D6; AS12008 anchors also appear as AS16552; the Dubai control window is
  22:50 to 23:00 UTC; ten small sites (8.0 MW) rest on the starting list alone; the data statement now points to Zenodo.

## References raised from 35 to 50 for SUSCOM (23 December 2026, second pass)
- Added: rawas2022, khodayarseresht2023, attenni2026, li2026gate (all four in SUSCOM itself), souza2023, guo2025wan,
  goiri2011, couto2014, qu2026, fanou2020, liu2020imc, sermpezis2023, shavitt2009, lodhi2014, giotsas2017.
- Text: new second paragraph of the introduction (carbon-aware placement), one new paragraph in the discussion, single
  sentences in the introduction, sampling frame, hop annotation, shared-risk grouping and vantage sections. The keyword
  "Shared-risk link groups" became "Sustainable computing". No number, table, figure or result changed.
- Completed: author names of babasanmi2022, dang2021 and nomikos2016, and the pages of nomikos2016.
- Every entry has a year.

## Checksums (SHA-256)
- manuscript/references_r1.bib: 56eb3abcbbb6bde78d870392c8b0f4732826a76d9f3b840effbbc6b209d10a07
- manuscript/manuscript_p1_r1.tex: d4b80d97833deff00a17f624862e10c73683f7e248c7ef2ed63b656d0e4cc0b3
- manuscript/manuscript_p1_r1.pdf: 68e6e77633db830e20c3f28bedfc8352b121ad527e834aa52974152327d3b721
- manuscript/supplementary_p1_r1.tex: 830d64d2720f0e0d1db56e46e662100a59dadf4c1fd81264022509a5f0cc14e6
- manuscript/supplementary_p1_r1.pdf: 8f28675ef575e878c09a4859ebe3a5218337193c855eb9e1268f347215ad69cf
- RESPONSE_TO_REVIEWERS_p1.md: 7d28f779a57b20adcaa3e0f0216cdb8cbe8275cb5855588ef6fe8f74b373158b
- zenodo_upload_p1_r1.zip: 197566037a2ef5092bfcb71dc31b779cdd23dced00d53f34e0bd5524f83c3dae
- plotting_files_p1_r1.zip: 698fa1f671c9113baa02cadd629e72111cf0acec1f388f83b49efb693caf196d

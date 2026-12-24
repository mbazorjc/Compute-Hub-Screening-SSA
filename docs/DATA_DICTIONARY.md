# Data dictionary

Status: **M** measured or read from a source, **D** derived by the stated rule, **A** assumed or declared. Round-trip times
are in milliseconds. The 200 ms threshold is illustrative (A).

**Common terms**
- `node`, `city`: a city that groups its RIPE Atlas anchors. `cc`: ISO country code. `day`: UTC date.
- `gateway`, `gw`: one destination anchor in one network in one market (see `SOURCES.md`).
- Exchange country: country of a European Internet exchange whose peering LAN is on the path. Transit countries are the
  exchange countries without the destination country.
- Evidenced attachment: a source anchor whose path shows at least one European exchange.
- `nu_opt`, `nu_con` (D): largest number of paths with no transit country in common. `nu_opt` counts one path without a
  transit country as an alternative; `nu_con` does not, and has a floor of 1. Both are 0 without an evidenced attachment.
  Neither is a guaranteed lower bound.
- `inf`: not reached at any threshold.

## Released tables, `dataset/`

| Table | File (rows) | Columns |
|---|---|---|
| D1 | `p1_latency_pairs.csv` (85) | Node x gateway, 2 December. `tau_best_ms`, `tau_worst_ms`: lowest and highest of the anchors' minima (M). `n_vantages`. `great_circle_km` (D). `rho`: RTT over the fibre round trip at 200,000 km/s (D). `hairpin_ms`: RTT minus that floor (D). `vantage_spread_ms` (D) |
| D2 | `p1_latency_repeat.csv` (238) | Node x gateway, 10 to 16 December, 14 anchors. `n_days`, `tau_best_ms` (M), `range_ms`, `range_pct` of the daily best (D). `distant_dubai_anchor`: True for the two anchors in no reported count |
| D3 | `p1_dubai_network_control.csv` (114) | Anchor x Dubai network, 2 December. `rtt_min_ms` (M) |
| D4 | `p1_transit_paths.csv` (101) | Evidenced paths, 2 December. `exchange_countries`, `transit_countries`, `n_transit_countries` (D). `status`: `via`, or `direct_or_opaque` when no transit country is seen |
| D5 | `p1_path_diversity.csv` (320) | Day x node x gateway. `n_evidenced`, `nu_opt`, `nu_con` (D) |
| D6 | `p1_pair_thresholds.csv` (472) | Day x node x gateway. Lowest RTT at which the pair shows one path (`lambda_nu1_ms`) or two (`lambda_nu2_opt_ms`, `lambda_nu2_con_ms`) (D) |
| D7 | `p1_transit_closure.csv` (8) | Closed country x scope, a static scenario without rerouting. `pairs_not_destined_there`, `pairs_cut`, `pairs_degraded` (D) |
| D8 | `p1_landing_clusters.csv` (8) | Landings linked by gaps of 25 km or less (A). `cables`, `n_cables` include planned systems (M, topology only). Nearest anchor and probe counts (D) |
| D9 | `p1_common_mode_by_node.csv` (70) | Node x reach `d_max_km` (A). Clusters and systems in reach, 2Africa and single-cluster flags, qualified pairs, capacity (D). `cable_nu_demonstrable` is 1 because no path is attributed to a cable; cable disjointness is unknown |
| D10 | `p1_node_capacity.csv` (10) | Built capacity in MW, central, low and high (D, compiled) |
| D11 | `p1_node_screen.csv` (280) | Day x node x threshold: whether some gateway qualifies with one path, two (`nu_opt`) or two (`nu_con`). `n_gateways_untested` uses the first-version rule: fewer than two evidenced attachments at any latency. See D16 for the adopted rule |
| D12 | `p1_latency_28d.csv` (132) | City x gateway over 112 windows. `min_ms`, `median_ms`, `p95_ms` of the window minimum of the best anchor (M). `loss`. `share_le200_*`: share of windows within 200 ms, in all and by hour and day type; a window without a reply counts as a miss (D) |
| D13a | `p1_network_contrast_by_source.csv` (39) | Source anchor: median spread over the five Dubai networks in the same window; share of windows within 200 ms by AS15412 and by any of the five (D) |
| D13b | `p1_network_contrast_summary.csv` (5) | Spread between destinations at a fixed source and window: median, p25, p75, p95, maximum (D) |
| D14 | `p1_simultaneous_diversity_28d.csv` (40) | City x gateway: windows within threshold, testable, and passing, using only results of the same window. `_ambig_dropped`, `_ambig_shared`: NL-ix ignored, or treated as an unknown country (D) |
| D15 | `p1_case_table_2dec.csv` (23) | Attachments behind the nine passes of 2 December: anchor, network, hop-1 address and name, ping times (Unix seconds), minimum RTT, exchange labels and addresses, PeeringDB member, times of the traces that show the label, and shared 15-minute slots |
| D16 | `p1_denominators.csv` (8) | Day x testability rule. `within_budget` is the adopted rule, `original` the first-version one. Pairs within threshold, insufficient, testable, pass and fail (D) |
| D17 | `p1_exchange_label_validation.csv` (41) | Exchange address: registered name (RIPEstat), member network and exchange (PeeringDB), country, whether they agree, whether the country is ambiguous |
| D18 | `p1_cable_status.csv` (22) | Cable system: ready-for-service date, planned flag, length and study landings as published by TeleGeography (M) |

## Raw data, `data/`

| File | One row is | Columns |
|---|---|---|
| `latency_raw_free.csv` | one ping reply, 2 December | gateway, measurement ID, anchor, time `t` (Unix), `rtt`, great-circle `km` |
| `dubai_asn_control.csv` | one ping result, 2 December | destination network, anchor, minimum RTT |
| `trace_hops_full_annotated.csv` | one hop, 2 December | first replying address, minimum RTT, registered name and description. `is_ixp` and `ixp` are first-pass flags, replaced by the curated registry in `code/registry_fix.py` |
| `trace_hops_annotated.csv` | one hop, first harvest | the same, four gateways |
| `atlas_2dec_trace_recovered.csv` | one traceroute | time, address sequence, exchange hops as `hop:exchange id` |
| `ping_raw.csv`, `trace_hops.csv` | one reply; one hop | `window` 0 ends at 23:00, 1 at 22:00, and so on |
| `atlas_28d_ping.csv` | one ping result | time, window stop, packets sent and received, RTTs joined by `;` |
| `atlas_28d_trace_ixhits.csv` | one exchange hop, or one empty row | `n_hops`, `hop`, PeeringDB `ix_id`, address, RTT |
| `ADC_reconciled.csv` | one site | listed MW, stage, low, central and high MW, decision, source link |

## Result tables, `results/`

File names keep the prefixes of the analysis steps (`m1_`, `m4_`, `m7_`, `r1_` have no further meaning). The table in
`run_all.py` says which script writes which result; each script's header lists its outputs.

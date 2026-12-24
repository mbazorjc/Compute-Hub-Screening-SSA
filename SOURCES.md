# Source versions and time windows (revision 1)

## RIPE Atlas (public results; no new measurements except the Mombasa set of 18 Dec 2026)
Anchoring Mesh measurement IDs (ping / traceroute):
- PT_Sines 91695155 / 91695154; PT_Lisbon 10590227 / 10590226; GB_Slough 15556036 / 15556035
- NL_Amsterdam 130457252 / 130457251; AE_Dubai (AS15412) 34466562 / 34466561
- FR_Paris 29706273 / 29706272; ES_Madrid 29691816 / 29691815; DE_Frankfurt 29656930 / 29656929
- AE_Dubai_AS15802 29535586 / 29535585; AE_Dubai_AS3491 51454782 / 51454781
- AE_Dubai_AS42473 15872959 / 15872958; AE_Dubai_AS57187 89460888 / 89460887
- Excluded (pinged in repeat harvests only): AE_Dubai_AS215024 82189855 / 82189854; AE_Dubai_AS36236 25492369 / 25492368

Harvests:
- 2 December 2026: ping windows ending 21:00, 22:00, 23:00 UTC (sample times 20:48:59-22:50:48); traceroute four windows.
  Trace times recovered on 23 Dec 2026 by re-reading 18:00-24:00 UTC (3,585 traces, five original gateways).
- 10, 13, 16 December 2026: ping windows ending 21:00, 22:00, 23:00 UTC; traceroute 20:00-23:00 UTC; 14 anchors.
- 28-day read (read on 23 Dec 2026): stops 03:00, 09:00, 15:00, 21:00 UTC daily from 25 Nov to 22 Dec 2026
  (Unix 1795575600 to 1797973200, 112 stops). Ping window stop-300 s..stop, 39 vantages, 12 gateways, 59,980 results,
  8 failed requests (NL_Amsterdam, late November). Traceroute window stop-990 s..stop, 31 study-country vantages,
  7 gateways (four European originals, AE_Dubai, AS15802, AS42473), 27,166 results.
- Vantages (39): 6358 6380 6569 6777 6779 6882 6935 6993 7207 7222 7328 7362 7369 7401 7404 7462 7463 7467 7526 7540
  7587 7623 7629 7634 7653 7746 7753 7776 7781 7782 7797 7798 7799 7800 7805 7814 7820 7828 7859.

## PeeringDB
API objects ix, ixpfx, netixlan; accessed 23 December 2026. Open Peering prefixes 82.150.153.0/24 and 217.170.0.0/24
(not in PeeringDB) mapped to an unknown-country exchange.

## RIPEstat
whois and prefix-overview, December 2026 (first version); 19 of 1,057 repeat-harvest hop addresses unnamed.

## TeleGeography
Submarine Cable Map via GeoLibre open-data gallery, project v2 (28 Sep 2026), CC BY-SA 4.0, topology only.
System records (ready-for-service year, planned flag) read from the Submarine Cable Map API on 23 Dec 2026.

## Scripts (run from the paper folder)
r1_analyses.py -> r1_case_times.py -> r1_frankfurt.py -> r1_anynetwork.py -> p1_export_dataset_r1.py;
figure_code/fig_destination_network_r1.py, figure_code/fig_frontier_r1.py; manuscript/build_supp_r1_tables.py;
r1_collect_28d.js (outline of the browser collector; the tested, runnable versions are in zenodo_upload_p1_r1.zip).

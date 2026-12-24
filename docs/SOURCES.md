# Sources, measurement identifiers and time windows

All times are UTC. Measurements are results of the public RIPE Atlas Anchoring Mesh, read from the archive.

| Gateway | Network | Ping | Traceroute |
|---|---|---|---|
| PT_Sines | AS214213 | 91695155 | 91695154 |
| PT_Lisbon | AS62416 | 10590227 | 10590226 |
| GB_Slough | AS5607 | 15556036 | 15556035 |
| NL_Amsterdam | AS1101 | 130457252 | 130457251 |
| AE_Dubai | AS15412 | 34466562 | 34466561 |
| AE_Dubai_AS15802 | AS15802 | 29535586 | 29535585 |
| AE_Dubai_AS3491 | AS3491 | 51454782 | 51454781 |
| AE_Dubai_AS42473 | AS42473 | 15872959 | 15872958 |
| AE_Dubai_AS57187 | AS57187 | 89460888 | 89460887 |
| DE_Frankfurt | AS12008 | 29656930 | 29656929 |
| FR_Paris | AS12008 | 29706273 | 29706272 |
| ES_Madrid | AS12008 | 29691816 | 29691815 |
| AE_Dubai_AS215024 (7 km from the others; in no reported count) | AS215024 | 82189855 | 82189854 |
| AE_Dubai_AS36236 (91 km from the others; in no reported count) | AS36236 | 25492369 | 25492368 |

Networks are those of the anchor registry. For the AS12008 anchors the probe records give AS16552 as origin network.

## Time windows

- **2 December 2026, ping** (`latency_raw_free.csv`): samples from 20:48:59 to 22:50:48. The file stores each time.
- **2 December, Dubai control** (`dubai_asn_control.csv`): one window per network between 22:50 and 23:00. The file stores
  no time; the window was recovered by matching values with the archive.
- **2 December, traceroute** (`trace_hops_full_annotated.csv`): four windows per gateway, about 20:00 to 23:05. This file
  stores no time either. `atlas_2dec_trace_recovered.csv` holds all 3,585 traceroutes from the 31 study-country anchors
  between 18:00 and 24:00, with times. An asterisk marks a hop without a reply.
- **First traceroute harvest, 2 December** (`trace_hops_annotated.csv`): four gateways, one window; used only for the
  opacity check.
- **10, 13, 16 December**: ping windows of 260 s ending 23:00, 22:00 and 21:00 (window 0, 1, 2); traceroute windows of
  990 s ending 23:00, 22:00, 21:00 and 20:00.
- **28 days**: 112 windows ending 03:00, 09:00, 15:00 and 21:00. First stop 25 November 03:00 (Unix 1795575600), last
  22 December 21:00 (1797973200). Ping windows of 300 s, 39 anchors, 12 gateways; round-trip times are stored to two
  decimals. Traceroute windows of 990 s, 31 study-country anchors, 7 gateways. The traceroute file keeps only hops on an
  exchange peering LAN, plus one empty row for a trace without any. Eight Amsterdam ping windows in late November
  returned errors and are missing.
- **Mombasa, 18 December**: 12 one-off measurements, IDs 254901479 to 254901490, created for this study.

## Other sources

- **PeeringDB**: `ix`, `ixpfx` and `netixlan` records, read on 23 December 2026. NL-ix (exchange 64) is listed there in 12
  cities. Open Peering is not listed.
- **RIPEstat**: `whois` and `prefix-overview`, December 2026. 19 of 1,057 repeat-harvest addresses have no registered name.
- **TeleGeography**: cable layer from GeoLibre project v2 (28 September 2026); ready-for-service year and planned flag from
  the Submarine Cable Map, read on 23 December 2026. Routes are stylised, so no length or hazard is computed from them.
- **Capacity**: links in `ADC_reconciled.csv` (by site) and `it_load_sources.csv` (published city totals).

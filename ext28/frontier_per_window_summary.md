# 28-day per-window frontier (25 Nov - 22 Dec 2026; 112 windows at 03/09/15/21 UTC)
Best vantage per city per window; window minimum RTT; 10 study cities; threshold 200 ms (illustrative).

| Destination set | Study cities within 200 ms per window (min / median / max) |
|---|---|
| Dubai, original network AS15412 | 0 / 0 / 0 (no city in any of 112 windows) |
| Dubai, any of five networks | 1 / 2 / 2 |
| Any of seven European gateways | 9 / 10 / 10 |

Cities qualifying for Dubai via some network: Johannesburg 112/112 windows, Chuka 79/112, Lagos 15/112.
European misses: Kano 1 window (26 Nov 15 UTC), Abuja 2 windows (2 and 6 Dec 15 UTC).
Original 40 European pairs (10 cities x 4 European gateways): pairs within 200 ms per window min 26 / median 39 / max 40 (low values coincide with NL_Amsterdam windows without data).

Per-source (31 study-country anchors): median five-network Dubai spread >50 ms for 29, >100 ms for 17, >150 ms for 2;
AS15412 within 200 ms in >=50% of windows for 0 sources; some Dubai network within 200 ms in >=50% of windows for 3 sources
(Johannesburg 7362 99.1%, Johannesburg 6993 89.3%, Chuka 7634 71.2%). Dar es Salaam 7401 (context): median spread 391.1 ms, some network within 200 ms in 100% of windows.

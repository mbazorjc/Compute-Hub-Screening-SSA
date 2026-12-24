# Simultaneous (same-window) path-diversity check

## A. 28 days, 112 windows (25 Nov - 22 Dec 2026, 03/09/15/21 UTC), five original gateways, 10 study cities (50 pairs)
Ping (stop-300 s) and traceroute (stop-990 s) share a stop time, so each attachment's RTT and its exchange labels
come from the same window, at most 16.5 min apart. An attachment counts only if its own RTT in that window is
within 200 ms and its trace in that window crosses a European exchange LAN (PeeringDB ixpfx match; destination
country removed). Exchange detection here is by PeeringDB prefix, not the 2 December registry names.

Per-window counts of pairs (min / median / max over 112 windows), labels as registered:
- within 200 ms (best vantage): 26 / 39 / 40 (AE_Dubai AS15412: 0 in every window)
- testable (>=2 evidenced attachments within budget, same window): 8 / 13 / 16
- optimistic pass: 4 / 7 / 10
- conservative pass: 1 / 3 / 5 (NL-ix dropped: 1 / 2 / 4; NL-ix as unknown-country shared: 1 / 2 / 4)

Pairs passing (optimistic) in most windows with data: Johannesburg-Lisbon 112/112, Cape Town-Amsterdam 104/104,
Johannesburg-Amsterdam 104/104, Durban-Amsterdam 102/104, Nairobi-Lisbon 90/112, Cape Town-Lisbon 77/112,
Johannesburg-Slough 73/112. Conservative: Cape Town-Amsterdam 104/104, Johannesburg-Amsterdam 68/104,
Nairobi-Lisbon 52/112 (0 if NL-ix is dropped or treated as unknown-country), Johannesburg-Lisbon 48/112,
Durban-Lisbon 27/112, Lagos-Lisbon 2/112.
North American exchange LANs (Equinix Ashburn, DE-CIX New York) appear on 419 study-probe traces; they are outside
the European-exchange definition and are not counted.

## B. 2 December case table (9 optimistic passes, 23 attachment rows)
Traceroute timestamps recovered from the RIPE Atlas archive for 18:00-24:00 UTC on 2 December (five original
gateways). The labelled exchange address of every one of the 23 attachment rows is found in the recovered traces
(3 to 24 of 21-24 traces per probe-gateway). Within each pair's ping span (+/-900 s), counting 15-minute trace slots
in which at least two of the pair's labelled attachments appear together:

| Pair | Labelled traces per attachment in ping span | Slots | Slots with >=2 together | Slots with all together |
|---|---|---|---|---|
| Cape Town-Slough | 6, 6 | 6 | 6 | 6 |
| Cape Town-Amsterdam | 9, 9, 9, 9 | 10 | 9 | 8 |
| Cape Town-Lisbon | 10, 1 | 10 | 1 | 1 |
| Durban-Amsterdam | 9, 9 | 10 | 8 | 8 |
| Durban-Lisbon | 10, 2 | 10 | 2 | 2 |
| Johannesburg-Slough | 6, 6 | 6 | 6 | 6 |
| Johannesburg-Amsterdam | 10, 10, 9 | 10 | 10 | 9 |
| Johannesburg-Lisbon | 10, 10, 10 | 10 | 10 | 10 |
| Nairobi-Lisbon | 10, 5, 10 | 10 | 10 | 5 |

All nine pairs have at least one slot in which two labelled attachments co-occur; Cape Town-Lisbon (1 slot) and
Durban-Lisbon (2 slots) rest on a Frys-IX label that appears intermittently on the Lisbon paths.
Every pass combines different anchors in different networks: these are city-level candidate connections,
not evidence that one facility can use or switch between both.

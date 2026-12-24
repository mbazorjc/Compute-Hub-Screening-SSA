# Verification record, 23 December 2026

## 1. Do the results follow from the raw data?

`run_all.py` was run in an empty folder. It rebuilt 71 of 71 tables with no differing cell, and 91 of 91 numbers quoted in
the paper agreed. The 28-day results were first computed in a browser and then again, independently, in Python from the raw
files; the two sets of tables are identical.

## 2. Are the raw data really in the RIPE Atlas archive?

Downloaded again from RIPE Atlas and compared:

| Data | Compared | Result |
|---|---|---|
| Repeat harvests, ping | all 126 windows | identical |
| Repeat harvests, traceroute (anchor, hop, address) | all 168 windows | identical |
| 2 December, ping | all 14 windows | every shipped value found; the archive holds one more result, from anchor 7328, delivered after the harvest |
| 2 December, traceroute | 7,802 of 10,015 hop rows (study-country anchors) | every address found in the time-stamped traceroutes of the same evening |
| 2 December, traceroute, exact times | 17 traces, by hop round-trip times | all found, between 19:58 and 23:05 |
| 2 December, Dubai control | 15 of 114 values | all found, between 22:54 and 22:58 |
| 28 days | 7 random windows: 306 ping results, 236 traceroutes | identical |

Not compared: the other 28-day windows, the other 99 control values, the 2 December hops from context-country anchors, and
the Mombasa measurements. `verify_against_ripe_atlas.py --all` covers all of these except the last two.

## 3. Other sources

- All 40 PeeringDB address records and all 22 cable records matched the live sites on 23 December 2026.
- The capacity links were not opened again for this release.

## 4. Limits of this check

`verify_against_ripe_atlas.py` was tested offline against a stand-in archive: it passed intact data and flagged a removed
value in every type of window. The comparisons in section 2 were made with equivalent code in a browser, because the
machine that built this package cannot reach RIPE Atlas. Run the script once from your own computer.

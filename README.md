# Data and code: destination networks and observed path diversity for compute hub screening

Accompanies: *Destination Networks and Observed Path Diversity for Compute Hub Screening in Nigeria, Kenya and South
Africa* (J. C. Mbazor, C. Lu, A. Ekedegwa).

The package holds the raw measurements, the code that turns them into results, and the resulting tables. Figure
scripts are not included; they are available from the corresponding author.

## Check it yourself

Python 3.11 or later, with the packages in `requirements.txt`. No key is needed.

```
pip install -r requirements.txt
python3 run_all.py                      # offline, under a minute
python3 verify_against_ripe_atlas.py    # online, a few minutes
```

- **`run_all.py`** rebuilds everything from `data/` in a clean `work/` folder. It then compares 71 tables with the
  shipped ones, cell by cell, and checks 91 numbers quoted in the paper. It ends with exit status 0 only if all agree.
- **`verify_against_ripe_atlas.py`** downloads random measurement windows again from the public RIPE Atlas archive and
  checks that every shipped value is there. `--all` checks every window.

What was checked before release, and what was not, is in `docs/VERIFICATION.md`.

## Contents

| Folder | What it holds |
|---|---|
| `data/ripe_atlas_2dec/` | 2 December 2026: pings, traceroutes with hop names, the five-network Dubai control, and the same evening's traceroutes with times |
| `data/ripe_atlas_repeat/` | 10, 13 and 16 December: pings, traceroutes, hop names; two Mombasa probes on 18 December |
| `data/ripe_atlas_28d/` | 25 November to 22 December, four windows a day: 59,980 ping results and 27,166 traceroutes (exchange hops) |
| `data/registries/` | RIPE Atlas anchors and probes; the PeeringDB records of the exchanges and addresses seen |
| `data/cables/` | Cable systems and landings used (topology only); distances from anchors to landings |
| `data/capacity/` | Data-centre capacity by site, with source links |
| `code/` | Analysis scripts, run in order by `run_all.py`; `code/harvest/` holds the scripts that collected the data |
| `results/` | Result tables behind the paper |
| `dataset/` | The released tables D1 to D18, with `manifest.csv` |
| `docs/` | Data dictionary, sources and time windows, verification record |

`MANIFEST.csv` lists every file with its size and SHA-256. Terms of use are in `LICENCES.md`.

## Read this before reusing the data

- **Nothing here is simulated.** Three kinds of value are not measurements, and they are labelled: declared rules (the
  200 ms threshold, the reach distance), the swept latency offset in the bias table, and part of the capacity compilation.
- **Capacity is compiled, not measured.** Ten small sites (8.0 of 410.3 MW) rest on the starting list alone. For two of
  them (0.4 MW) that list carries an assumed value, and for one (1.05 MW) an estimate from floor area. They have an
  empty `source` in `ADC_reconciled.csv`.
- **Path diversity counts are not guaranteed lower bounds.** An exchange that a traceroute does not show can make two
  paths look independent. Whether paths share a cable is unknown.
- **A pass is a candidate connection in a city.** It combines different anchors in different networks.

"""Revision 1: add recovered 2 December trace times and co-occurrence slots to the case table (run after r1_analyses.py).
Inputs come from r1_ext28_analysis.py, which reads the recovered 2 December traceroutes."""
from pathlib import Path
import datetime as dt
import pandas as pd
OUT = Path(__file__).resolve().parent / "results" / "rev1"
C = pd.read_csv(OUT / "case_table_2dec.csv").drop(columns=["trace_time_window"], errors="ignore")
C = C[[c for c in C.columns if c not in ("traces_18_24utc", "traces_with_label", "label_t_first", "label_t_last",
                                         "ping_time_window", "slots_two_labelled_together", "simultaneity", "single_facility_evidence")]]
R = pd.read_csv(OUT / "ext_trace_times_2dec_labelled.csv"); S = pd.read_csv(OUT / "ext_cooccurrence_2dec.csv")
C = C.merge(R, on=["gateway", "probe"], how="left").merge(S[["city", "gateway", "slots_two_labelled_together"]], on=["city", "gateway"])
f = lambda t: dt.datetime.fromtimestamp(int(t), dt.timezone.utc).strftime("%H:%M")
C["trace_time_window"] = [f"{f(a)}-{f(b)} UTC ({w}/{n} traces carry the label)" for a, b, w, n in
                          zip(C.label_t_first, C.label_t_last, C.traces_with_label, C.traces_18_24utc)]
C["ping_time_window"] = [f"{f(a)}-{f(b)} UTC" for a, b in zip(C.ping_t_first, C.ping_t_last)]
C["simultaneity"] = "verified: >=2 labelled attachments co-occur in a 15-min slot within the ping span"
C["single_facility_evidence"] = "none: attachments are different anchors in different networks"
assert C.traces_with_label.notna().all() and (C.slots_two_labelled_together >= 1).all() and len(C) == 23
C.to_csv(OUT / "case_table_2dec.csv", index=False); print("case table: 23 rows, all with recovered trace times")

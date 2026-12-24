# Paper A brief vs. what was done (19 Dec 2026)

The brief targets `manuscript_v10`. Paper 1 was built from `v12`, which already contains the v11–v12 fixes (M4, M7, the
Formoso answer, the bias table), so most items were met before this pass. This pass (`manuscript/revise_p1b.py`,
applied after `build_p1.py`) closed the gaps marked FIXED.

| Brief item | Status | Note |
|---|---|---|
| Move out §7 supply model, cost tables, 48.7 / 199.5 | SAME | Moved to `paper2/`; a script checks that none of these appears in Paper 1 |
| Move out the SMR and stranded-energy framing and keyword | SAME | Keywords replaced |
| Move out the land metrics (Nøland) | SAME | Moved to Paper 2, §"Land metrics" |
| Keep §1–§6 in full, the rarefaction, the 0.82 / 0.22 correlation | SAME | |
| Mombasa as a coverage note | FIXED | Now labelled "a coverage note, not a result" |
| Title names the destination network AND exchange-country diversity | FIXED | *Destination Network and Transit-Country Diversity: IP-Layer Pre-Screening of Compute Hubs in Nigeria, Kenya and South Africa* (16 words). It keeps your term "transit country", which is defined as the European exchange country; swapping in "Exchange-Country" is a one-word change. |
| Abstract spine (1)–(4) in order, with 0.7 / 21.6 / 14.6 % | FIXED | The previous abstract gave only the 22 % figure |
| Both bias directions in the abstract | FIXED | Previously missing |
| No monetary headline | SAME | |
| Closing implication paragraph (mask replaces distance-to-landing; hazard named) | FIXED | Now its own paragraph in the Conclusion |
| M4: /16 overlap and "European network diversity UNTESTED" in the gateway-table caption | SAME | Carried from v12 |
| M4: per-ASN Dubai as a declared frontier sensitivity | SAME | §6.5 and Table 8 (frontier counts, single anchor / any-network) |
| M3: lead with pair-weighted 45 / 26 % (18 / 10 % unweighted); per-city count as a bound | FIXED | The capacity section used to lead with 320 MW (78 %) per node; this is now called an upper bound. The abstract no longer leads with 93–373 MW. 44.5 % and 26.4 % were recomputed from `m4_pair_thresholds.csv` × `node_it_mw.csv`. |
| M3: Nairobi only via Lisbon, Lagos only via Amsterdam, wherever a node qualifies | FIXED | Abstract, §6.3, §6.6, §6.7, Conclusion; every node-level two-path claim now names its gateway |
| M7: two-row bias-direction table | SAME, plus one | Table 15 has the two rows plus a third (evening windows), kept because time of day is a known limit |
| M7: Formoso answered, not only cited | SAME | §3.1 justifies Atlas for this question (anchors at exchanges show the European exchange hops) and bounds the two parts that apply |
| The 8-node denominator next to every node count | FIXED | §6.3, §6.6, §6.7, Table 7 caption, abstract, conclusion |
| Rarefaction next to each claim that a node lacks diversity | FIXED | Abuja, Kano (both places) and Gqeberha now carry the vantage-limit caveat |

**Kept from Paper 1 that the brief does not ask for:**
- the dataset framing (records D1–D11, technical validation, usage rules);
- the transit-country concentration result (UK closure);
- the SUSCOM sustainability framing.

None conflicts with the brief.

**Checks:**
- 27 pp.; 0 undefined references.
- Abstract 245 words; highlights ≤ 84 characters.
- `p1_export_dataset.py` assertions are unchanged and pass.
- No "48.7", "199.5", "million USD", "SMR" or "stranded" anywhere in Paper 1.

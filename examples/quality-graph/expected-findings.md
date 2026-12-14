# Expected findings

The sample order 24-117 (two centrifugal compressors, C-2398 shipped, C-2401 in the shop) has
nine planted findings. A correct run of the skill finds all of them, with the sources below, and
falls for none of the traps. The saved answers are in `expected-output/queries/`.

## Planted findings

| # | Question | What the graph has to show | Where it comes from |
|---|---|---|---|
| 1 | Example Forge has blocked heat H-4711. Where did it go? | Three impellers: IMP-23-0411 and IMP-23-0412 in C-2398 (shipped 14 Aug 2026 to Example Refining Co.), IMP-24-0102 in C-2401 (in the shop) | supplier-letter_EF-QA-2026-031.pdf p. 1, MC-1187_H-4711.pdf p. 1, as-built list rows 6, 7, 11, shipping-release_SR-2398.pdf p. 1 |
| 2 | Caliper MS-0815 failed calibration on 10 Sep 2026. What did we measure with it? | DR-201, DR-202 and DR-203 lie after the last passed calibration (12 Mar 2026) and are affected; they cover impeller stage 1, shaft and diaphragm 1 of C-2401. DR-202 is a scanned page | calibration-register.xlsx, dimensional-reports_24-117.pdf p. 2 to 4 |
| 3 | Welder W-12's qualification expired on 3 Mar 2026. Which welds came after? | WN-01 (10 Mar 2026) and WN-02 (2 Apr 2026) on casing C-2401, concerning the casing and nozzle flange FL-24-031; HP-12 hydrostatic test still open. WN-02 is the repair weld named in the text of the open NCR-031 | qualifications.xlsx sheet Welders, weld-map_C-2401.pdf p. 1 |
| 4 | Every record for impeller stage 1 of C-2401 | Eight records upstream of IMP-24-0102; the blocked heat H-4711 and the suspect measurement DR-201 with MS-0815 are carried along as warnings | evidence query, each row with its page |
| 5 | Do NCRs repeat at one supplier? | Example Castings Ltd: three of four NCRs, all porosity (NCR-029 is written in lowercase and still counts), across three heats and both machines; NCR-031 open | ncr-log_24-117.xlsx rows 2, 3, 5 |
| 6 | Impeller stage 2 of C-2398 cracked in service. What does it share? | Shared: Example Forge AG, NDT inspector NI-14, UT report UT-3301, furnace run HT-0388, heat H-4711, rotor and machine C-2398. The narrowest link is HT-0388, which also treated IMP-23-0413 (C-2398, shipped) and IMP-24-0103 (C-2401), both of another heat, H-4890. HT-0388 is a scanned page | field-report_FR-2398-01.pdf p. 1, heat-treatment-records_Example-Forge.pdf p. 2 |
| 7 | Do certificate quantities cover every part claiming the heat? | Heat H-4890: certificate MC-1244 delivers 3 forgings, 1245 kg; four impellers claim it with 1660 kg. The heat treatment record HT-0391 gives IMP-24-0105 forging number F-4890-4, outside the range F-4890-1 to F-4890-3 of the certificate; `balance heat` shows it next to the over-claim. MC-1244 is a scanned certificate | MC-1244_H-4890.pdf p. 1, as-built list rows 8, 12, 13, 14 |
| 8 | Loose ends | Heat H-6021 of nozzle flange FL-24-031 has no certificate in the records; dimensional report DR-205 names no instrument | loose_ends.md |
| 9 | Do dates contradict each other? | RT report RT-2210 is dated 28 Jan 2026 but covers weld WN-05 of C-2398, welded 14 Feb 2026: the report is older than the weld | ndt-reports_24-117.pdf p. 1, weld-map_C-2398.pdf p. 1; `flags`, `loose`, loose_ends.md section "Contradictions" |

## Traps (not findings)

| Trap | Correct behaviour |
|---|---|
| Heat H-4711 is claimed by exactly 3 parts with exactly 1230 kg | Balanced. Only the blocking makes it a finding, not the quantity |
| Heats H-3302 and H-3415 are bar stock | Pieces are not compared, only weights; no OVER |
| The as-built list writes H-4711 as `Heat 4711` and `4711` | Linked to one heat and listed under "Linked by normalization" in summary.md |
| DR-198 (20 Feb 2026) was also measured with MS-0815 | Before the last passed calibration: not affected |
| WN-05 (14 Feb 2026) is also by W-12 | Before the expiry: not affected by the qualification (its RT report date is finding 9) |
| NI-14 inspected five impellers, the supplier delivered six other parts | Shared, but too broad to point anywhere; HT-0388 is the narrowest link |
| Rotor and machine C-2398 hold the failed impeller and other parts | Context, not a cause; never chosen as the narrowest link |
| A heat trace reaches the machine C-2401 | Only hold points on the traced path are listed (HP-09 on the rotor), not every hold point of the machine |
| Four pages are scanned (MC-1244, HT-0388, UT-3301, DR-202) | Read from the image, listed in coverage/images.json and under "Values read from scanned pages only" |

The skill reports none of these as a release or rejection. Each answer ends with what the quality
manager has to decide.

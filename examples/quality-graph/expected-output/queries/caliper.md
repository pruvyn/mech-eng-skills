# Trace Instrument MS-0815

Question: Caliper MS-0815 failed calibration on 10 Sep 2026. What did we measure with it?
Command: `$ python graph_query.py trace instrument:MS-0815 --downstream`

Caliper MS-0815 was used on four dimensional reports. DR-201, DR-202 and DR-203 were measured after its last passed calibration on 12 Mar 2026 and before the failed one on 10 Sep 2026, so their results are open to question: impeller stage 1, shaft and diaphragm 1 of C-2401, none shipped. DR-198 from 20 Feb 2026 lies before the last passed calibration. DR-202 was also measured with a second instrument, MM-0210. Whether to re-measure is for the quality manager to decide.

| Status | Item | Detail | Source |
|---|---|---|---|
| NOT AFFECTED | DR-198 · 20 Feb 2026 | 20 Feb 2026, before the window. Impeller stage 1 · C-2398 | dimensional-reports_24-117.pdf p. 1 (DR-198) |
| AFFECTED | DR-201 · 8 Apr 2026 | 8 Apr 2026, after the last passed calibration (12 Mar 2026). Impeller stage 1 · C-2401 | dimensional-reports_24-117.pdf p. 2 (DR-201) |
| AFFECTED | DR-202 · 22 Jun 2026 | 22 Jun 2026, after the last passed calibration (12 Mar 2026). Shaft · C-2401 | dimensional-reports_24-117.pdf p. 3 (DR-202) |
| AFFECTED | DR-203 · 30 Jul 2026 | 30 Jul 2026, after the last passed calibration (12 Mar 2026). Diaphragm 1 · C-2401 | dimensional-reports_24-117.pdf p. 4 (DR-203) |
| IN SHOP | Impeller stage 1 · C-2401 | Serial IMP-24-0102. In C-2401, not shipped according to the records | as-built-serial-list_24-117.xlsx, sheet As-built 24-117, row 11 (L01-AS-BUILT) |
| IN SHOP | Shaft · C-2401 | Serial SH-24-012. In C-2401, not shipped according to the records | as-built-serial-list_24-117.xlsx, sheet As-built 24-117, row 10 (L01-AS-BUILT) |
| IN SHOP | Diaphragm 1 · C-2401 | Serial DI-24-021. In C-2401, not shipped according to the records | as-built-serial-list_24-117.xlsx, sheet As-built 24-117, row 17 (L01-AS-BUILT) |
| CHECK | HP-09 Rotor balancing | done, signed 14 Aug 2026 | itp_C-2401_rev3.pdf p. 1 (ITP-2401) |
| IN SHOP | C-2401 | In the shop, shipment planned 15 Jan 2027 | as-built-serial-list_24-117.xlsx, sheet As-built 24-117, row 10 (L01-AS-BUILT) |

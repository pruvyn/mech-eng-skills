# Evidence for IMP-24-0102

Question: The customer wants every record for impeller stage 1 of C-2401.
Command: `$ python graph_query.py evidence part:IMP-24-0102`

Impeller stage 1 of C-2401 (serial IMP-24-0102) has eight records behind it: certificate MC-1187 for heat H-4711 from Example Forge AG, heat treatment HT-0387, UT report UT-3355 by NI-14 and dimensional report DR-201 with caliper MS-0815. Three of them carry a warning that belongs in the package: heat H-4711 is blocked by the supplier (supplier letter EF-QA-2026-031), DR-201 was measured after the last passed calibration of MS-0815, and MS-0815 failed calibration on 10 Sep 2026 (calibration register row 8).

| Status | Item | Detail | Source |
|---|---|---|---|
| RECORD | Certificate 3.1 MC-1187 | EN 10204 3.1 heat H-4711 X3CrNiMo13-4 (1.4313) | MC-1187_H-4711.pdf p. 1 |
| RECORD | Heat H-4711 | X3CrNiMo13-4 | MC-1187_H-4711.pdf p. 1 |
| WARNING | Heat H-4711 | Blocked by Example Forge AG on 8 Sep 2026: impact energy below the order requirement in a retest of retained samples | supplier-letter_EF-QA-2026-031.pdf p. 1 |
| RECORD | Supplier Example Forge AG |  | MC-1187_H-4711.pdf p. 1 |
| RECORD | Heat treatment HT-0387 | furnace F2 18 Nov 2025 Quench and temper | heat-treatment-records_Example-Forge.pdf p. 1 (HT-0387) |
| RECORD | NDT report UT-3355 · 8 Dec 2025 | UT Accepted | ndt-reports_24-117.pdf p. 5 (UT-3355) |
| RECORD | NDT inspector NI-14 R. Albers | UT level 2, valid until 15 May 2027 | qualifications.xlsx, sheet NDT personnel, row 3 (L03-NDT-PERSONNEL) |
| RECORD | Dim. report DR-201 · 8 Apr 2026 | within tolerance | dimensional-reports_24-117.pdf p. 2 (DR-201) |
| WARNING | Dim. report DR-201 · 8 Apr 2026 | Measured with MS-0815 on 8 Apr 2026, after its last passed calibration (12 Mar 2026); MS-0815 failed calibration on 10 Sep 2026 | dimensional-reports_24-117.pdf p. 2 (DR-201) |
| RECORD | Instrument MS-0815 caliper | Caliper 0-300 mm | calibration-register.xlsx, sheet Register, row 2 (L04-CALIBRATION) |
| WARNING | Instrument MS-0815 caliper | Failed calibration on 10 Sep 2026, last passed calibration 12 Mar 2026 | calibration-register.xlsx, sheet Register, row 8 (L04-CALIBRATION) |
| CONTEXT | Assembly Rotor C-2401 |  | as-built-serial-list_24-117.xlsx, sheet As-built 24-117, row 10 (L01-AS-BUILT) |
| CONTEXT | ITP hold point HP-09 Rotor balancing | done, signed 14 Aug 2026 | itp_C-2401_rev3.pdf p. 1 (ITP-2401) |
| CONTEXT | Machine C-2401 | In the shop, shipment planned 15 Jan 2027 | as-built-serial-list_24-117.xlsx, sheet As-built 24-117, row 10 (L01-AS-BUILT) |
| CONTEXT | ITP hold point HP-15 Mechanical run test | open | itp_C-2401_rev3.pdf p. 1 (ITP-2401) |

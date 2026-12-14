# Common cause for IMP-23-0412

Question: Impeller stage 2 of C-2398 cracked in service. What does it share with other parts?
Command: `$ python graph_query.py common IMP-23-0412`

The cracked impeller (stage 2 of C-2398, IMP-23-0412) shares seven nodes with other parts. Supplier, UT inspector, rotor and machine are shared widely and point nowhere in particular. The narrowest link is furnace run HT-0388: it also treated impeller stage 3 of C-2398 (shipped, same machine) and impeller stage 2 of C-2401 (in the shop), both from heat H-4890, not H-4711. UT report UT-3301 also covers impellers 1 and 3 of C-2398. If heat treatment is a suspected cause, the two impellers of HT-0388 in two machines share it; the heat alone would point to H-4711 only. The graph shows shared history, not the cause.

| Status | Item | Detail | Source |
|---|---|---|---|
| FAILED | Impeller stage 2 · C-2398 | Field failure 2 Nov 2026: crack of about 14 mm at the blade root, found by borescope inspection at 1,920 operating hours | field-report_FR-2398-01.pdf p. 1 |
| 6 OTHER | Supplier Example Forge AG | Shared with 6 other part(s): Impeller stage 1 · C-2398 (IMP-23-0411, shipped), Impeller stage 3 · C-2398 (IMP-23-0413, shipped), Impeller stage 1 · C-2401 (IMP-24-0102), Impeller stage 2 · C-2401 (IMP-24-0103), Impeller stage 3 · C-2401 (IMP-24-0104), Impeller stage 4 · C-2401 (IMP-24-0105). Machines: C-2398, C-2401 | MC-1187_H-4711.pdf p. 1 |
| 4 OTHER | NDT inspector NI-14 R. Albers | Shared with 4 other part(s): Impeller stage 1 · C-2398 (IMP-23-0411, shipped), Impeller stage 3 · C-2398 (IMP-23-0413, shipped), Impeller stage 1 · C-2401 (IMP-24-0102), Impeller stage 2 · C-2401 (IMP-24-0103). Machines: C-2398, C-2401. Heats of the other parts: H-4711, H-4890 | qualifications.xlsx, sheet NDT personnel, row 3 (L03-NDT-PERSONNEL) |
| 4 OTHER | Machine C-2398 | Shared with 4 other part(s): Casing · C-2398 (CS-23-019, shipped), Impeller stage 1 · C-2398 (IMP-23-0411, shipped), Impeller stage 3 · C-2398 (IMP-23-0413, shipped), Shaft · C-2398 (SH-23-077, shipped). Machines: C-2398. Heats of the other parts: H-3302, H-4711, H-4890, H-5120 | shipping-release_SR-2398.pdf p. 1 |
| 3 OTHER | Assembly Rotor C-2398 | Shared with 3 other part(s): Impeller stage 1 · C-2398 (IMP-23-0411, shipped), Impeller stage 3 · C-2398 (IMP-23-0413, shipped), Shaft · C-2398 (SH-23-077, shipped). Machines: C-2398. Heats of the other parts: H-3302, H-4711, H-4890 | as-built-serial-list_24-117.xlsx, sheet As-built 24-117, row 5 (L01-AS-BUILT) |
| 2 OTHER | Heat treatment HT-0388 | Shared with 2 other part(s): Impeller stage 3 · C-2398 (IMP-23-0413, shipped), Impeller stage 2 · C-2401 (IMP-24-0103). Machines: C-2398, C-2401. Heats of the other parts: H-4890 | heat-treatment-records_Example-Forge.pdf p. 2 (HT-0388) |
| 2 OTHER | NDT report UT-3301 · 5 Dec 2025 | Shared with 2 other part(s): Impeller stage 1 · C-2398 (IMP-23-0411, shipped), Impeller stage 3 · C-2398 (IMP-23-0413, shipped). Machines: C-2398. Heats of the other parts: H-4711, H-4890 | ndt-reports_24-117.pdf p. 4 (UT-3301) |
| 2 OTHER | Heat H-4711 | Shared with 2 other part(s): Impeller stage 1 · C-2398 (IMP-23-0411, shipped), Impeller stage 1 · C-2401 (IMP-24-0102). Machines: C-2398, C-2401 | MC-1187_H-4711.pdf p. 1 |

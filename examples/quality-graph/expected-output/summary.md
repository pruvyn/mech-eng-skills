# Quality graph: summary

Orders: 24-117. 33 documents in 20 files, 33 pages and list sheets. 77 nodes, 123 links.

Coverage: every identifier candidate on the PDF pages is recorded or dismissed with a reason; every scanned page is marked as read.

## Nodes by type

| Type | Nodes | With own record | Only named by others |
|---|---|---|---|
| Supplier | 3 | 0 | 3 |
| Certificate | 7 | 7 | 0 |
| Heat | 8 | 7 | 1 |
| Part | 14 | 14 | 0 |
| Assembly | 5 | 5 | 0 |
| Machine | 2 | 2 | 0 |
| ITP hold point | 3 | 3 | 0 |
| Welder | 3 | 3 | 0 |
| WPS | 2 | 0 | 2 |
| NDT inspector | 2 | 2 | 0 |
| Weld | 5 | 5 | 0 |
| NDT report | 6 | 6 | 0 |
| Heat treatment | 3 | 3 | 0 |
| NCR | 4 | 4 | 0 |
| Dim. report | 6 | 6 | 0 |
| Instrument | 4 | 4 | 0 |

## Warnings on nodes

Deterministic checks of the script. Each is a point for the quality manager, not a decision.

| Status | Node | Finding | Source |
|---|---|---|---|
| AFFECTED | Heat H-4890 | certificate delivered 3 pcs, 4 parts claim the heat; certificate delivered 1245 kg, parts claim 1660 kg | MC-1244_H-4890.pdf p. 1 |
| AFFECTED | Instrument MS-0815 | Failed calibration on 10 Sep 2026, last passed calibration 12 Mar 2026 | calibration-register.xlsx, sheet Register, row 8 (L04-CALIBRATION) |
| AFFECTED | Part IMP-23-0412 | Field failure 2 Nov 2026: crack of about 14 mm at the blade root, found by borescope inspection at 1,920 operating hours | field-report_FR-2398-01.pdf p. 1 |
| AFFECTED | Heat H-4711 | Blocked by Example Forge AG on 8 Sep 2026: impact energy below the order requirement in a retest of retained samples | supplier-letter_EF-QA-2026-031.pdf p. 1 |
| AFFECTED | Weld WN-01 | Welded on 10 Mar 2026 by W-12, qualification valid from 3 Mar 2023 until 3 Mar 2026 | qualifications.xlsx, sheet Welders, row 3 (L02-WELDERS) |
| AFFECTED | Weld WN-02 | Welded on 2 Apr 2026 by W-12, qualification valid from 3 Mar 2023 until 3 Mar 2026 | qualifications.xlsx, sheet Welders, row 3 (L02-WELDERS) |
| AFFECTED | Welder W-12 | Qualification expired 3 Mar 2026; 2 weld(s) dated after it: WN-01, WN-02 | qualifications.xlsx, sheet Welders, row 3 (L02-WELDERS) |
| CHECK | Dim. report DR-201 | Measured with MS-0815 on 8 Apr 2026, after its last passed calibration (12 Mar 2026); MS-0815 failed calibration on 10 Sep 2026 | dimensional-reports_24-117.pdf p. 2 (DR-201) |
| CHECK | Dim. report DR-202 | Measured with MS-0815 on 22 Jun 2026, after its last passed calibration (12 Mar 2026); MS-0815 failed calibration on 10 Sep 2026 | dimensional-reports_24-117.pdf p. 3 (DR-202) |
| CHECK | Dim. report DR-203 | Measured with MS-0815 on 30 Jul 2026, after its last passed calibration (12 Mar 2026); MS-0815 failed calibration on 10 Sep 2026 | dimensional-reports_24-117.pdf p. 4 (DR-203) |
| CHECK | NDT report RT-2210 | NDT report RT-2210 is dated 28 Jan 2026, before weld WN-05 it covers was welded (14 Feb 2026) | ndt-reports_24-117.pdf p. 1 (RT-2210) |
| CHECK | Weld WN-05 | NDT report RT-2210 is dated 28 Jan 2026, before weld WN-05 it covers was welded (14 Feb 2026) | ndt-reports_24-117.pdf p. 1 (RT-2210) |
| CHECK | NCR NCR-031 | NCR open | ncr-log_24-117.xlsx, sheet NCR log, row 5 (L05-NCR-LOG) |
| CHECK | Part IMP-24-0105 | Part IMP-24-0105 carries forging no. F-4890-4 (heat-treatment-records_Example-Forge.pdf p. 3 (HT-0391)); certificate MC-1244 covers Forging no. F-4890-1 to F-4890-3 for heat H-4890 | heat-treatment-records_Example-Forge.pdf p. 3 (HT-0391) |

## Mass balance per heat

| Status | Heat | Finding | Source |
|---|---|---|---|
| OVER | H-4890 | certificate delivered 3 pcs, 4 parts claim the heat; certificate delivered 1245 kg, parts claim 1660 kg | MC-1244_H-4890.pdf p. 1 |
| NO CERTIFICATE | H-6021 | No certificate in the records; 1 part(s) claim the heat | as-built-serial-list_24-117.xlsx, sheet As-built 24-117, row 16 (L01-AS-BUILT) |

## Linked by normalization

Different printed forms that the script treats as one identifier. Check that each group really is one.

| Type | Printed forms | First source of each |
|---|---|---|
| Heat | `H-4711` = `Heat 4711` = `4711` | `H-4711`: supplier-letter_EF-QA-2026-031.pdf p. 1; `Heat 4711`: as-built-serial-list_24-117.xlsx, sheet As-built 24-117, row 7 (L01-AS-BUILT); `4711`: as-built-serial-list_24-117.xlsx, sheet As-built 24-117, row 11 (L01-AS-BUILT) |

## NOT VERIFIED: from model memory

Nothing. Every value comes from a document.

## Unclear readings

None.

## Values read from scanned pages only

No text layer to check them against. Compare with the page image.

| Document | Page | Value | What |
|---|---|---|---|
| DR-202 (dimensional-reports_24-117.pdf) | 3 | DR-202 | dim_report id |
| DR-202 (dimensional-reports_24-117.pdf) | 3 | SH-24-012 | part reference |
| DR-202 (dimensional-reports_24-117.pdf) | 3 | MM-0210 | instrument reference |
| DR-202 (dimensional-reports_24-117.pdf) | 3 | MS-0815 | instrument reference |
| HT-0388 (heat-treatment-records_Example-Forge.pdf) | 2 | HT-0388 | ht_batch id |
| HT-0388 (heat-treatment-records_Example-Forge.pdf) | 2 | IMP-23-0412 | part reference |
| HT-0388 (heat-treatment-records_Example-Forge.pdf) | 2 | IMP-23-0413 | part reference |
| HT-0388 (heat-treatment-records_Example-Forge.pdf) | 2 | IMP-24-0103 | part reference |
| HT-0388 (heat-treatment-records_Example-Forge.pdf) | 2 | Example Forge AG | supplier reference |
| HT-0388 (heat-treatment-records_Example-Forge.pdf) | 2 | H-4711 | heat reference |
| HT-0388 (heat-treatment-records_Example-Forge.pdf) | 2 | H-4890 | heat reference |
| MC-1244 (MC-1244_H-4890.pdf) | 1 | MC-1244 | certificate id |
| MC-1244 (MC-1244_H-4890.pdf) | 1 | H-4890 | certificate heat |
| MC-1244 (MC-1244_H-4890.pdf) | 1 | Example Forge AG | supplier reference |
| UT-3301 (ndt-reports_24-117.pdf) | 4 | UT-3301 | ndt_report id |
| UT-3301 (ndt-reports_24-117.pdf) | 4 | NI-14 | ndt_inspector reference |
| UT-3301 (ndt-reports_24-117.pdf) | 4 | IMP-23-0411 | part reference |
| UT-3301 (ndt-reports_24-117.pdf) | 4 | IMP-23-0412 | part reference |
| UT-3301 (ndt-reports_24-117.pdf) | 4 | IMP-23-0413 | part reference |

## Documents

| Document | Type | File | Pages / sheet | Entities |
|---|---|---|---|---|
| DR-198 | dimensional_report | dimensional-reports_24-117.pdf | 1 | 1 |
| DR-201 | dimensional_report | dimensional-reports_24-117.pdf | 2 | 1 |
| DR-202 | dimensional_report | dimensional-reports_24-117.pdf | 3 | 1 |
| DR-203 | dimensional_report | dimensional-reports_24-117.pdf | 4 | 1 |
| DR-204 | dimensional_report | dimensional-reports_24-117.pdf | 5 | 1 |
| DR-205 | dimensional_report | dimensional-reports_24-117.pdf | 6 | 1 |
| EF-QA-2026-031 | supplier_notice | supplier-letter_EF-QA-2026-031.pdf | 1 | 1 |
| FR-2398-01 | field_report | field-report_FR-2398-01.pdf | 1 | 1 |
| HT-0387 | heat_treatment_record | heat-treatment-records_Example-Forge.pdf | 1 | 3 |
| HT-0388 | heat_treatment_record | heat-treatment-records_Example-Forge.pdf | 2 | 4 |
| HT-0391 | heat_treatment_record | heat-treatment-records_Example-Forge.pdf | 3 | 3 |
| ITP-2401 | itp | itp_C-2401_rev3.pdf | 1 | 4 |
| L01-AS-BUILT | as_built | as-built-serial-list_24-117.xlsx | As-built 24-117 | 21 |
| L02-WELDERS | welder_qualifications | qualifications.xlsx | Welders | 3 |
| L03-NDT-PERSONNEL | ndt_qualifications | qualifications.xlsx | NDT personnel | 2 |
| L04-CALIBRATION | calibration_register | calibration-register.xlsx | Register | 7 |
| L05-NCR-LOG | ncr_log | ncr-log_24-117.xlsx | NCR log | 4 |
| MC-0870 | material_certificate | MC-0870_H-5120.pdf | 1 | 1 |
| MC-0954 | material_certificate | MC-0954_H-3302.pdf | 1 | 1 |
| MC-1187 | material_certificate | MC-1187_H-4711.pdf | 1 | 1 |
| MC-1201 | material_certificate | MC-1201_H-3415.pdf | 1 | 1 |
| MC-1244 | material_certificate | MC-1244_H-4890.pdf | 1 | 1 |
| MC-1302 | material_certificate | MC-1302_H-5188.pdf | 1 | 1 |
| MC-1310 | material_certificate | MC-1310_H-7004.pdf | 1 | 1 |
| PT-2251 | ndt_report | ndt-reports_24-117.pdf | 3 | 1 |
| RT-2210 | ndt_report | ndt-reports_24-117.pdf | 1 | 1 |
| RT-2240 | ndt_report | ndt-reports_24-117.pdf | 2 | 1 |
| SR-2398 | shipping_release | shipping-release_SR-2398.pdf | 1 | 1 |
| UT-3301 | ndt_report | ndt-reports_24-117.pdf | 4 | 1 |
| UT-3355 | ndt_report | ndt-reports_24-117.pdf | 5 | 1 |
| UT-3362 | ndt_report | ndt-reports_24-117.pdf | 6 | 1 |
| WM-2398 | weld_map | weld-map_C-2398.pdf | 1 | 2 |
| WM-2401 | weld_map | weld-map_C-2401.pdf | 1 | 3 |

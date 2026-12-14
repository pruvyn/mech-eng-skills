# Trace Welder W-12

Question: Welder W-12's qualification expired on 3 Mar 2026. Which welds came after that?
Command: `$ python graph_query.py trace welder:W-12 --downstream`

Welder W-12 made three welds. WN-01 (10 Mar 2026) and WN-02 (2 Apr 2026) on casing C-2401 were made after the qualification expired on 3 Mar 2026; they concern the casing and the nozzle flange of C-2401, which is not shipped, and the hydrostatic test HP-12 is still open. WN-02 is also the repair weld named in the open NCR-031. WN-05 on C-2398 (14 Feb 2026) was made while the qualification was valid, but its RT report RT-2210 is dated 28 Jan 2026, before the weld: a date to clarify. The qualification list shows no renewal.

| Status | Item | Detail | Source |
|---|---|---|---|
| NOT AFFECTED | WN-05 · 14 Feb 2026 | 14 Feb 2026, before the window. Casing · C-2398 | weld-map_C-2398.pdf p. 1 (WM-2398) |
| AFFECTED | WN-01 · 10 Mar 2026 | 10 Mar 2026, after the qualification expired (3 Mar 2026). Casing · C-2401, Nozzle flange DN 300 · C-2401 | weld-map_C-2401.pdf p. 1 (WM-2401) |
| AFFECTED | WN-02 · 2 Apr 2026 | 2 Apr 2026, after the qualification expired (3 Mar 2026). Casing · C-2401 | weld-map_C-2401.pdf p. 1 (WM-2401) |
| IN SHOP | Casing · C-2401 | Serial CS-24-004. In C-2401, not shipped according to the records | as-built-serial-list_24-117.xlsx, sheet As-built 24-117, row 15 (L01-AS-BUILT) |
| IN SHOP | Nozzle flange DN 300 · C-2401 | Serial FL-24-031. In C-2401, not shipped according to the records | as-built-serial-list_24-117.xlsx, sheet As-built 24-117, row 16 (L01-AS-BUILT) |
| CHECK | HP-12 Hydrostatic test | open | itp_C-2401_rev3.pdf p. 1 (ITP-2401) |
| IN SHOP | C-2401 | In the shop, shipment planned 15 Jan 2027 | as-built-serial-list_24-117.xlsx, sheet As-built 24-117, row 10 (L01-AS-BUILT) |

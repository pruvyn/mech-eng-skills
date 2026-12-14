# Trace Heat H-4711

Question: Example Forge has blocked heat H-4711. Where did it go?
Command: `$ python graph_query.py trace 'Heat 4711' --downstream`

Heat H-4711 (certificate MC-1187) went into three impellers: stage 1 and stage 2 of C-2398, which shipped on 14 Aug 2026 to Example Refining Co., and stage 1 of C-2401, which is still in the shop. The two shipped impellers concern the customer; the one in C-2401 can still be checked before shipment. What to do with each part is for the quality manager to decide.

| Status | Item | Detail | Source |
|---|---|---|---|
| SHIPPED | Impeller stage 1 · C-2398 | Serial IMP-23-0411. In C-2398, shipped 14 Aug 2026 to Example Refining Co. | as-built-serial-list_24-117.xlsx, sheet As-built 24-117, row 6 (L01-AS-BUILT) |
| SHIPPED | Impeller stage 2 · C-2398 | Serial IMP-23-0412. In C-2398, shipped 14 Aug 2026 to Example Refining Co. | as-built-serial-list_24-117.xlsx, sheet As-built 24-117, row 7 (L01-AS-BUILT) |
| IN SHOP | Impeller stage 1 · C-2401 | Serial IMP-24-0102. In C-2401, not shipped according to the records | as-built-serial-list_24-117.xlsx, sheet As-built 24-117, row 11 (L01-AS-BUILT) |
| SHIPPED | C-2398 | Shipped 14 Aug 2026 to Example Refining Co. | shipping-release_SR-2398.pdf p. 1 |
| CHECK | HP-09 Rotor balancing | done, signed 14 Aug 2026 | itp_C-2401_rev3.pdf p. 1 (ITP-2401) |
| IN SHOP | C-2401 | In the shop, shipment planned 15 Jan 2027 | as-built-serial-list_24-117.xlsx, sheet As-built 24-117, row 10 (L01-AS-BUILT) |

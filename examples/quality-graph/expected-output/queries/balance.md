# Mass and piece balance per heat

Question: Do the delivered quantities on the certificates cover every part that claims the heat?
Command: `$ python graph_query.py balance heat`

Certificate MC-1244 delivers 3 forgings of heat H-4890 (F-4890-1 to F-4890-3) with 1245 kg, but four impellers claim this heat with 1660 kg together (IMP-23-0413, IMP-24-0103, IMP-24-0104, IMP-24-0105). The heat treatment record HT-0391 gives IMP-24-0105 forging number F-4890-4, outside the range of the certificate, so this part is the one to check first. Heat H-6021 of the nozzle flange FL-24-031 has no certificate in the records. All other heats balance, H-4711 exactly.

| Status | Item | Detail | Source |
|---|---|---|---|
| OVER | Heat H-4890 (MC-1244) | certificate delivered 3 pcs, 4 parts claim the heat; certificate delivered 1245 kg, parts claim 1660 kg. Parts: IMP-23-0413, IMP-24-0103, IMP-24-0104, IMP-24-0105 | MC-1244_H-4890.pdf p. 1 |
| PIECE NO. | Heat H-4890: piece number | Part IMP-24-0105 carries forging no. F-4890-4 (heat-treatment-records_Example-Forge.pdf p. 3 (HT-0391)); certificate MC-1244 covers Forging no. F-4890-1 to F-4890-3 for heat H-4890 | heat-treatment-records_Example-Forge.pdf p. 3 (HT-0391) |
| NO CERT | Heat H-6021 (none) | No certificate in the records; 1 part(s) claim the heat. Parts: FL-24-031 | as-built-serial-list_24-117.xlsx, sheet As-built 24-117, row 16 (L01-AS-BUILT) |
| BALANCED | Heat H-3302 (MC-0954) | pieces not compared (bar is stock material, cut into parts). Parts: SH-23-077 | MC-0954_H-3302.pdf p. 1 |
| BALANCED | Heat H-3415 (MC-1201) | pieces not compared (bar is stock material, cut into parts). Parts: SH-24-012 | MC-1201_H-3415.pdf p. 1 |
| BALANCED | Heat H-4711 (MC-1187) | delivered 3 pcs, 1230 kg; claimed by 3 part(s), 1230 kg. Parts: IMP-23-0411, IMP-23-0412, IMP-24-0102 | MC-1187_H-4711.pdf p. 1 |
| BALANCED | Heat H-5120 (MC-0870) | delivered 1 pcs, 2900 kg; claimed by 1 part(s), 2850 kg. Parts: CS-23-019 | MC-0870_H-5120.pdf p. 1 |
| BALANCED | Heat H-5188 (MC-1302) | delivered 1 pcs, 2910 kg; claimed by 1 part(s), 2870 kg. Parts: CS-24-004 | MC-1302_H-5188.pdf p. 1 |
| BALANCED | Heat H-7004 (MC-1310) | delivered 2 pcs, 770 kg; claimed by 2 part(s), 760 kg. Parts: DI-24-021, DI-24-022 | MC-1310_H-7004.pdf p. 1 |

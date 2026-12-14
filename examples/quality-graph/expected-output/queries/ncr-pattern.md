# NCR pattern by supplier

Question: Do NCRs repeat at one supplier?
Command: `$ python graph_query.py pattern ncr --by supplier`

Three of the four NCRs are porosity on castings from Example Castings Ltd (NCR-027, NCR-029, NCR-031), across both machines and three different heats; NCR-031 is still open. The fourth, NCR-030, is a surface indication at Example Forge AG. The recurrence across heats points at the supplier's process rather than one melt; whether to escalate is for the quality manager.

| Status | Item | Detail | Source |
|---|---|---|---|
| RECURRING | Example Castings Ltd | 3 of 4 NCRs: NCR-027 (porosity), NCR-029 (porosity), NCR-031 (porosity). Machines: C-2398, C-2401; heats: H-5120, H-5188, H-7004 | ncr-log_24-117.xlsx rows 2, 3, 5 |
| SINGLE | Example Forge AG | 1 of 4 NCRs: NCR-030 (surface indication). Machines: C-2401; heats: H-4890 | ncr-log_24-117.xlsx row 4 |
| NO NCR | Example Steel Mills | No NCR in the records |  |

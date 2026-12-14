---
name: quality-graph
description: Turns the quality records of a mechanical engineering order (material certificates, heat treatment records, weld maps, welder and NDT qualifications, NDT reports, dimensional reports, calibration register, as-built serial list or BOM, NCR log, ITP, shipping release) into one linked, queryable graph, answers traceability questions in plain language with document and page for every answer, and renders an interactive, animated HTML viewer. Use when the user asks where a blocked or suspect heat went, what was measured with an instrument that failed calibration, which welds a welder made after the qualification expired, what a failed part shares with other parts (common cause), whether certificate quantities cover all parts claiming a heat (mass balance), whether NCRs repeat at a supplier, or wants every record behind one part. Also when the user wants to connect, link or visualize quality records of an order.
---

# Quality graph

Link every certificate, heat, part, weld, test and NCR of an order into one graph, then answer
questions on it. You read the documents and write what they say into record files. Python does all
linking, counting, date comparisons and checks, and writes every output. Nothing is linked by
judgement.

Four rules, without exception:

- **Every fact carries its source.** Each node and each link points to the document and page (or
  sheet and row) it came from. An answer without a source is not an answer.
- **Unreadable stays unclear.** A value you cannot read with certainty is recorded as you read it
  and marked `unclear`, or left `null`. Never a guess presented as a reading.
- **Memory is marked.** Anything you add from your own knowledge, not from a document, is marked
  `model_memory`. The outputs report it as NOT VERIFIED.
- **No release decision.** The graph shows what the records say. It never releases, accepts,
  rejects or approves anything, and you do not either. That decision belongs to the quality manager.

Read `references/schema.md` before the first record file.

## What you need from the user

A folder with the quality records of one order, as PDF and Excel:

| Needed for | Records |
|---|---|
| Any question | as-built serial list or BOM with serial, machine, heat (Excel). Without it no part links to a machine |
| Material questions | material certificates, supplier notices |
| Welding questions | weld maps, welder qualification list, NDT reports, NDT personnel list |
| Measurement questions | dimensional reports, calibration register |
| NCR patterns | NCR log |
| Shipped or not | shipping releases, ITP |

Ask for the as-built list first if it is missing. Word files: ask the user to save them as PDF.
Identifiers must be printed on the documents: a dimensional report that names no instrument cannot
link to one, and the graph lists it as a loose end instead.

## Workflow

Work in `qg_work/` next to the records. Scripts are in `scripts/` of this skill and need Python
3.10 or newer.

### 1. Set up

```bash
python3 -m venv qg_work/.venv
qg_work/.venv/bin/pip install -r <skill>/scripts/requirements.txt
```

On Windows the interpreter is `qg_work\.venv\Scripts\python`. Below, `py` stands for it.

### 2. Read the Excel lists by script

```bash
py <skill>/scripts/read_lists.py qg_work as-built.xlsx --kind as_built --id L01-AS-BUILT --order 24-117
py <skill>/scripts/read_lists.py qg_work qualifications.xlsx --kind welder_qualifications --sheet Welders --id L02-WELDERS
py <skill>/scripts/read_lists.py qg_work qualifications.xlsx --kind ndt_qualifications --sheet "NDT personnel" --id L03-NDT
py <skill>/scripts/read_lists.py qg_work calibration-register.xlsx --kind calibration_register --id L04-CAL
py <skill>/scripts/read_lists.py qg_work ncr-log.xlsx --kind ncr_log --id L05-NCR
```

Each call prints which column became which field. Check it: if a column was missed, run again with
`--map heat="Melt no."` or `--header-row 4`. Never retype a list by hand.

### 3. Extract the PDFs

```bash
py <skill>/scripts/extract_text.py qg_work certificates/MC-1187.pdf --id F01
py <skill>/scripts/extract_text.py qg_work weld-map_C-2401.pdf --id F02
```

One call per PDF, each with its own short id. It writes the text of every page and lists every
identifier-like token on every page as a candidate in `qg_work/text/batches/`. It names the pages
without a text layer: those are scans and must be read from the image.

### 4. Write the record files

For every PDF document, write `qg_work/records/<document number>.json` as in
`references/schema.md`, and `qg_work/order.json`. Record every identifier the page prints: heat,
serial, weld number, welder stamp, instrument number, report number, with the PDF page.

Look at tables as images before you trust the text order:

```bash
py <skill>/scripts/render_pages.py weld-map_C-2401.pdf qg_work/pages/F02 --pages 1
py <skill>/scripts/crop.py qg_work/pages/F02 1 0.05 0.30 0.95 0.65 --header 0.26 0.30
```

`render_pages.py` writes `page_001.png` (overview with a height scale on the left edge),
`page_001_full.png` and the text layer straight into `qg_work/pages/F02/`; `crop.py` reads from the
same folder. Read a table in as few images as possible: one crop over the whole table width with
`--header` set to the header row, and for a table longer than about 25 rows add `--split 2` or
`--split 3`, which cuts it into bands that each carry the header. Do not crop row by row. For any
code of your own that opens a PDF, use `import pymupdf`, never `import fitz`: the old name prints a
deprecation notice.

Read every scanned page completely from the image, enlarged, and list it in
`coverage/images.json`. Copy values as printed: do not correct `Heat 4711` to `H-4711`. The script
links printed variants itself and lists every such link, so a person can see it.

Then work through the candidate batches: each candidate you did not record is either recorded
now, marked `recorded_in` another document, or dismissed with a reason in `coverage/<batch>.json`
or a rule in `coverage/rules.json`.

**Large packages.** Above about 150 pages, split by document group (certificates; welding and NDT;
measurements; ITP and release). Give each subagent this skill, its files and its batches. Each
writes only its own record and coverage files, with document numbers as ids, so nothing clashes.
You read the as-built list and the weld maps yourself.

### 5. Build

```bash
py <skill>/scripts/build_graph.py qg_work
```

It stops with the file and entry named if a record file is malformed: fix it and run again. It
writes into `qg_work/output/`:

| File | What it is |
|---|---|
| `graph.json` | All nodes and links, each with its sources, plus flags, loose ends, coverage |
| `summary.md` | Counts, flags (blocked heat, failed calibration, expired qualification, mass balance, open NCR), identifiers linked by normalization, values read from scans only |
| `loose_ends.md` | What could not be linked: named but not recorded, heat without certificate, report without instrument, weld without welder or required NDT. Plus contradictions: an NDT report dated before its weld, a record dated after its machine shipped, an NCR closed before it was raised, a piece number outside the range of its certificate |

Read `summary.md`. If it starts with COVERAGE INCOMPLETE, finish `coverage/open.md` first. Every
value it lists as "not found on its page" is most likely your typing error: check the page.
For several orders, build each in its own folder and merge with `--add <other qg_work>`.

### 6. Answer questions

Translate each question of the user into one subcommand. Save it, so it becomes a tab in the viewer:

| The user asks | Command |
|---|---|
| Heat H-4711 is blocked. Where did it go? | `trace "H-4711" --downstream` |
| Where did this part's material come from? | `trace part:IMP-24-0102 --upstream` |
| Caliper MS-0815 failed calibration. What did we measure with it? | `trace instrument:MS-0815 --downstream` |
| Welder W-12's qualification expired. Which welds came after? | `trace welder:W-12 --downstream` |
| Which reports did inspector NI-14 sign from a given date on? | `trace ndt_inspector:NI-14 --downstream --since 2025-12-01` |
| Which parts went through furnace run HT-0388? | `trace ht_batch:HT-0388 --downstream` |
| The customer wants every record for one part | `evidence part:IMP-24-0102` |
| A part failed in service. What does it share with others? | `common IMP-23-0412` |
| Do certificate quantities cover all parts claiming a heat? | `balance heat` |
| Do NCRs repeat at one supplier, cause or part type? | `pattern ncr --by supplier` |
| What is this tag? | `show MS-0815`, `find 4711` |
| Is anything wrong in the package? Any welder expired? One caliper failed, which one? | `flags` |
| What could not be linked? Do dates or piece numbers contradict each other? | `loose` |

A general question names no subject. Run `flags` first: it lists every blocked heat, failed
calibration, expired qualification, field failure, open NCR, over-claimed heat and contradiction,
each with its source and the command to follow it up (`Next: trace instrument:MS-0815 --downstream`).
Then run that command for the subject the user means.

```bash
py <skill>/scripts/graph_query.py qg_work trace instrument:MS-0815 --downstream \
   --save caliper --tab "Instrument out of tolerance" --question "Caliper MS-0815 failed calibration. What did we measure with it?"
```

For an instrument or a welder, `trace` takes the date window from the graph by itself (after the
last passed calibration; after the qualification expired). Read the result, then write the answer
in plain language into the saved result:

```bash
py <skill>/scripts/graph_query.py qg_work answer caliper "Three reports were measured after the last passed calibration ..."
```

The answer states what the records show and where, names what is shipped and what is still in the
shop, and ends with what a person has to check. It never says a part is fine or must be scrapped.

### 7. Viewer

```bash
py <skill>/scripts/render_viewer.py qg_work --pdfs <records folder>
```

Writes `qg_work/output/viewer.html`: one file, no internet needed, opens by double click. First tab
"How it was built": small thumbnails of up to 12 record pages (scans marked), then a few pages with
the identifiers highlighted, which fly into the graph.
Then one tab per saved question, each in the view that fits it: a flow for a trace, a time axis for
a date window, a radial view for a common cause, a filling container for the mass balance, a matrix
for NCR patterns, a tree for the evidence of a part. A last tab "Loose ends" is added by itself from
`loose_ends.md` and the contradictions; no query is needed for it. "Play all" runs everything in sequence, made
for a screen recording at 1920x1080 or 1080x1350. Hovering a node shows its source page. Above 400
nodes the overview shows dots and each question only its own subgraph; the search box finds any tag.

### 8. Hand over

Tell the user, briefly: number of documents, pages, nodes and links; each answer with its sources;
the flags and loose ends; values from scans only and anything unclear or from memory; where the
viewer is. Say plainly that the graph does not decide anything about release.

## Limits

- IDs that an NCR log names in its free text (a repair weld `WN-02` in the description) are linked by
  script and marked "named in NCR text". Free text of other documents is not searched.
- Links exist only where an identifier is printed. A missing serial on a report is a loose end, not
  an inferred link.
- Normalization joins printed variants of the same id (prefix words, spaces, dashes, a leading H on
  heat numbers). It never joins two different ids, so `4711` and `4171` stay two heats; check
  "near match" hints in `loose_ends.md`.
- The mass balance compares pieces only for forgings and castings; for bar, plate and pipe only the
  weight, and only if the as-built list gives raw weights.
- Dates must be on the records. A report without a date is not placed in any window.
- Without the lists (as-built, qualifications, calibration register) the matching questions cannot
  be answered: say which list is missing.
- The graph reflects the records it was given. A record not in the folder is not in the graph.

## Example

`examples/quality-graph/` holds a fictitious order with planted findings, the expected outputs and
the expected viewer. `expected-findings.md` lists what a correct run finds.

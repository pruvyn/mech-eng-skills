# Record files and coverage files

Everything the graph knows comes from these files in the work folder (`qg_work/` by default):

| File | Written by | Content |
|---|---|---|
| `records/<DOC-ID>.json` | Claude (PDF records), `read_lists.py` (Excel lists) | One file per document: what the document says, with page or row |
| `order.json` | Claude | Order number, company, short description |
| `coverage/<batch>.json` | Claude | Decision on every identifier candidate that was not recorded |
| `coverage/rules.json` | Claude | Rules that dismiss whole groups of candidates |
| `coverage/images.json` | Claude | Scanned pages that were read from the image |

`build_graph.py` stops with the file and entry named if a record file breaks a rule below.

## A record file

```json
{
  "document": {
    "id": "WM-2401", "type": "weld_map", "file": "weld-map_C-2401.pdf", "file_id": "F11",
    "pages": "1", "title": "Weld map, casing C-2401", "revision": "2", "date": "2026-08-01",
    "issuer": "Example Compressor Works", "order": "24-117"
  },
  "entities": [
    {
      "type": "weld", "id": "WN-01", "scope": "C-2401", "page": 1,
      "attrs": {"date": "2026-03-10", "description": "Nozzle flange to casing", "ndt_required": ["RT"]},
      "refs": [
        {"type": "part", "id": "FL-24-031"},
        {"type": "welder", "id": "W-12"},
        {"type": "wps", "id": "WPS-044"}
      ]
    }
  ]
}
```

### document

| Key | Required | Meaning |
|---|---|---|
| `id` | yes | Document number as printed. Unique across all records, also across orders |
| `type` | yes | One of the document types below |
| `file` | yes | File name of the PDF or Excel file |
| `file_id` | for PDFs | The `--id` given to `extract_text.py` for that file (F01, F02, ...) |
| `sheet` | for lists | Sheet name; turns the record into a list record that uses `row` instead of `page` |
| `pages`, `title`, `revision`, `date`, `issuer`, `order` | no | As printed |
| `drawing`, `purchase_order`, `delivery_note`, `report_no` | no | As printed; any other document-level value may be added the same way |

Document-level values are shown in the tooltip and kept in `graph.json`, but they are not nodes and
do not count for coverage: a drawing or purchase order number printed on the page is covered once it
appears anywhere in the record file, also in `document`. No rule is needed for them. Record a value as
an entity only when it is one of the node types below.

The document id may equal the id of an entity in it: heat treatment record HT-0387 is the document
and also the `ht_batch` HT-0387, an NDT report is the document and its `ndt_report`. That is
intended; write both.

Document types: `material_certificate`, `supplier_notice`, `heat_treatment_record`, `weld_map`,
`ndt_report`, `dimensional_report`, `itp`, `shipping_release`, `field_report`, `as_built`,
`welder_qualifications`, `ndt_qualifications`, `calibration_register`, `ncr_log`, `other`.
Several entity types use the type to pick the defining source: a part is defined by the as-built
list, a heat by its certificate, a welder by the qualification list.

### entities

Every entity is one thing the document is about. Keys:

| Key | Meaning |
|---|---|
| `type` | Node type, see the table below |
| `id` | The identifier exactly as printed. Unreadable: `null` plus `"unclear": ["id"]` |
| `page` | Page of the PDF file, counted from 1 (not the printed page number). Lists: `row` |
| `scope` | Only where an id repeats per machine: welds (`WN-01` exists in every casing) and hold points. Use the machine tag |
| `attrs` | Values as printed. Dates as `YYYY-MM-DD`; keep the printed form in `<name>_as_printed` if it differs |
| `refs` | Links to other identifiers named on the document: `{"type", "id", "scope"?, "page"?, "unclear"?}` |
| `unclear` | List of attribute names that could not be read with certainty |
| `memory` | List of attribute names filled in from model memory, not from the document |
| `origin` | `"model_memory"` if the whole entity comes from memory |
| `note` | Free text, shown with unclear readings |

A ref points from the entity to whatever the document names next to it. Direction does not
matter: the graph orients every link by type (supplier, certificate, heat, part, assembly, machine;
welder, weld, NDT report). A ref to an id that no record defines becomes a node anyway and shows up
as a loose end "named but not recorded".

### Node types

| Type | Id example | Attributes the scripts use |
|---|---|---|
| `supplier` | Example Forge AG | none. Legal form and punctuation are ignored when linking |
| `certificate` | MC-1244 | `cert_type` (3.1, 3.2), `date`, `grade`, `items` (below) |
| `heat` | H-4890 | `grade`, `blocked` {`date`, `by`, `reason`}; optional `purchase_order`, `forgings` (range as printed) |
| `lot` | forging lot | none |
| `part` | IMP-24-0102 (serial) | `part_type`, `description`, `raw_weight`, `raw_weight_unit`, `raw_pieces`, `certificate_cited`, `piece_no` (or `forging_no`, `casting_no`: the forging, casting or piece number as printed), `field_failure` {`date`, `description`, `report`} |
| `assembly` | Rotor C-2401 | none |
| `machine` | C-2398 | `shipped_date`, `customer` |
| `hold_point` | HP-09 (scope machine) | `description`, `status`, `date` |
| `welder` | W-12 | `name`, `valid_from`, `valid_until` |
| `wps` | WPS-044 | none |
| `ndt_inspector` | NI-14 | `name`, `methods`, `level`, `valid_until` |
| `weld` | WN-01 (scope machine) | `date`, `description`, `ndt_required` (list of methods) |
| `ndt_report` | UT-3301 | `date`, `method`, `result` |
| `ht_batch` | HT-0388 | `date`, `furnace`, `cycle` |
| `ncr` | NCR-031 | `date`, `cause`, `description`, `status`, `closed_date`; optional `root_cause_report`, `disposition`. IDs in `description`, `disposition` and `root_cause` are linked by script |
| `dim_report` | DR-201 | `date`, `result` |
| `instrument` | MS-0815 | `description`, `calibrations` [{`date`, `result`, `certificate`, `next_due`}] |

Other attributes are kept and shown in the tooltip, but not checked.

### Certificate items

A certificate lists one item per heat in `attrs.items`:

```json
{"heat": "H-4890", "pieces": 3, "weight": 1245, "weight_unit": "kg", "product_form": "forging",
 "grade": "X3CrNiMo13-4 (1.4313)", "page": 1, "identification": "Forging no. F-4890-1 to F-4890-3",
 "chemistry": {"C": "0.031", "Cr": "12.64"}, "mechanical": {"Rm MPa": "852"}}
```

Optional item fields: `piece_numbers` (the forging, casting or piece numbers the certificate
covers, as printed, for example `F-4890-1 to F-4890-3`), `purchase_order`, `delivery_note`. Without
`piece_numbers` the script reads the range from `identification`. A part whose `piece_no` lies
outside that range is reported as a contradiction and shown in `balance heat`.

`heat` is required; each item becomes a heat node linked to the certificate. `pieces` and
`weight` feed the mass balance. For stock forms (bar, plate, sheet, pipe, tube, wire, strip, coil,
profile, section) only the weight is compared, because one bar becomes many parts. An unreadable
value goes in the item's `unclear` list.

### What to record from each document

| Document | Entities |
|---|---|
| Material certificate | `certificate` with `items`, ref to the `supplier` |
| Supplier notice (blocking, recall) | the `heat` with `blocked`, refs to certificate and supplier |
| Heat treatment record | `ht_batch` with refs to every part in the load. Each part listed in the load is also an entity of type `part` with its `piece_no` (forging or casting number) and a ref to its heat if printed; the as-built list stays its defining source |
| Weld map | one `weld` per weld number with `scope`, refs to the parts it joins, welder, WPS |
| NDT report | `ndt_report` with refs to inspector, welds (with scope) and part serials |
| Dimensional report | `dim_report` with refs to the part and every instrument named |
| ITP | one `hold_point` per hold or witness point with `scope`, ref to the assembly or part it concerns, or the machine if the ITP names nothing smaller. A witness or review point without HP number: id `<step number>` as printed (for example `5.2`) and `"kind": "witness"` in `attrs` |
| Shipping release | `machine` with `shipped_date`, `customer`, refs to its assemblies |
| Field report | the failed `part` with `field_failure` |

Record every identifier the document prints, also when it seems redundant. The coverage check
compares the identifiers on each page with what was recorded there.

## Excel lists

`read_lists.py` reads lists by column header; it never needs a retyped cell. Headers are matched
by these names (case and punctuation ignored); `--map field=Header` assigns any other column.

| Kind | Key column | Other columns |
|---|---|---|
| `as_built` | serial | part type, machine, assembly, position, description, material, heat, certificate, ht batch, lot, supplier, raw weight, raw pieces |
| `welder_qualifications` | welder | name, standard, process, valid from, valid until, certificate |
| `ndt_qualifications` | inspector | name, methods, level, standard, valid until |
| `calibration_register` | instrument | description, date, result, certificate, next due (one row per calibration) |
| `ncr_log` | ncr | date, part serial, part, machine, supplier, cause, description, status, closed |

Without an as-built list or BOM the graph has no part to machine links: every trace stops at the
part. Without the qualification lists and the calibration register the date questions cannot be
answered.

## order.json

```json
{"order": "24-117", "company": "Example Compressor Works", "description": "two centrifugal compressors"}
```

Shown in summary and viewer. Nothing else reads it.

## Coverage files

`extract_text.py` lists every identifier-like token of every page as a candidate in
`text/batches/<ID>_NNN.md`. A candidate is covered when its text appears in a value recorded on
that page (including the document id). Every other candidate needs a decision:

`coverage/<batch>.json`, one entry per candidate:

```json
[
  {"candidate": "F08-00007", "dismiss": "year of a date written out"},
  {"candidate": "F12-00031", "recorded_in": "UT-3301"}
]
```

`coverage/rules.json` dismisses groups, for example an order number on every page:

```json
[
  {"id": "B01", "reason": "order number on every page", "token": "24-117"},
  {"id": "B02", "reason": "machine number in report headers", "regex": "^C-\\d{4}$"},
  {"id": "B03", "reason": "drawing numbers", "line_regex": "DWG", "files": ["F13"], "pages": "1-4"}
]
```

`token` matches the candidate exactly, `regex` the candidate, `line_regex` the line it stands in;
`files` and `pages` narrow a rule. A dismissal needs a reason a reviewer can check.

`coverage/images.json` names every page without a text layer that was read from the image:

```json
[{"file": "F05", "page": 1, "documents": ["MC-1244"], "note": "scanned, read enlarged"}]
```

Anything left open goes to `coverage/open.md`, and `summary.md` then starts with
COVERAGE INCOMPLETE.

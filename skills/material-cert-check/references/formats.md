# Extraction files

You write three files into `cert_work/extraction/`. `check.py` reads them.

## requirements.json

```json
{
  "order": {
    "po_number": "4711-0001",
    "item": "20",
    "material": "Material designation as ordered",
    "product": "Plate 40 mm",
    "quantity": "3 pcs",
    "certificate_type": "EN 10204 3.1"
  },
  "open_points": [
    "The order refers to specification XY-12 for impact testing; XY-12 was not supplied."
  ],
  "requirements": [
    {
      "id": "R01",
      "group": "chemistry",
      "parameter": "Mn",
      "analysis": "heat",
      "min": 1.0,
      "max": 1.6,
      "unit": "%",
      "condition": "",
      "text": "",
      "source": "Material data sheet MD-7, table 1 (order item 20 refers to it)",
      "basis": "document"
    },
    {
      "id": "R14",
      "group": "impact",
      "parameter": "KV average of 3",
      "min": 27,
      "unit": "J",
      "condition": "-40 °C, transverse",
      "source": "Order, technical requirements, no. 3",
      "basis": "document"
    },
    {
      "id": "R21",
      "group": "ndt",
      "parameter": "Ultrasonic testing",
      "text": "100 % according to standard S, acceptance class B",
      "source": "Order, technical requirements, no. 5",
      "basis": "document"
    }
  ]
}
```

| Field | Content |
|---|---|
| `id` | `R01`, `R02`, ... unique |
| `group` | `identification`, `chemistry`, `tensile`, `impact`, `hardness`, `heat_treatment`, `ndt`, `dimensional`, `formal`, `other` |
| `parameter` | What is required: an element symbol, a property, a test, a statement |
| `analysis` | For chemistry: `heat` or `product`. Leave out otherwise |
| `min`, `max` | Numbers. Leave out what is not limited. A requirement with neither is a text requirement |
| `limit_as_written` | The limit as the document prints it, for the report: `"max. 0.020 %"`, `"750 to 900 MPa"`. Keeps trailing zeros that the number loses |
| `unit` | As in the document: `%`, `ppm`, `MPa`, `J`, `HBW`, `°C`. A ratio such as 4:1 is the number 4 with unit `:1`. A number without unit (grain size) has `""`. Test parameters such as the hardness load (`HBW 10/3000`) go into `condition`, the unit is `HBW` |
| `condition` | What has to hold for the result to count: test temperature, specimen direction and position, state of the material |
| `text` | For text requirements: the requirement as written |
| `source` | Document and place. If the requirement arrives through a reference, name both ends |
| `basis` | `document`: the requirement and its limit are written in a supplied document. `model_memory`: the document names a standard, the limit is what you remember of it |

One number, one requirement. "No single value below 25 J" is its own requirement
next to "average min. 35 J". "3 readings" is its own text requirement next to the
hardness range.

## certificate.json

```json
{
  "header": {
    "certificate_number": "2024-0815",
    "certificate_type": "EN 10204 3.1",
    "manufacturer": "Name as printed",
    "date": "2024-05-02",
    "po_number": "4711-0001 / 20",
    "material": "As printed",
    "product": "Plate",
    "dimensions": "40 x 2000 x 6000 mm",
    "quantity": "3 pcs",
    "heat_numbers": ["123456"],
    "specifications": "As printed"
  },
  "open_points": [],
  "values": [
    {"id": "V01", "group": "chemistry", "parameter": "Mn", "analysis": "heat", "heat": "123456",
     "value": 1.42, "as_printed": "1,42", "unit": "%", "condition": "", "page": 1, "confidence": "high"},
    {"id": "V20", "group": "impact", "parameter": "KV single", "heat": "123456", "sample": "K1",
     "value": 64, "as_printed": "64", "unit": "J", "condition": "-40 °C, transverse", "page": 1, "confidence": "high"},
    {"id": "V23", "group": "impact", "parameter": "KV average", "heat": "123456", "sample": "K1",
     "value": 61, "as_printed": "61", "unit": "J", "condition": "-40 °C, transverse", "page": 1, "confidence": "high"}
  ],
  "statements": [
    {"id": "S01", "topic": "Ultrasonic testing", "text": "The statement as printed.", "page": 2},
    {"id": "S02", "topic": "Inspection representative", "text": "Name, department, signature or stamp as visible.", "page": 2}
  ]
}
```

- `values`: every number the certificate reports, one entry each, including the
  single values of an impact set and the stated average. `sample` groups the
  values of one test set.
- `value` is a number, or `null` if the print cannot be read; then `confidence`
  is `low` and `as_printed` holds what is visible (`"0.0?3"`).
- `confidence`: `high` or `low`. `low` makes the check `UNCLEAR`.
- A condition printed once for a whole table (specimen direction and position, test
  temperature) goes into the `condition` of each value of that table, not into a
  statement of its own.
- `statements`: everything that is not a number: test standards and classes,
  heat treatment text, steel making process, marking, declaration, who signed in
  which function. Put numbers that sit inside a statement into `values` as well if a
  requirement limits them (a tempering temperature, a reduction ratio).
- `open_points`: anything odd about the certificate itself that no requirement
  covers (pages missing, two different heat numbers, a correction by hand).

## checks.json

One entry per requirement, no requirement left out.

```json
[
  {"requirement": "R01", "values": ["V01"]},
  {"requirement": "R14", "values": ["V23"], "condition_match": "no",
   "note": "tested at -20 °C, required -40 °C"},
  {"requirement": "R21", "statements": ["S01"], "text_match": "yes"},
  {"requirement": "R30", "values": [], "statements": [], "note": "no product analysis in the certificate"}
]
```

| Field | Content |
|---|---|
| `values`, `statements` | Ids from `certificate.json` that answer the requirement. Both empty: the certificate does not state it |
| `condition_match` | Required when the requirement has a `condition` and limits: `yes`, `no`, `unclear` |
| `text_match` | Required for a requirement without limits: `yes`, `no`, `unclear` |
| `rests_on_memory` | `true` if your `yes` or `no` depends on knowledge of a standard that was not supplied (which class is stricter, which way a scale runs). The report then marks the line for verification |
| `note` | A few words for the report. Needed for every `no` and `unclear`, and useful on a `yes` that has a caveat |

Statuses the script assigns: `DEVIATION`, `NOT STATED`, `UNCLEAR`,
`NOT VERIFIED`, `OK`.

A requirement whose limits are wholly in a document that was not supplied is one
text requirement, not one per value. If the certificate reports the result, link it
and set `text_match` to `unclear` with the note that the limits were not supplied.
The product analysis with tolerances from a standard is a different case: see
`what_to_check.md`.

Set `rests_on_memory` only where a reader without the standard could not confirm
your reading from the supplied documents. Plain reading (20 °C is room
temperature, MPa equals N/mm²) does not need it.

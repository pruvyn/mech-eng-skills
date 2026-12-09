---
name: material-certificate-check
description: Checks a material certificate (inspection certificate EN 10204 3.1 or 3.2, mill test certificate, MTC, MTR, Werkstoffzeugnis, Abnahmeprüfzeugnis) against the purchase order, material data sheet or specification. Compares chemical analysis, mechanical tests, heat treatment, non-destructive testing and the formal content of the certificate with what was ordered, and writes a report of deviations with the source of every requirement. Use when the user asks to check, review, verify or compare a material certificate, mill certificate or 3.1 certificate, or asks whether a certificate meets an order or a specification.
---

# Material certificate check

Compare a material certificate with what was ordered. You read the documents and
decide what belongs together; the script does the numeric comparison and writes
the report.

The report is used to accept or reject delivered material. Two rules follow:

- **Never invent a limit.** A requirement counts only if it is written in a document
  the user supplied. If the order only names a standard and its values are not
  supplied, say so. You may add the value you remember, marked as `model_memory`:
  the report then says it has to be verified.
- **Never invent a result.** A value you cannot read is recorded as unreadable, not
  as your best guess.

Before the first document, read `references/what_to_check.md` (what a certificate
check covers and where it goes wrong) and `references/formats.md` (the files you write).

## What you need from the user

- The certificate (PDF, digital or scanned).
- The requirements: the purchase order text and whatever it refers to and the user
  has: material data sheet, specification pages, a standard. Pasted text is fine.

If the user gives only a certificate, ask for the order text or the material
requirement. Without requirements there is nothing to check against. If they have
none, offer a check from memory of the standard the certificate names, and say
clearly that every line of it will be marked as not verified.

## Workflow

Work in a folder `cert_work/` next to the files. Scripts are in `scripts/` of this skill.

### 1. Set up and render

```bash
python3 -m venv cert_work/.venv
cert_work/.venv/bin/pip install -r <skill>/scripts/requirements.txt
cert_work/.venv/bin/python <skill>/scripts/render_pages.py <certificate.pdf> cert_work/certificate
cert_work/.venv/bin/python <skill>/scripts/render_pages.py <order.pdf> cert_work/order
```

On Windows the interpreter is `cert_work\.venv\Scripts\python`. Render each further
PDF into its own subfolder. Each subfolder gets `manifest.json` (page type,
warnings) and `pages/` with an overview image per page, a full-resolution image and,
for digital PDFs, the text layer as `page_NNN.txt`.

### 2. Read the requirements

Read every page of the order and its attachments. Write
`cert_work/extraction/requirements.json`: one entry per single requirement, each
with the place it comes from. Split tables into one requirement per value
(one per element, one per mechanical property).

Follow references: if the order says "limits according to MDS-114" and MDS-114 is
supplied, the limits come from MDS-114 and the source names both. If the referenced
document is not supplied, record the requirement without limits and put it in
`open_points`.

Add the formal requirements from `references/what_to_check.md` (certificate type,
order reference, traceability, declaration, inspection representative) with the
order clause or EN 10204 as source.

### 3. Read the certificate

Read every page. For tables of numbers, enlarge them before you record anything:

```bash
cert_work/.venv/bin/python <skill>/scripts/crop.py cert_work/certificate 1 0.05 0.30 0.95 0.45
```

The four numbers are the box as fractions of the page (left, top, right, bottom);
the red scale on the left edge of the overview gives the height. Enlarge every
table, on digital pages too: the text layer `page_NNN.txt` gives the exact
characters, but not which column and row a number belongs to. On scanned pages
the image is all there is. A low-resolution warning in `manifest.json` goes into
the hand-over; a value stays `high` if the enlargement is clearly legible.

Write `cert_work/extraction/certificate.json`: the header, every value, every
statement. Record numbers exactly as printed (`as_printed`) and as a number
(`value`). A decimal comma is a decimal separator: `0,42` is 0.42.

### 4. Match

Write `cert_work/extraction/checks.json`: for every requirement, which values and
statements of the certificate answer it. You do not compare numbers. You decide:

- which certificate values belong to which requirement,
- whether the test condition matches (temperature, direction, specimen position,
  analysis type): `condition_match`,
- for requirements without numbers, whether the statement meets them: `text_match`.

A requirement nothing answers gets empty lists. Do not link a value to a
requirement it only resembles: a heat analysis does not answer a required product
analysis, a test at +20 °C does not answer a required test at -20 °C as far as the
condition goes (link it, and set `condition_match` to `no`).

### 5. Check and report

```bash
cert_work/.venv/bin/python <skill>/scripts/check.py cert_work
```

If the script lists errors, fix the extraction files and run it again. Then read
`cert_work/output/report.md` and go back to the documents for every line that is
not OK and every value exactly on a limit: enlarge the place, confirm the value and
the requirement. If you misread
something, correct the extraction and run the script again.

### 6. Hand over

Tell the user, briefly:

- the result in one line: how many requirements checked, how many deviations, not
  stated, unclear, not verified,
- every finding that is not OK, in plain words: what was required and where it is
  written, what the certificate shows and on which page,
- what could not be checked because the document it refers to was not supplied,
- the files: `report.xlsx` (the full comparison, filterable), `report.md` (the same as
  text), `result.json` (for other software).

Do not write that the certificate is accepted, approved or compliant. Say what was
compared and what was found. The decision belongs to the user.

## Rules

- Compare like with like: same element, same property, same unit, same condition.
  Different units are not converted silently: record both and let the script flag it.
- Limits are compared as printed. A value on the limit meets it. Do not round.
- Several heats, batches or test pieces in one certificate: record each with its
  heat or sample, and link all of them. One failing value makes a deviation.
- Text requirements (a standard, a quality class, a procedure) are met only if the
  certificate states the same, or a supplied document shows that what it states is
  stricter. Anything else is `no`. Where your `yes` or `no` depends on what you
  remember of a standard that was not supplied, set `rests_on_memory`.
- Identifiers are compared character by character: order number, heat number,
  material number, drawing number.
- Values in the certificate that no requirement asks for are recorded anyway. They
  appear in the report as not required.

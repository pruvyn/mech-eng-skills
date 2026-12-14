"""Read an Excel list of the quality records (as-built serial list, welder or NDT qualifications, calibration
register, NCR log) into one record file, by script, so no cell is retyped.

    python read_lists.py <workdir> <file.xlsx> --kind as_built [--sheet NAME] [--id L01] [--order 24-117]
                         [--map field=Header ...] [--header-row N]

Kinds: as_built, welder_qualifications, ndt_qualifications, calibration_register, ncr_log.
The header row is found by the known column names (see references/schema.md); --map assigns a column the
script did not recognise, --header-row fixes the row. Writes <workdir>/records/<ID>.json with one entity per row
and the sheet and row of every value as its source, and prints which column became which field. Columns it
does not know are kept as attributes under their header text.
"""
import argparse
import json
import re
from datetime import date, datetime
from pathlib import Path

from openpyxl import load_workbook

FIELDS = {
    "as_built": [
        ("serial", ["serial no", "serial number", "serial", "s/n"]),
        ("part_type", ["part type", "type"]),
        ("machine", ["machine", "unit", "compressor", "equipment"]),
        ("assembly", ["assembly", "sub-assembly", "subassembly", "module"]),
        ("position", ["pos.", "pos", "position", "item"]),
        ("description", ["description", "part name", "designation", "part"]),
        ("material", ["material", "grade"]),
        ("heat", ["heat no.", "heat no", "heat", "cast no", "melt", "charge"]),
        ("certificate", ["certificate", "cert. no", "cert"]),
        ("ht_batch", ["ht batch", "heat treatment", "furnace run", "ht lot", "ht"]),
        ("lot", ["forging lot", "lot"]),
        ("supplier", ["supplier", "vendor", "manufacturer"]),
        ("raw_weight", ["raw weight", "weight"]),
        ("raw_pieces", ["raw pieces", "pieces used"]),
    ],
    "welder_qualifications": [
        ("welder", ["welder id", "welder no", "welder", "stamp", "id"]),
        ("name", ["name"]),
        ("standard", ["standard"]),
        ("process", ["process"]),
        ("valid_from", ["qualified on", "valid from", "date of qualification", "issued"]),
        ("valid_until", ["valid until", "valid to", "expiry", "expires"]),
        ("certificate", ["certificate"]),
    ],
    "ndt_qualifications": [
        ("inspector", ["stamp", "inspector id", "id", "inspector"]),
        ("name", ["name"]),
        ("methods", ["methods", "method"]),
        ("level", ["level"]),
        ("standard", ["standard"]),
        ("valid_until", ["valid until", "valid to", "expiry", "expires"]),
    ],
    "calibration_register": [
        ("instrument", ["instrument no.", "instrument no", "instrument", "gauge no", "equipment no", "id"]),
        ("description", ["description", "type"]),
        ("date", ["calibration date", "calibrated on", "date"]),
        ("result", ["result", "status", "finding"]),
        ("certificate", ["certificate", "report"]),
        ("next_due", ["next due", "due"]),
    ],
    "ncr_log": [
        ("ncr", ["ncr no.", "ncr no", "ncr", "number"]),
        ("date", ["date", "raised"]),
        ("part", ["part serial", "serial"]),
        ("part_description", ["part"]),
        ("machine", ["machine", "unit"]),
        ("supplier", ["supplier", "vendor"]),
        ("cause", ["cause", "category", "defect"]),
        ("description", ["description"]),
        ("status", ["status"]),
        ("closed_date", ["closed on", "closed"]),
    ],
}
KEY_FIELD = {"as_built": "serial", "welder_qualifications": "welder", "ndt_qualifications": "inspector",
             "calibration_register": "instrument", "ncr_log": "ncr"}
DATE_KEYS = {"valid_from", "valid_until", "date", "next_due", "closed_date"}
FORMATS = ["%d.%m.%Y", "%d.%m.%y", "%Y-%m-%d", "%d/%m/%Y", "%d %b %Y", "%d %B %Y", "%b %d, %Y", "%Y/%m/%d"]


def as_date(value):
    if isinstance(value, datetime):
        return value.date().isoformat(), None
    if isinstance(value, date):
        return value.isoformat(), None
    text = str(value).strip()
    for f in FORMATS:
        try:
            return datetime.strptime(text, f).date().isoformat(), None
        except ValueError:
            pass
    return None, text


def clean(value):
    if value is None:
        return None
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, str):
        value = value.strip()
        return value or None
    return value


def find_header(ws, fields, fixed):
    rows = list(ws.iter_rows(min_row=1, max_row=min(ws.max_row, 15), values_only=True))
    best, best_row = {}, None
    for i, row in enumerate(rows, 1):
        if fixed and i != fixed:
            continue
        mapping = match_columns(row, fields)
        if len(mapping) > len(best):
            best, best_row = mapping, i
    return best, best_row


def match_columns(row, fields):
    headers = [str(c).strip().lower() if c is not None else "" for c in row]
    mapping, used = {}, set()
    for exact in (True, False):
        for field, synonyms in fields:
            if field in mapping:
                continue
            for syn in synonyms:
                hit = next((j for j, h in enumerate(headers) if h and j not in used and
                            (h == syn if exact else re.search(r"(^|\W)" + re.escape(syn) + r"($|\W)", h))), None)
                if hit is not None:
                    mapping[field] = hit
                    used.add(hit)
                    break
    return mapping


def unit_of(header):
    m = re.search(r"\b(kg|t|lb|lbs|g)\b", header.lower())
    return m.group(1) if m else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("workdir")
    ap.add_argument("file")
    ap.add_argument("--kind", required=True, choices=sorted(FIELDS))
    ap.add_argument("--sheet")
    ap.add_argument("--id")
    ap.add_argument("--order", default="")
    ap.add_argument("--header-row", type=int)
    ap.add_argument("--map", nargs="*", default=[], help="field=Header text, for columns not recognised")
    args = ap.parse_args()

    path = Path(args.file)
    wb = load_workbook(path, data_only=True)
    ws = wb[args.sheet] if args.sheet else wb.worksheets[0]
    fields = FIELDS[args.kind]
    mapping, header_row = find_header(ws, fields, args.header_row)
    head_cells = [c.value for c in ws[header_row]] if header_row else []
    for m in args.map:
        field, _, header = m.partition("=")
        idx = next((j for j, h in enumerate(head_cells) if str(h).strip().lower() == header.strip().lower()), None)
        if idx is None:
            raise SystemExit(f"--map {m}: no column with header '{header}' in row {header_row}.")
        mapping[field] = idx
    key = KEY_FIELD[args.kind]
    if key not in mapping:
        raise SystemExit(f"No column for '{key}' found in sheet '{ws.title}'. Headers seen: {head_cells}. "
                         f"Give it with --map {key}=<header>.")
    extra = {j: str(h).strip() for j, h in enumerate(head_cells) if h is not None and j not in mapping.values()}

    doc_id = args.id or re.sub(r"[^A-Za-z0-9]+", "-", f"{path.stem}-{ws.title}").strip("-").upper()
    doc = {"id": doc_id, "type": args.kind, "file": path.name, "sheet": ws.title, "title": f"{path.name}, {ws.title}"}
    if args.order:
        doc["order"] = args.order
    entities, skipped = [], []
    seen_asm, seen_mach = set(), set()
    for r, row in enumerate(ws.iter_rows(min_row=header_row + 1, values_only=True), header_row + 1):
        if all(v is None or str(v).strip() == "" for v in row):
            continue
        get = {f: clean(row[j]) if j < len(row) else None for f, j in mapping.items()}
        attrs, unclear = {}, []
        for f in list(get):
            if f in DATE_KEYS and get[f] is not None:
                iso, printed = as_date(get[f])
                get[f] = iso
                if printed:
                    attrs[f + "_as_printed"] = printed
                    unclear.append(f)
        for j, h in extra.items():
            if j < len(row) and clean(row[j]) is not None:
                v = clean(row[j])
                attrs[h] = v.isoformat() if isinstance(v, (date, datetime)) else v
        if get.get(key) is None:
            skipped.append(r)
            continue
        ent = {"type": None, "id": str(get[key]), "row": r, "attrs": attrs, "refs": []}
        if unclear:
            ent["unclear"] = unclear
        ref = lambda t, v: ent["refs"].append({"type": t, "id": str(v), "row": r}) if v is not None else None
        if args.kind == "as_built":
            ent["type"] = "part"
            for f in ("description", "part_type", "position", "material", "raw_weight", "raw_pieces"):
                if get.get(f) is not None:
                    attrs[f] = get[f]
            if get.get("raw_weight") is not None:
                attrs["raw_weight_unit"] = unit_of(head_cells[mapping["raw_weight"]] or "") or "kg"
            if get.get("certificate") is not None:
                attrs["certificate_cited"] = str(get["certificate"])
            for f, t in (("heat", "heat"), ("ht_batch", "ht_batch"), ("lot", "lot"), ("supplier", "supplier")):
                ref(t, get.get(f))
            if get.get("assembly") is not None:
                ref("assembly", get["assembly"])
                if get["assembly"] not in seen_asm:
                    seen_asm.add(get["assembly"])
                    asm = {"type": "assembly", "id": str(get["assembly"]), "row": r, "attrs": {}, "refs": []}
                    if get.get("machine") is not None:
                        asm["refs"].append({"type": "machine", "id": str(get["machine"]), "row": r})
                    entities.append(asm)
            elif get.get("machine") is not None:
                ref("machine", get["machine"])
            if get.get("machine") is not None and get["machine"] not in seen_mach:
                seen_mach.add(get["machine"])
                entities.append({"type": "machine", "id": str(get["machine"]), "row": r, "attrs": {}, "refs": []})
        elif args.kind == "welder_qualifications":
            ent["type"] = "welder"
            attrs.update({f: get[f] for f in ("name", "standard", "process", "valid_from", "valid_until",
                                              "certificate") if get.get(f) is not None})
        elif args.kind == "ndt_qualifications":
            ent["type"] = "ndt_inspector"
            attrs.update({f: str(get[f]) if f == "level" else get[f]
                          for f in ("name", "methods", "level", "standard", "valid_until") if get.get(f) is not None})
        elif args.kind == "calibration_register":
            ent["type"] = "instrument"
            if get.get("description") is not None:
                attrs["description"] = get["description"]
            if get.get("date") is None:
                skipped.append(r)
                continue
            attrs["calibrations"] = [{k: get[f] for k, f in (("date", "date"), ("result", "result"),
                                                             ("certificate", "certificate"), ("next_due", "next_due"))
                                      if get.get(f) is not None}]
        elif args.kind == "ncr_log":
            ent["type"] = "ncr"
            attrs.update({f: get[f] for f in ("date", "cause", "description", "status", "closed_date", "machine",
                                              "part_description") if get.get(f) is not None})
            ref("part", get.get("part"))
            ref("supplier", get.get("supplier"))
        entities.append(ent)

    out = Path(args.workdir) / "records"
    out.mkdir(parents=True, exist_ok=True)
    target = out / f"{doc_id}.json"
    target.write_text(json.dumps({"document": doc, "entities": entities}, indent=1, ensure_ascii=False,
                                 default=str) + "\n")
    print(f"{path.name}, sheet '{ws.title}', header row {header_row}, kind {args.kind}: {len(entities)} entities "
          f"-> {target}")
    for f, j in sorted(mapping.items(), key=lambda x: x[1]):
        print(f"  column '{head_cells[j]}' -> {f}")
    for j, h in extra.items():
        print(f"  column '{h}' -> kept as attribute (not a known field; use --map if it is one)")
    missing = [f for f, _ in fields if f not in mapping]
    if missing:
        print(f"  no column found for: {', '.join(missing)}")
    if skipped:
        print(f"  rows skipped without {key}{' or date' if args.kind == 'calibration_register' else ''}: "
              f"{', '.join(map(str, skipped))}. Check them in the sheet.")


if __name__ == "__main__":
    main()

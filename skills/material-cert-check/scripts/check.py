"""Compare a material certificate with the order requirements and write the report.

    python check.py <workdir>

Reads  <workdir>/extraction/requirements.json, certificate.json, checks.json
Writes <workdir>/output/report.xlsx, report.md, result.json
Exit code 1 if the input files have errors that must be fixed first.

The numeric comparison is done here, not by the model: a value is compared with
its limit exactly as printed, without rounding.
"""
import json
import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

ORDER = ["DEVIATION", "NOT STATED", "UNCLEAR", "NOT VERIFIED", "OK"]
FILL = {"DEVIATION": "F4B6B6", "NOT STATED": "FBE3A1", "UNCLEAR": "FFD9B3", "NOT VERIFIED": "DDE7F3", "OK": "DFF0E0"}
MEANING = {
    "DEVIATION": "The certificate does not meet the requirement.",
    "NOT STATED": "The order requires it, the certificate does not show it.",
    "UNCLEAR": "Could not be read or decided. Compare with the document.",
    "NOT VERIFIED": "Looks met, but the limit or the judgement rests on memory of a standard that was not supplied. Verify.",
    "OK": "Meets the requirement.",
}


def fmt(v):
    return "" if v is None else (f"{v:g}" if isinstance(v, (int, float)) else str(v))


def limit_text(r):
    if r.get("limit_as_written"):
        return " ".join(x for x in (r["limit_as_written"].strip(), r.get("condition") and f"({r['condition']})") if x)
    lo, hi, unit = r.get("min"), r.get("max"), r.get("unit") or ""
    if lo is not None and hi is not None:
        text = f"{fmt(lo)} to {fmt(hi)} {unit}"
    elif lo is not None:
        text = f"min. {fmt(lo)} {unit}"
    elif hi is not None:
        text = f"max. {fmt(hi)} {unit}"
    else:
        text = r.get("text") or ""
    return " ".join(x for x in (text.strip(), r.get("condition") and f"({r['condition']})") if x)


def load(workdir, errors):
    data = []
    for name in ("requirements", "certificate", "checks"):
        f = workdir / "extraction" / f"{name}.json"
        try:
            data.append(json.loads(f.read_text()))
        except FileNotFoundError:
            errors.append(f"extraction/{name}.json is missing")
            data.append({})
        except json.JSONDecodeError as e:
            errors.append(f"extraction/{name}.json is not valid JSON: {e}")
            data.append({})
    return data


def judge(req, check, values, statements, errors):
    rid = req["id"]
    numeric = req.get("min") is not None or req.get("max") is not None
    linked = []
    for vid in check.get("values") or []:
        if vid not in values:
            errors.append(f"checks.json {rid}: value id '{vid}' is not in certificate.json")
        else:
            linked.append(values[vid])
    quoted = []
    for sid in check.get("statements") or []:
        if sid not in statements:
            errors.append(f"checks.json {rid}: statement id '{sid}' is not in certificate.json")
        else:
            quoted.append(statements[sid])
    def shown(v):
        printed, unit = str(v.get("as_printed", fmt(v.get("value")))), v.get("unit") or ""
        has_unit = unit.replace(" ", "") in printed.replace(" ", "")
        return (printed if has_unit else f"{printed} {unit}".strip()) + (f" ({v['condition']})" if v.get("condition") else "")

    found = "; ".join([shown(v) for v in linked]
                      + [s.get("text", "") for s in quoted])
    pages = sorted({x.get("page") for x in linked + quoted if x.get("page")})
    reasons = []
    status = "OK"

    if not linked and not quoted:
        return "NOT STATED", "", pages, [check.get("note") or "nothing in the certificate answers this requirement"]

    if numeric:
        if not linked:
            status = "UNCLEAR"
            reasons.append("requirement has a numeric limit, but no value is linked")
        for v in linked:
            val = v.get("value")
            if val is None or v.get("confidence") == "low":
                status = "UNCLEAR"
                reasons.append(f"value {v.get('as_printed', '?')} could not be read with certainty")
                continue
            if (v.get("unit") or "") != (req.get("unit") or ""):
                status = "UNCLEAR" if status == "OK" else status
                reasons.append(f"unit differs: certificate '{v.get('unit')}', requirement '{req.get('unit')}'")
                continue
            if val in (req.get("min"), req.get("max")):
                reasons.append(f"{v.get('as_printed', fmt(val))} is exactly on the limit")
            if req.get("min") is not None and val < req["min"]:
                status = "DEVIATION"
                reasons.append(f"{fmt(val)} is below min. {fmt(req['min'])} {req.get('unit') or ''}".strip())
            if req.get("max") is not None and val > req["max"]:
                status = "DEVIATION"
                reasons.append(f"{fmt(val)} is above max. {fmt(req['max'])} {req.get('unit') or ''}".strip())

    for key, label in (("condition_match", "test condition"), ("text_match", "content")):
        answer = check.get(key)
        if answer is None:
            if key == "text_match" and not numeric:
                errors.append(f"checks.json {rid}: text_match (yes, no, unclear) is required for a requirement without limits")
            if key == "condition_match" and req.get("condition") and numeric:
                errors.append(f"checks.json {rid}: condition_match (yes, no, unclear) is required because the requirement has a condition")
            continue
        if answer not in ("yes", "no", "unclear"):
            errors.append(f"checks.json {rid}: {key} must be yes, no or unclear")
        elif answer == "no":
            status = "DEVIATION"
            reasons.append(f"{label} does not match" + (f": {check['note']}" if check.get("note") else ""))
        elif answer == "unclear" and status == "OK":
            status = "UNCLEAR"
            reasons.append(f"{label} could not be decided" + (f": {check['note']}" if check.get("note") else ""))

    if req.get("basis") == "model_memory":
        status = "NOT VERIFIED" if status == "OK" else status
        reasons.append("the limit comes from memory of the standard, not from a supplied document")
    if check.get("rests_on_memory"):
        status = "NOT VERIFIED" if status == "OK" else status
        reasons.append("the judgement rests on memory of a standard that was not supplied")
    if status in ("OK", "NOT VERIFIED") and check.get("note"):
        reasons.append(check["note"])
    return status, found, pages, reasons


def recompute(cert, rows):
    """Arithmetic the certificate states and that can be checked: averages."""
    notes = []
    by_group = {}
    for v in cert.get("values", []):
        if v.get("group") == "impact" and isinstance(v.get("value"), (int, float)):
            by_group.setdefault((v.get("heat"), v.get("sample"), v.get("condition")), []).append(v)
    for key, vals in by_group.items():
        singles = [v["value"] for v in vals if "average" not in (v.get("parameter") or "").lower()]
        stated = [v["value"] for v in vals if "average" in (v.get("parameter") or "").lower()]
        if len(singles) >= 3 and stated and abs(sum(singles) / len(singles) - stated[0]) > 0.6:
            notes.append(f"Impact average stated as {fmt(stated[0])} J, the single values "
                         f"{', '.join(fmt(s) for s in singles)} give {sum(singles) / len(singles):.1f} J.")
    return notes


def write_xlsx(path, rows, reqs, cert, unused, notes):
    wb = Workbook()
    head_font, head_fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="1F3A5F")

    def sheet(ws, header, data, widths):
        ws.append(header)
        for c in ws[1]:
            c.font, c.fill, c.alignment = head_font, head_fill, Alignment(vertical="center", wrap_text=True)
        for r in data:
            ws.append(r)
        for i, w in enumerate(widths, 1):
            ws.column_dimensions[get_column_letter(i)].width = w
        for row in ws.iter_rows(min_row=2):
            for c in row:
                c.alignment = Alignment(vertical="top", wrap_text=True)
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions

    ws = wb.active
    ws.title = "Check"
    sheet(ws, ["Status", "No.", "Group", "Requirement", "Required", "Source of requirement", "Found in certificate",
               "Page", "Finding"],
          [[r["status"], r["id"], r["group"], r["parameter"], r["required"], r["source"], r["found"],
            ", ".join(map(str, r["pages"])), "; ".join(r["reasons"])] for r in rows],
          [20, 7, 16, 30, 34, 30, 40, 7, 60])
    for row in ws.iter_rows(min_row=2):
        row[0].fill = PatternFill("solid", fgColor=FILL[row[0].value])
        row[0].font = Font(bold=True)

    ws = wb.create_sheet("Certificate data")
    head = cert.get("header") or {}
    sheet(ws, ["Field", "Value", "Unit", "Condition", "Heat", "Page", "Checked against"],
          [[k.replace("_", " "), ", ".join(v) if isinstance(v, list) else v, "", "", "", "", ""] for k, v in head.items()]
          + [[" ".join(x for x in (v.get("parameter"), v.get("analysis") and f"({v['analysis']} analysis)") if x),
              v.get("as_printed", fmt(v.get("value"))), v.get("unit"), v.get("condition"), v.get("heat"), v.get("page"),
              ", ".join(sorted(r["id"] for r in rows if v["id"] in r["linked"])) or "no requirement"]
             for v in cert.get("values", [])]
          + [[s.get("topic"), s.get("text"), "", "", "", s.get("page"),
              ", ".join(sorted(r["id"] for r in rows if s["id"] in r["linked"])) or "no requirement"]
             for s in cert.get("statements", [])],
          [34, 60, 10, 26, 12, 7, 20])

    ws = wb.create_sheet("Notes")
    sheet(ws, ["Note"], [[n] for n in notes] + [[f"{s}: {m}"] for s, m in MEANING.items()], [140])
    wb.save(path)


def write_md(path, rows, reqs, cert, notes, counts):
    head = cert.get("header") or {}
    order = reqs.get("order") or {}
    lines = ["# Certificate check", "",
             f"- Certificate: {head.get('certificate_number', '?')} ({head.get('certificate_type', '?')}), "
             f"{head.get('manufacturer', '?')}",
             f"- Heat: {', '.join(head.get('heat_numbers') or ['?'])}",
             f"- Order: {order.get('po_number', '?')}, item {order.get('item', '?')}, {order.get('material', '?')}",
             "", f"{len(rows)} requirements checked: " + ", ".join(f"{counts.get(s, 0)} {s}" for s in ORDER) + ".", ""]
    for status in ORDER[:-1]:
        hits = [r for r in rows if r["status"] == status]
        if hits:
            lines += [f"## {status} ({len(hits)})", "", MEANING[status], ""]
            for r in hits:
                lines.append(f"- **{r['id']} {r['parameter']}**: required {r['required']} [{r['source']}]. "
                             f"Found: {r['found'] or 'nothing'}"
                             + (f" (page {', '.join(map(str, r['pages']))})" if r["pages"] else "")
                             + ". " + "; ".join(r["reasons"]))
            lines.append("")
    if notes:
        lines += ["## Notes", ""] + [f"- {n}" for n in notes] + [""]
    ok = [r for r in rows if r["status"] == "OK"]
    lines += [f"## OK ({len(ok)})", ""] + [f"- {r['id']} {r['parameter']}: required {r['required']}, found {r['found']}"
                                           + (". Note: " + "; ".join(r["reasons"]) if r["reasons"] else "") for r in ok] + [""]
    lines += ["This is a comparison of the certificate with the requirements that were supplied. It is not a release.",
              "Requirements that are in no supplied document were not checked.", ""]
    path.write_text("\n".join(lines))


def main():
    workdir = Path(sys.argv[1])
    errors = []
    reqs, cert, checks = load(workdir, errors)
    values = {v["id"]: v for v in cert.get("values", []) if "id" in v}
    statements = {s["id"]: s for s in cert.get("statements", []) if "id" in s}
    check_by_req = {}
    for c in checks if isinstance(checks, list) else checks.get("checks", []):
        if c.get("requirement") in check_by_req:
            errors.append(f"checks.json: requirement {c.get('requirement')} appears twice")
        check_by_req[c.get("requirement")] = c
    req_ids = [r.get("id") for r in reqs.get("requirements", [])]
    for rid in check_by_req:
        if rid not in req_ids:
            errors.append(f"checks.json: requirement '{rid}' is not in requirements.json")
    if len(set(req_ids)) != len(req_ids):
        errors.append("requirements.json: requirement ids are not unique")

    rows = []
    for r in reqs.get("requirements", []):
        if not r.get("source"):
            errors.append(f"requirements.json {r.get('id')}: source is missing (document and place)")
        if r.get("basis") not in ("document", "model_memory"):
            errors.append(f"requirements.json {r.get('id')}: basis must be 'document' or 'model_memory'")
        check = check_by_req.get(r.get("id"))
        if check is None:
            errors.append(f"checks.json: no entry for requirement {r.get('id')}")
            continue
        status, found, pages, reasons = judge(r, check, values, statements, errors)
        rows.append({"id": r["id"], "group": r.get("group", ""), "status": status, "found": found, "pages": pages,
                     "parameter": " ".join(x for x in (r.get("parameter"), r.get("analysis") and f"({r['analysis']} analysis)") if x),
                     "required": limit_text(r), "source": r.get("source", ""), "reasons": reasons,
                     "linked": set((check.get("values") or []) + (check.get("statements") or []))})
    if errors:
        print("Fix these first:")
        for e in errors:
            print(" -", e)
        sys.exit(1)

    used = set().union(*[r["linked"] for r in rows]) if rows else set()
    unused = [x for x in list(values) + list(statements) if x not in used]
    notes = recompute(cert, rows) + [w for w in reqs.get("open_points", [])] + [w for w in cert.get("open_points", [])]
    if unused:
        names = [(values.get(x) or statements.get(x) or {}) for x in unused]
        notes.append("Reported in the certificate, but not required by the supplied documents: "
                     + ", ".join(str(n.get("parameter") or n.get("topic") or "?") for n in names) + ".")
    rows.sort(key=lambda r: (ORDER.index(r["status"]), req_ids.index(r["id"])))
    counts = {s: sum(1 for r in rows if r["status"] == s) for s in ORDER}

    out = workdir / "output"
    out.mkdir(exist_ok=True)
    write_xlsx(out / "report.xlsx", rows, reqs, cert, unused, notes)
    write_md(out / "report.md", rows, reqs, cert, notes, counts)
    (out / "result.json").write_text(json.dumps(
        {"counts": counts, "notes": notes,
         "checks": [{k: (sorted(v) if isinstance(v, set) else v) for k, v in r.items()} for r in rows]},
        indent=2, ensure_ascii=False))
    print(f"{len(rows)} requirements: " + ", ".join(f"{counts[s]} {s}" for s in ORDER) + f" -> {out}")


if __name__ == "__main__":
    main()

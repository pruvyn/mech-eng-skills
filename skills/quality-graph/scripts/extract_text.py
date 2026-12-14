"""Extract the text layer of a quality record PDF per page and list every identifier-like token on every page.

    python extract_text.py <workdir> <file.pdf> --id F01 [--role record|reference] [--batch 60] [--keep-all]

Writes into <workdir>/text/:
    <ID>/page_NNN.txt       text layer per page
    batches/<ID>_NNN.md     the candidate tokens in batches of --batch, to confirm or dismiss one batch at a time
    index.json              all files, their pages, pages without a text layer, all candidates
Run once per file. Running again for the same --id replaces its entry; candidate ids are stable as long as the
file does not change. A reference file (specification, letter without identifiers) gets its text dumped but no candidates.
"""
import argparse
import json
import re
from pathlib import Path

TOKEN = re.compile(r"[A-Za-z0-9]+(?:[-/._][A-Za-z0-9]+)*")
DATE = re.compile(r"^(?:\d{4}[-./]\d{1,2}[-./]\d{1,2}|\d{1,2}[-./]\d{1,2}[-./]\d{2,4})$")
DECIMAL = re.compile(r"^\d+[.,]\d+$")
UNIT_AFTER = re.compile(r"^\s?(?:mm|m|cm|kg|g|t|bar|barg|bar\(g\)|psi|°C|°F|C|MPa|N/mm2?|kN|J|h|min|s|%|ppm|pcs|"
                        r"in|HV\d*|HBW?|HRC|kJ/mm|A|V|TBq|Ci)\b")
STANDARD_BEFORE = re.compile(r"(?:\b(?:EN|ISO|ASTM|ASME|DIN|API|AWS|SA|SFA|BS|JIS|NACE|AD|IEC|ANSI|MSS)"
                             r"(?:\s+(?:SEC(?:TION)?|PART))?)\s*-?\s*$", re.I)
SCAN_SHARE = 0.7


def is_candidate(token, before, after, keep_all):
    has_digit = any(ch.isdigit() for ch in token)
    if not has_digit:
        return False
    digits_only = token.isdigit()
    if digits_only and len(token) < 4:
        return False
    if not digits_only and len(token) < 3:
        return False
    if keep_all:
        return True
    if DATE.match(token) or DECIMAL.match(token):
        return False
    if digits_only and UNIT_AFTER.match(after):
        return False
    if STANDARD_BEFORE.search(before):
        return False
    return True


def read_pdf(path):
    import pymupdf
    doc = pymupdf.open(path)
    pages = []
    for page in doc:
        text = page.get_text()
        area = abs(page.rect)
        covered = 0
        for img in page.get_images(full=True):
            for rect in page.get_image_rects(img[0]):
                covered = max(covered, abs(rect & page.rect) / area)
        pages.append({"text": text, "needs_image": covered > SCAN_SHARE or len(text.strip()) < 40})
    return pages


def candidates_of(page_text, keep_all):
    found = {}
    for line in page_text.splitlines():
        clean = re.sub(r"\s+", " ", line).strip()
        for m in TOKEN.finditer(clean):
            token = m.group(0)
            before, after = clean[:m.start()], clean[m.end():]
            if not is_candidate(token, before, after, keep_all):
                continue
            entry = found.setdefault(token, {"token": token, "count": 0, "before": before[-30:].strip(),
                                             "line": clean[:160]})
            entry["count"] += 1
    return list(found.values())


def write_batches(workdir, file_id, title, cands, size):
    folder = workdir / "text" / "batches"
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob(f"{file_id}_*.md"):
        old.unlink()
    names = []
    for n, start in enumerate(range(0, len(cands), size), 1):
        chunk = cands[start:start + size]
        name = f"{file_id}_{n:03d}"
        lines = [f"# Batch {name}: {file_id} ({title}), candidates {chunk[0]['id']} to {chunk[-1]['id']}", "",
                 f"Confirm or dismiss every candidate in coverage/{name}.json, unless you recorded it "
                 "on that page. See references/schema.md.", "",
                 "| Candidate | Page | Token | Text before | Line |", "|---|---|---|---|---|"]
        for c in chunk:
            cell = [c["id"], str(c["page"]), f"`{c['token']}`" + (f" x{c['count']}" if c["count"] > 1 else ""),
                    c["before"], c["line"]]
            lines.append("| " + " | ".join(x.replace("|", "/") for x in cell) + " |")
        (folder / f"{name}.md").write_text("\n".join(lines) + "\n")
        names.append({"batch": name, "first": chunk[0]["id"], "last": chunk[-1]["id"], "first_n": chunk[0]["n"],
                      "last_n": chunk[-1]["n"], "count": len(chunk)})
    return names


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("workdir")
    ap.add_argument("file")
    ap.add_argument("--id", required=True, help="short file id, e.g. F01, F02")
    ap.add_argument("--title", default="")
    ap.add_argument("--role", choices=["record", "reference"], default="record",
                    help="record: a quality record of the order; reference: a document without identifiers to check")
    ap.add_argument("--batch", type=int, default=60)
    ap.add_argument("--keep-all", action="store_true",
                    help="also list dates, decimals, numbers with a unit and numbers after a standard prefix")
    args = ap.parse_args()

    file_id = re.sub(r"[^A-Za-z0-9]", "", args.id).upper()
    workdir, path = Path(args.workdir), Path(args.file)
    pages = read_pdf(path)
    folder = workdir / "text" / file_id
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("page_*.txt"):
        old.unlink()
    for number, page in enumerate(pages, 1):
        (folder / f"page_{number:03d}.txt").write_text(page["text"])

    cands = []
    if args.role == "record":
        for number, page in enumerate(pages, 1):
            for c in candidates_of(page["text"], args.keep_all):
                cands.append({**c, "page": number})
    for i, c in enumerate(cands, 1):
        c["id"], c["n"], c["file"] = f"{file_id}-{i:05d}", i, file_id

    index_file = workdir / "text" / "index.json"
    index = json.loads(index_file.read_text()) if index_file.exists() else {"files": {}, "candidates": []}
    index["candidates"] = [c for c in index["candidates"] if c["file"] != file_id]
    batches = write_batches(workdir, file_id, args.title or path.name, cands, args.batch) if cands else []
    needs_image = [n for n, p in enumerate(pages, 1) if p["needs_image"]]
    index["files"][file_id] = {
        "file": path.name, "title": args.title, "role": args.role, "pages": len(pages),
        "pages_without_text": needs_image, "candidate_count": len(cands), "batches": batches,
        "keep_all": args.keep_all,
    }
    index["candidates"] += [{k: c[k] for k in ("id", "n", "file", "page", "token", "count", "before", "line")}
                            for c in cands]
    index_file.write_text(json.dumps(index, indent=1, ensure_ascii=False))

    print(f"{file_id}: {path.name}, {len(pages)} pages, role {args.role}, {len(cands)} candidates in "
          f"{len(batches)} batches")
    if needs_image:
        print(f"  pages without a usable text layer, read them as images: {', '.join(map(str, needs_image))}")
    for b in batches:
        print(f"  text/batches/{b['batch']}.md  {b['first']} to {b['last']}")


if __name__ == "__main__":
    main()

"""Link the record files of one or more orders into the quality graph and write graph.json, summary.md and
loose_ends.md.

    python build_graph.py <workdir> [--add <other workdir> ...]

Reads <workdir>/records/*.json (written by Claude for PDFs, by read_lists.py for Excel lists), the page texts
of extract_text.py in <workdir>/text/ and the coverage files in <workdir>/coverage/. Stops with a message
naming the file and entry if a record file is malformed. Identifiers are linked after normalization
("H-4711", "Heat 4711" and "4711" are one heat); every printed form is kept with its source and listed.
--add merges the records of further orders, so a heat or a supplier shared across orders becomes one node.
Writes <workdir>/output/graph.json, summary.md, loose_ends.md and <workdir>/coverage/open.md.
"""
import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import qg_lib as q


def page_texts(workdir):
    index_file = Path(workdir) / "text" / "index.json"
    if not index_file.exists():
        return {"files": {}, "candidates": []}, {}
    index = json.loads(index_file.read_text())
    texts = {}
    for fid, info in index["files"].items():
        for p in range(1, info["pages"] + 1):
            f = Path(workdir) / "text" / fid / f"page_{p:03d}.txt"
            texts[(fid, p)] = f.read_text() if f.exists() else ""
    return index, texts


def strings_of(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, (int, float)) and not isinstance(value, bool):
        yield str(value)
    elif isinstance(value, dict):
        for v in value.values():
            yield from strings_of(v)
    elif isinstance(value, list):
        for v in value:
            yield from strings_of(v)


def page_values(docs):
    values, checks = defaultdict(set), []
    for doc in docs:
        d = doc["document"]
        fid = d.get("file_id")
        if d.get("sheet") or not fid:
            continue
        for ent in doc["entities"]:
            page = ent["page"]
            key = (doc["_work"], fid, page)
            for own in (d.get("id"), d.get("number"), ent.get("scope")):
                if own:
                    values[key].add(q.norm_text(own))
            for own in strings_of({k: v for k, v in d.items() if k not in ("file", "file_id", "type", "pages")}):
                values[key].add(q.norm_text(own))
            if ent.get("id"):
                values[key].add(q.norm_text(ent["id"]))
                checks.append((doc, key, ent["id"], f"{ent['type']} id"))
            for s in strings_of(ent.get("attrs", {})):
                values[key].add(q.norm_text(s))
            for item in ent.get("attrs", {}).get("items", []) if ent["type"] == "certificate" else []:
                ik = (doc["_work"], fid, item.get("page") or page)
                values[ik].add(q.norm_text(item["heat"]))
                for s in strings_of(item):
                    values[ik].add(q.norm_text(s))
                checks.append((doc, ik, item["heat"], "certificate heat"))
            for ref in ent.get("refs", []):
                if ref.get("id"):
                    rk = (doc["_work"], fid, ref.get("page") or page)
                    values[rk].add(q.norm_text(ref["id"]))
                    checks.append((doc, rk, ref["id"], f"{ref['type']} reference"))
    return values, checks


def page_ranges(spec):
    pages = set()
    for part in str(spec).split(","):
        a, _, b = part.strip().partition("-")
        if a:
            pages.update(range(int(a), int(b or a) + 1))
    return pages


def coverage(workdir, tag, index, values):
    folder = Path(workdir) / "coverage"
    decided = {}
    rules = []
    if folder.is_dir():
        for f in sorted(folder.glob("*.json")):
            if f.name in ("images.json",):
                continue
            try:
                data = json.loads(f.read_text())
            except json.JSONDecodeError as e:
                raise q.RecordError(f"{f}: not valid JSON, line {e.lineno}: {e.msg}")
            if f.name == "rules.json":
                rules = data
                continue
            for entry in data:
                if not entry.get("candidate") or not (entry.get("dismiss") or entry.get("recorded_in")):
                    raise q.RecordError(f"{f}: every entry needs 'candidate' and 'dismiss' or 'recorded_in'.")
                decided[entry["candidate"]] = entry
    rule_hits = Counter()
    open_rows = []
    done = 0
    for c in index.get("candidates", []):
        key = (tag, c["file"], c["page"])
        tok = q.norm_text(c["token"])
        if any(tok in v for v in values.get(key, ())) or c["id"] in decided:
            done += 1
            continue
        hit = None
        for r in rules:
            if r.get("files") and c["file"] not in r["files"]:
                continue
            if r.get("pages") and c["page"] not in page_ranges(r["pages"]):
                continue
            if r.get("token") and r["token"] != c["token"]:
                continue
            if r.get("regex") and not re.search(r["regex"], c["token"]):
                continue
            if r.get("line_regex") and not re.search(r["line_regex"], c["line"]):
                continue
            hit = r
            break
        if hit:
            rule_hits[hit["id"]] += 1
            done += 1
        else:
            open_rows.append(c)
    unused = [r["id"] for r in rules if not rule_hits[r["id"]]]
    images_file = folder / "images.json"
    images = json.loads(images_file.read_text()) if images_file.exists() else []
    read = {(i["file"], int(i["page"])) for i in images}
    unread = [(fid, p) for fid, info in index.get("files", {}).items() if info.get("role", "record") == "record"
              for p in info.get("pages_without_text", []) if (fid, p) not in read]
    return {"candidates": len(index.get("candidates", [])), "done": done, "open": open_rows,
            "rule_hits": dict(rule_hits), "unused_rules": unused, "images": images, "unread_images": unread}


def write_open(workdir, cov):
    lines = ["# Open candidates", "",
             "Every identifier-like token on the PDF pages that is neither in a record nor dismissed. Record it in "
             "the document's record file, or dismiss it in coverage/<batch>.json (see references/schema.md).", ""]
    if not cov["open"]:
        lines.append("None.")
    else:
        lines += ["| Candidate | File | Page | Token | Line |", "|---|---|---|---|---|"]
        lines += [f"| {c['id']} | {c['file']} | {c['page']} | `{c['token']}` | {c['line'].replace('|', '/')} |"
                  for c in cov["open"]]
    folder = Path(workdir) / "coverage"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "open.md").write_text("\n".join(lines) + "\n")


def md_table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(str(x).replace("|", "/").replace("\n", " ") for x in r) + " |" for r in rows]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("workdir")
    ap.add_argument("--add", nargs="*", default=[], help="further work folders (other orders) to merge")
    args = ap.parse_args()
    works = [args.workdir] + args.add
    try:
        docs = []
        for i, w in enumerate(works):
            docs += q.load_records(w, f"W{i}")
        g = q.build(docs)
    except q.RecordError as e:
        print(f"STOPPED: {e}", file=sys.stderr)
        sys.exit(2)

    data = q.export(g)
    view = q.finish(data)
    warnings, scanned_values, covs = [], [], []
    pages_total = 0
    files_seen = set()
    for i, w in enumerate(works):
        tag = f"W{i}"
        index, texts = page_texts(w)
        wdocs = [d for d in docs if d["_work"] == tag]
        values, checks = page_values(wdocs)
        for fid, info in index.get("files", {}).items():
            pages_total += info["pages"]
        for doc in wdocs:
            d = doc["document"]
            files_seen.add((tag, d["file"]))
            fid = d.get("file_id")
            if fid and fid not in index.get("files", {}) and not d.get("sheet"):
                warnings.append(f"{d['id']}: file_id {fid} is not in text/index.json. Run extract_text.py for "
                                f"{d['file']} with --id {fid}.")
        for doc, key, value, what in checks:
            _, fid, page = key
            info = index.get("files", {}).get(fid)
            if not info:
                continue
            if page > info["pages"]:
                warnings.append(f"{doc['document']['id']}: {what} {value} on page {page}, but {info['file']} has "
                                f"{info['pages']} pages.")
                continue
            if page in info.get("pages_without_text", []):
                if not any(v[:4] == (doc["document"]["id"], info["file"], page, value) for v in scanned_values):
                    scanned_values.append((doc["document"]["id"], info["file"], page, value, what))
                continue
            if q.norm_text(value) not in q.norm_text(texts.get((fid, page), "")):
                warnings.append(f"{doc['document']['id']}: {what} '{value}' not found in the text of "
                                f"{info['file']} page {page}. A typing error, or the wrong page?")
        cov = coverage(w, tag, index, values)
        covs.append((w, cov))
        write_open(w, cov)
    pages_total += sum(1 for d in docs if d["document"].get("sheet"))

    order_info = {}
    for w in works:
        f = Path(w) / "order.json"
        if f.exists():
            info = json.loads(f.read_text())
            order_info.setdefault("orders", []).append(info)
    flags = [{"node": n["id"], **f} for n in data["nodes"] for f in n["flags"]]
    data["meta"] = {
        "orders": sorted({o for n in data["nodes"] for o in n["orders"]}),
        "order_info": order_info.get("orders", []),
        "documents": len(g.documents), "files": len(files_seen), "pages": pages_total,
        "counts": dict(Counter(n["type"] for n in data["nodes"])),
    }
    data["documents"] = [{k: v for k, v in d.items() if k not in ("path",)} for d in g.documents]
    data["flags"] = flags
    data["conflicts"] = g.conflicts
    data["unclear"] = g.unclear
    data["model_memory"] = g.memory
    data["coverage"] = [{"work": w, "candidates": c["candidates"], "done": c["done"], "open": len(c["open"]),
                         "unread_images": c["unread_images"]} for w, c in covs]
    data["value_warnings"] = warnings
    data["scanned_values"] = [{"doc": a, "file": b, "page": c, "value": d, "what": e} for a, b, c, d, e in scanned_values]

    out = Path(args.workdir) / "output"
    out.mkdir(parents=True, exist_ok=True)
    (out / "graph.json").write_text(json.dumps(data, indent=1, ensure_ascii=False, default=str) + "\n")
    write_summary(out, data, view, covs)
    write_loose_ends(out, data, view)

    open_total = sum(len(c["open"]) for _, c in covs)
    unread = sum(len(c["unread_images"]) for _, c in covs)
    print(f"graph: {len(data['nodes'])} nodes, {len(data['edges'])} edges, {len(g.documents)} documents, "
          f"{pages_total} pages -> {out / 'graph.json'}")
    print(f"flags: {len(flags)}, loose ends: {len(data['loose_ends'])}, conflicts: {len(g.conflicts)}, "
          f"unclear: {len(g.unclear)}, from model memory: {len(g.memory)}")
    print(f"coverage: {open_total} open candidates (coverage/open.md), {unread} scanned pages not marked as read")
    for wv in warnings:
        print(f"  WARNING {wv}")
    for w, c in covs:
        for r in c["unused_rules"]:
            print(f"  WARNING coverage rule {r} in {w} matched nothing")


def write_summary(out, data, view, covs):
    m = data["meta"]
    nodes = view.nodes
    L = ["# Quality graph: summary", ""]
    orders = ", ".join(m["orders"]) or "not stated"
    L.append(f"Orders: {orders}. {m['documents']} documents in {m['files']} files, {m['pages']} pages and list "
             f"sheets. {len(data['nodes'])} nodes, {len(data['edges'])} links.")
    L.append("")
    open_total = sum(len(c["open"]) for _, c in covs)
    unread = [x for _, c in covs for x in c["unread_images"]]
    if open_total or unread or data["value_warnings"]:
        L.append("**COVERAGE INCOMPLETE.** " + "; ".join(x for x in [
            f"{open_total} identifier candidates on the PDF pages neither recorded nor dismissed "
            "(coverage/open.md)" if open_total else "",
            f"{len(unread)} scanned pages not marked as read (coverage/images.json): "
            + ", ".join(f"{a} p. {b}" for a, b in unread) if unread else "",
            f"{len(data['value_warnings'])} recorded values not found on their page" if data["value_warnings"] else ""]
            if x) + ". Answers may miss links until this is done.")
    else:
        L.append("Coverage: every identifier candidate on the PDF pages is recorded or dismissed with a reason; "
                 "every scanned page is marked as read.")
    L += ["", "## Nodes by type", ""]
    L += md_table(["Type", "Nodes", "With own record", "Only named by others"],
                  [[q.TYPES[t]["label"], m["counts"].get(t, 0),
                    sum(1 for n in nodes.values() if n["type"] == t and n["defined"]),
                    sum(1 for n in nodes.values() if n["type"] == t and not n["defined"])]
                   for t in q.TYPES if m["counts"].get(t)])
    L += ["", "## Warnings on nodes", "",
          "Deterministic checks of the script. Each is a point for the quality manager, not a decision.", ""]
    rows = []
    for f in sorted(data["flags"], key=lambda f: (f["level"] != "hit", f["code"], f["node"])):
        n = nodes[f["node"]]
        rows.append([{"hit": "AFFECTED", "warn": "CHECK"}[f["level"]], f"{q.TYPES[n['type']]['label']} {n['tag']}",
                     f["text"], q.source_text(f.get("source"))])
    L += md_table(["Status", "Node", "Finding", "Source"], rows) if rows else ["None."]
    L += ["", "## Mass balance per heat", ""]
    rows = []
    for r in q.mass_balance(view):
        if r["status"] in ("over", "unclear", "no_certificate"):
            rows.append([r["status"].upper().replace("_", " "), nodes[r["heat"]]["tag"], r["text"],
                         q.source_text(r["cert_source"])])
    L += md_table(["Status", "Heat", "Finding", "Source"], rows) if rows else ["Every heat with a delivered "
                                                                                 "quantity covers its parts."]
    L += ["", "## Linked by normalization", "",
          "Different printed forms that the script treats as one identifier. Check that each group really is one.", ""]
    rows = []
    for n in data["nodes"]:
        if len(n["aliases"]) > 1:
            rows.append([q.TYPES[n["type"]]["label"], " = ".join(f"`{a['value']}`" for a in n["aliases"]),
                         "; ".join(f"`{a['value']}`: {q.source_text(a['sources'][0])}" for a in n["aliases"])])
    L += md_table(["Type", "Printed forms", "First source of each"], rows) if rows else ["None."]
    L += ["", "## NOT VERIFIED: from model memory", ""]
    if data["model_memory"]:
        L += md_table(["Node", "Attribute", "Value", "Recorded in"],
                      [[nodes[x["node"]]["tag"], x["attr"], x.get("value", ""), q.source_text(x["source"])]
                       for x in data["model_memory"]])
    else:
        L.append("Nothing. Every value comes from a document.")
    L += ["", "## Unclear readings", ""]
    L += md_table(["What", "Source", "Note"], [[u["what"], q.source_text(u["source"]), u.get("note", "")]
                                                for u in data["unclear"]]) if data["unclear"] else ["None."]
    if data["scanned_values"]:
        L += ["", "## Values read from scanned pages only", "",
              "No text layer to check them against. Compare with the page image.", ""]
        L += md_table(["Document", "Page", "Value", "What"],
                      [[f"{s['doc']} ({s['file']})", s["page"], s["value"], s["what"]] for s in data["scanned_values"]])
    if data["value_warnings"]:
        L += ["", "## Values not found on their page", ""] + [f"- {w}" for w in data["value_warnings"]]
    L += ["", "## Documents", ""]
    L += md_table(["Document", "Type", "File", "Pages / sheet", "Entities"],
                  [[d["id"], d["type"], d["file"], d.get("sheet") or d.get("pages", ""), d["entities"]]
                   for d in data["documents"]])
    (out / "summary.md").write_text("\n".join(L) + "\n")


def write_loose_ends(out, data, view):
    groups = [
        ("named_not_recorded", "Named in a record, but no record of it"),
        ("certificate_without_part", "Certificate heats that no part claims"),
        ("part_without_heat", "Parts without a heat"),
        ("cited_certificate_missing", "Parts citing a certificate that is not in the records"),
        ("cited_certificate_other_heat", "Parts citing a certificate of another heat"),
        ("report_without_instrument", "Dimensional reports without instrument number"),
        ("report_without_part", "Dimensional reports without part serial"),
        ("report_without_inspector", "NDT reports without inspector"),
        ("report_without_object", "NDT reports without weld or part"),
        ("weld_without_welder", "Welds without welder"),
        ("weld_without_ndt", "Welds without the NDT the weld map requires"),
        ("ncr_without_part", "NCRs without part"),
        ("no_qualification", "Welders without qualification validity"),
        ("no_calibration", "Instruments without calibration record"),
    ]
    L = ["# Loose ends", "",
         "References the script could not link, and records that are missing a link they should have. Each line "
         "says where it was found. A loose end is a question for the quality manager, not a verdict.", ""]
    by = defaultdict(list)
    for le in data["loose_ends"]:
        by[le["kind"]].append(le)
    total = 0
    for kind, title in groups:
        if by.get(kind):
            L += [f"## {title}", ""]
            L += md_table(["Finding", "Source"], [[x["text"], q.source_text(x["source"])] for x in by[kind]])
            L.append("")
            total += len(by[kind])
    if data.get("contradictions"):
        L += ["## Contradictions in dates and piece numbers", ""]
        L += md_table(["Finding", "Source"], [[c["text"], q.source_text(c["source"])] for c in data["contradictions"]])
        L.append("")
        total += len(data["contradictions"])
    if data["conflicts"]:
        L += ["## Contradictions between documents", ""]
        rows = []
        for c in data["conflicts"]:
            n = view.nodes[c["node"]]
            rows.append([f"{q.TYPES[n['type']]['label']} {n['tag']}", c["attr"],
                         "; ".join(f"{v['value']} ({q.source_text(v['source'])})" for v in c["values"])])
        L += md_table(["Node", "Attribute", "Values and sources"], rows) + [""]
        total += len(rows)
    if data["unclear"]:
        L += ["## Unreadable or uncertain references", ""]
        L += md_table(["What", "Source"], [[u["what"], q.source_text(u["source"])] for u in data["unclear"]]) + [""]
        total += len(data["unclear"])
    if not total:
        L.append("None.")
    (out / "loose_ends.md").write_text("\n".join(L) + "\n")


if __name__ == "__main__":
    main()

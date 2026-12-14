"""Render the quality graph and the saved query results as one self-contained, animated HTML viewer.

    python render_viewer.py <workdir> [--pdfs <folder with the original records>] [--out viewer.html]
                            [--intro-pages 3] [--stack-pages 12] [--limit 400]

Reads <workdir>/output/graph.json and every saved query in <workdir>/output/queries/*.json. Writes
<workdir>/output/viewer.html: no server, no internet, opens from file://. The first tab shows how the graph was
built: small thumbnails of up to --stack-pages record pages (scanned pages included), then up to --intro-pages
records with the extracted identifiers highlighted (found on the page by their text; scanned pages are skipped),
then the identifiers fly into the graph. Each saved query
becomes a tab whose view follows the query: flow for a trace, time axis for a date window, radial for a common
cause, container for the mass balance, matrix for NCR patterns, tree for the evidence of a part. Above --limit
nodes the overview shows dots without labels and each question shows only its own subgraph.
Without --pdfs the folder above <workdir> is searched for the files; pages it cannot find become sketches.
"""
import argparse
import base64
import json
from pathlib import Path

import qg_lib as q

COLORS = {"supplier": "#94a3b8", "certificate": "#5eead4", "heat": "#a78bfa", "lot": "#c084fc", "part": "#60a5fa",
          "assembly": "#818cf8", "machine": "#e2e8f0", "hold_point": "#f472b6", "welder": "#fb923c",
          "wps": "#fdba74", "ndt_inspector": "#fda4af", "weld": "#fcd34d", "ndt_report": "#67e8f9",
          "ht_batch": "#e879f9", "ncr": "#fca5a5", "dim_report": "#7dd3fc", "instrument": "#c4b5fd"}
DOC_PRIORITY = ["material_certificate", "weld_map", "dimensional_report", "ndt_report", "heat_treatment_record",
                "supplier_notice", "itp"]


def find_pdf(name, roots):
    for root in roots:
        for p in root.rglob(name):
            if p.is_file():
                return p
    return None


def intro_pages(data, records_dir, workdir, count):
    import pymupdf
    docs = {}
    for f in sorted((Path(workdir) / "records").glob("*.json")):
        rec = json.loads(f.read_text())
        d = rec["document"]
        if d.get("sheet") or not d["file"].lower().endswith(".pdf"):
            continue
        docs.setdefault(d["type"], []).append(rec)
    roots = [Path(records_dir)] if records_dir else [Path(workdir).resolve().parent]
    picked = []
    for dtype in DOC_PRIORITY + sorted(set(docs) - set(DOC_PRIORITY)):
        if len(picked) >= count:
            break
        for rec in docs.get(dtype, []):
            page = build_page(rec, roots, data, pymupdf)
            if page and len(page["boxes"]) >= 2:
                picked.append(page)
                break
    return picked


def stack_pages(records_dir, workdir, count):
    import pymupdf
    roots = [Path(records_dir)] if records_dir else [Path(workdir).resolve().parent]
    by_type, seen = {}, set()
    for f in sorted((Path(workdir) / "records").glob("*.json")):
        rec = json.loads(f.read_text())
        d = rec["document"]
        if d.get("sheet") or not d["file"].lower().endswith(".pdf"):
            continue
        pno = min((e.get("page") or 1 for e in rec["entities"]), default=1)
        if (d["file"], pno) in seen:
            continue
        seen.add((d["file"], pno))
        by_type.setdefault(d["type"], []).append((d, pno))
    order = DOC_PRIORITY + sorted(set(by_type) - set(DOC_PRIORITY))
    queue = [list(by_type.get(t, [])) for t in order]
    out = []
    while len(out) < count and any(queue):
        for lst in queue:
            if lst and len(out) < count:
                d, pno = lst.pop(0)
                path = find_pdf(d["file"], roots)
                if not path:
                    continue
                doc = pymupdf.open(path)
                if pno > len(doc):
                    continue
                page = doc[pno - 1]
                w = page.rect.width
                pix = page.get_pixmap(matrix=pymupdf.Matrix(150 / w, 150 / w))
                out.append({"img": "data:image/jpeg;base64," + base64.b64encode(pix.tobytes("jpeg", jpg_quality=50))
                            .decode(), "w": w, "h": page.rect.height, "title": f"{d['file']} p. {pno}",
                            "scanned": len(page.get_text().strip()) < 40})
    return out


def page_values(rec):
    out = []
    for ent in rec["entities"]:
        if ent.get("id"):
            out.append((ent["page"], ent["type"], ent["id"], ent.get("scope")))
        for item in ent.get("attrs", {}).get("items", []) if ent["type"] == "certificate" else []:
            out.append((item.get("page") or ent["page"], "heat", item["heat"], None))
        for ref in ent.get("refs", []):
            if ref.get("id"):
                out.append((ref.get("page") or ent["page"], ref["type"], ref["id"], ref.get("scope")))
    return out


def build_page(rec, roots, data, pymupdf):
    d = rec["document"]
    values = page_values(rec)
    if not values:
        return None
    pno = values[0][0]
    path = find_pdf(d["file"], roots)
    nodes = {n["id"] for n in data["nodes"]}
    boxes, seen = [], set()
    if path:
        doc = pymupdf.open(path)
        if pno > len(doc):
            return None
        page = doc[pno - 1]
        if len(page.get_text().strip()) < 40:
            return None
        w, h = page.rect.width, page.rect.height
        for p, kind, value, scope in values:
            nid = q.node_id(kind, value, scope)
            if p != pno or nid in seen or nid not in nodes:
                continue
            hits = page.search_for(str(value))
            if not hits:
                continue
            r = hits[0]
            seen.add(nid)
            boxes.append({"x": r.x0 / w, "y": r.y0 / h, "w": (r.x1 - r.x0) / w, "h": (r.y1 - r.y0) / h,
                          "node": nid, "value": str(value)})
        pix = page.get_pixmap(matrix=pymupdf.Matrix(560 / w, 560 / w))
        img = "data:image/jpeg;base64," + base64.b64encode(pix.tobytes("jpeg", jpg_quality=60)).decode()
        size = {"w": w, "h": h}
    else:
        img, size = None, {"w": 595, "h": 842}
        for i, (p, kind, value, scope) in enumerate(values[:12]):
            nid = q.node_id(kind, value, scope)
            if nid in seen or nid not in nodes:
                continue
            seen.add(nid)
            boxes.append({"x": 0.08, "y": 0.1 + 0.06 * len(boxes), "w": 0.4, "h": 0.03, "node": nid, "value": str(value)})
    boxes.sort(key=lambda b: (round(b["y"], 2), b["x"]))
    return {"img": img, **size, "title": f"{d['file']} p. {pno}", "boxes": boxes[:9]}


def compact(data):
    nodes = []
    for n in data["nodes"]:
        nodes.append({"id": n["id"], "type": n["type"], "tag": n["tag"], "label": n["label"], "detail": n["detail"],
                      "flags": [{"level": f["level"], "text": f["text"], "source": q.source_text(f.get("source"))}
                                for f in n["flags"]],
                      "src": [q.source_text(s) for s in ([q.first_source(n)] + [s for s in n["sources"]
                                                                                 if s is not q.first_source(n)])[:3]],
                      "mem": bool(n["memory"]), "unc": bool(n["unclear"]),
                      "alias": [a["value"] for a in n["aliases"]]})
    edges = [[e["from"], e["to"], q.source_text(e["sources"][0]) if e["sources"] else ""] for e in data["edges"]]
    return nodes, edges


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("workdir")
    ap.add_argument("--pdfs", help="folder with the original record files, for the page thumbnails")
    ap.add_argument("--out")
    ap.add_argument("--intro-pages", type=int, default=3)
    ap.add_argument("--stack-pages", type=int, default=12)
    ap.add_argument("--limit", type=int, default=400)
    a = ap.parse_args()
    try:
        data, gpath = q.load_graph(a.workdir)
    except q.RecordError as e:
        raise SystemExit(f"STOPPED: {e}")
    q.View(data)
    nodes, edges = compact(data)
    qdir = gpath.parent / "queries"
    queries = sorted((json.loads(f.read_text()) for f in qdir.glob("*.json")), key=lambda r: r.get("seq", 99)) \
        if qdir.is_dir() else []
    loose = [{"status": "warn", "pill": "LOOSE END", "item": le["kind"].replace("_", " "), "detail": le["text"],
              "source": q.source_text(le.get("source")), "node": le.get("node")} for le in data["loose_ends"]]
    loose = [{"status": "hit", "pill": "CONTRADICTION", "item": c["code"].replace("_", " ").lower(), "detail": c["text"],
               "source": q.source_text(c.get("source")), "node": c["nodes"][0]} for c in data.get("contradictions", [])] + loose
    m = data["meta"]
    info = (m.get("order_info") or [{}])[0]
    orders = ", ".join(m["orders"]) or "quality records"
    sub = " · ".join(x for x in [f"Order {orders}", info.get("company", ""), info.get("description", ""),
                                       "fictitious data" if info.get("fictitious") else ""] if x)
    intro = intro_pages(data, a.pdfs, a.workdir, a.intro_pages) if a.intro_pages else []
    stack = stack_pages(a.pdfs, a.workdir, a.stack_pages) if a.stack_pages and intro else []
    types = {k: {"label": v["label"], "band": v["band"], "col": v["col"], "rank": v["rank"], "color": COLORS[k]}
             for k, v in q.TYPES.items()}
    payload = {
        "types": types, "nodes": nodes, "edges": edges, "queries": queries, "loose": loose, "intro": intro, "stack": stack,
        "limit": a.limit, "subtitle": sub,
        "meta": {"documents": m["documents"], "pages": m["pages"], "counts": m["counts"]},
        "intro_question": f"Build the quality graph for order {orders}.",
        "intro_answer": f"Claude read {m['documents']} documents with {m['pages']} pages and list sheets. Python "
                        f"linked them into {len(nodes)} nodes and {len(edges)} links. Every node points to the page "
                        "it came from.",
    }
    template = (Path(__file__).parent / "viewer_template.html").read_text()
    html = template.replace("__DATA__", json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
                            .replace("</", "<\\/")).replace("__TITLE__", f"Quality graph, order {orders}")
    out = Path(a.out) if a.out else gpath.parent / "viewer.html"
    out.write_text(html)
    print(f"viewer: {out} ({len(html) // 1024} KB), {len(queries)} question tabs, {len(intro)} intro pages")


if __name__ == "__main__":
    main()

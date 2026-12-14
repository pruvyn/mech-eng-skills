"""Shared code of the quality-graph scripts: node types, identifier normalization, loading and checking the
record files, building the graph, the deterministic checks (flags, loose ends, mass balance) and navigation
helpers for the queries. Used by build_graph.py, graph_query.py and render_viewer.py; no command line of its own.
"""
import json
import re
from collections import defaultdict, deque
from datetime import date
from pathlib import Path

TYPES = {
    "supplier": dict(rank=0, band="supply", col=0, label="Supplier"),
    "certificate": dict(rank=1, band="supply", col=1, label="Certificate"),
    "heat": dict(rank=2, band="supply", col=2, label="Heat"),
    "lot": dict(rank=2.5, band="supply", col=2, label="Forging lot"),
    "part": dict(rank=6, band="supply", col=3, label="Part"),
    "assembly": dict(rank=7, band="supply", col=4, label="Assembly"),
    "machine": dict(rank=8, band="supply", col=5, label="Machine"),
    "hold_point": dict(rank=9, band="supply", col=6, label="ITP hold point"),
    "welder": dict(rank=3, band="evidence", col=0, label="Welder"),
    "wps": dict(rank=3, band="evidence", col=0, label="WPS"),
    "ndt_inspector": dict(rank=3, band="evidence", col=0, label="NDT inspector"),
    "weld": dict(rank=4, band="evidence", col=1, label="Weld"),
    "ndt_report": dict(rank=4.5, band="evidence", col=2, label="NDT report"),
    "ht_batch": dict(rank=3, band="evidence", col=3, label="Heat treatment"),
    "ncr": dict(rank=5, band="evidence", col=4, label="NCR"),
    "dim_report": dict(rank=5, band="evidence", col=5, label="Dim. report"),
    "instrument": dict(rank=3, band="evidence", col=6, label="Instrument"),
}
RECORD_TYPES = {"weld", "ndt_report", "dim_report", "ncr", "ht_batch"}
PRODUCT_TYPES = {"part", "assembly", "machine", "hold_point"}
NO_RECORD_NEEDED = {"supplier", "lot", "wps"}
STOCK_FORMS = {"bar", "plate", "sheet", "pipe", "tube", "wire", "strip", "coil", "profile", "section"}
PREFIX_WORDS = {
    "heat": r"^(HEAT|MELT|CAST|CHARGE)\s*(NO\.?|NR\.?|NUMBER)?\s*[:#]?\s*",
    "welder": r"^WELDER\s*(ID|NO\.?)?\s*[:#]?\s*",
    "certificate": r"^(CERTIFICATE|CERT\.?)\s*(NO\.?|NR\.?)?\s*[:#]?\s*",
    "ncr": r"^NCR\s*(NO\.?)?\s*[:#]?\s*(?=NCR)",
}
LEGAL_FORMS = r"\b(AG|GMBH|LTD|LIMITED|CO|INC|SA|SPA|BV|LLC|PLC|KG|SE|NV|AB|AS|OY|SRL|SARL)\b\.?"
SEPARATORS = r"[\s\-_/.:#,()]"
UNITS_KG = {"kg": 1.0, "t": 1000.0, "tonne": 1000.0, "lb": 0.45359237, "lbs": 0.45359237, "g": 0.001}
PASS_WORDS = ("pass", "passed", "ok", "in tolerance", "within tolerance", "accepted", "conform")
FAIL_WORDS = ("fail", "failed", "nok", "not ok", "out of tolerance", "rejected", "not conform", "nonconform")
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


class RecordError(Exception):
    pass


def norm_key(kind, raw):
    s = str(raw).upper().strip()
    if kind in PREFIX_WORDS:
        s = re.sub(PREFIX_WORDS[kind], "", s)
    if kind == "supplier":
        s = re.sub(LEGAL_FORMS, " ", s)
    s = re.sub(SEPARATORS, "", s)
    if kind == "heat":
        s = re.sub(r"^H(?=\d)", "", s)
    return s


def norm_text(raw):
    return re.sub(SEPARATORS, "", str(raw).upper())


def node_id(kind, raw, scope=None):
    key = norm_key(kind, raw)
    if scope:
        key = norm_text(scope) + "/" + key
    return f"{kind}:{key}"


def parse_iso(value):
    if value in (None, ""):
        return None
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def show_date(value):
    d = parse_iso(value)
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}" if d else (str(value) if value else "")


def cal_result(text):
    t = str(text or "").lower()
    if any(w in t for w in FAIL_WORDS):
        return "fail"
    if any(w in t for w in PASS_WORDS):
        return "pass"
    return "unclear"


def to_kg(value, unit):
    if value in (None, ""):
        return None
    try:
        v = float(str(value).replace(",", "."))
    except ValueError:
        return None
    factor = UNITS_KG.get(str(unit or "kg").strip().lower())
    return v * factor if factor else None


def source_text(src):
    if not src:
        return ""
    if src.get("sheet"):
        text = f"{src['file']}, sheet {src['sheet']}, row {src['row']}"
    elif src.get("page"):
        text = f"{src['file']} p. {src['page']}"
    else:
        text = src.get("file", "")
    doc = src.get("doc", "")
    if doc and norm_text(doc) not in norm_text(src.get("file", "")):
        text += f" ({doc})"
    return text


def sources_short(sources):
    by = {}
    for s in sources:
        loc = f"row {s['row']}" if s.get("sheet") else f"p. {s.get('page')}"
        by.setdefault(s["file"], [])
        if loc not in by[s["file"]]:
            by[s["file"]].append(loc)
    out = []
    for f, locs in by.items():
        kind = locs[0].split(" ")[0]
        nums = sorted((x.split(" ", 1)[1] for x in locs), key=lambda v: (len(v), v))
        out.append(f"{f} {kind}{'s' if len(nums) > 1 and kind == 'row' else ''} {', '.join(nums)}")
    return "; ".join(out)


DATE_FIELDS = re.compile(r"(^date$|_date$|^valid_until$|^valid_from$)")


def check_dates(attrs, where):
    for k, v in attrs.items():
        if DATE_FIELDS.search(k) and v not in (None, "") and not parse_iso(v):
            raise RecordError(f"{where}: attribute '{k}' = {v!r} is not a date YYYY-MM-DD. Convert the printed "
                              f"date and keep the original in '{k}_as_printed'.")
        if isinstance(v, dict):
            check_dates(v, f"{where}, {k}")
        if isinstance(v, list):
            for i, item in enumerate(v):
                if isinstance(item, dict):
                    check_dates(item, f"{where}, {k}[{i}]")


def load_records(workdir, tag):
    folder = Path(workdir) / "records"
    if not folder.is_dir():
        raise RecordError(f"{folder} does not exist. Write one record file per document there first.")
    docs = []
    for path in sorted(folder.glob("*.json")):
        try:
            data = json.loads(path.read_text())
        except json.JSONDecodeError as e:
            raise RecordError(f"{path}: not valid JSON, line {e.lineno} column {e.colno}: {e.msg}")
        validate(data, path)
        data["_path"], data["_work"] = str(path), tag
        docs.append(data)
    if not docs:
        raise RecordError(f"{folder} has no record files (*.json).")
    return docs


def validate(data, path):
    if not isinstance(data, dict) or "document" not in data or "entities" not in data:
        raise RecordError(f"{path}: a record file is an object with 'document' and 'entities'.")
    doc = data["document"]
    for key in ("id", "type", "file"):
        if not doc.get(key):
            raise RecordError(f"{path}: document.{key} is missing.")
    if not isinstance(data["entities"], list):
        raise RecordError(f"{path}: 'entities' must be a list.")
    tabular = bool(doc.get("sheet"))
    for i, ent in enumerate(data["entities"], 1):
        where = f"{path}: entity {i}"
        if not isinstance(ent, dict):
            raise RecordError(f"{where} is not an object.")
        if ent.get("type") not in TYPES:
            raise RecordError(f"{where}: type {ent.get('type')!r} is not one of {', '.join(TYPES)}.")
        where += f" ({ent['type']} {ent.get('id')})"
        if ent.get("id") in (None, "") and "id" not in (ent.get("unclear") or []):
            raise RecordError(f"{where}: id is empty. An unreadable id is null with \"unclear\": [\"id\"].")
        if tabular:
            if not isinstance(ent.get("row"), int):
                raise RecordError(f"{where}: 'row' (spreadsheet row number) is missing.")
        elif not isinstance(ent.get("page"), int) or ent["page"] < 1:
            raise RecordError(f"{where}: 'page' (page of the PDF file, from 1) is missing or not a number.")
        attrs = ent.get("attrs", {})
        if not isinstance(attrs, dict):
            raise RecordError(f"{where}: 'attrs' must be an object.")
        check_dates(attrs, where)
        for item in attrs.get("items", []) if ent["type"] == "certificate" else []:
            if not isinstance(item, dict) or not item.get("heat"):
                raise RecordError(f"{where}: every certificate item needs 'heat'.")
        for cal in attrs.get("calibrations", []) if ent["type"] == "instrument" else []:
            if not parse_iso(cal.get("date")):
                raise RecordError(f"{where}: every calibration needs a 'date' YYYY-MM-DD.")
        for j, ref in enumerate(ent.get("refs", []), 1):
            if not isinstance(ref, dict) or ref.get("type") not in TYPES:
                raise RecordError(f"{where}: ref {j} needs a 'type' out of {', '.join(TYPES)}.")
            if ref.get("id") in (None, "") and not ref.get("unclear"):
                raise RecordError(f"{where}: ref {j} has no id. An unreadable one is null with \"unclear\": true.")
        for key in ("unclear", "memory"):
            if key in ent and not isinstance(ent[key], list):
                raise RecordError(f"{where}: '{key}' must be a list of attribute names.")


def doc_source(doc, ent_or_ref, fallback=None):
    d = doc["document"]
    src = {"doc": d["id"], "file": d["file"], "work": doc["_work"], "dtype": d["type"]}
    if d.get("order"):
        src["order"] = d["order"]
    if d.get("sheet"):
        src["sheet"] = d["sheet"]
        src["row"] = ent_or_ref.get("row") or (fallback or {}).get("row")
    else:
        src["page"] = ent_or_ref.get("page") or (fallback or {}).get("page")
        src["file_id"] = d.get("file_id")
    return src


class Graph:
    def __init__(self):
        self.nodes, self.edges, self.conflicts, self.unclear, self.memory = {}, {}, [], [], []
        self.documents = []

    def node(self, kind, raw, scope, src, defined):
        nid = node_id(kind, raw, scope)
        n = self.nodes.get(nid)
        if n is None:
            n = self.nodes[nid] = {"id": nid, "type": kind, "tag": str(raw), "scope": scope, "attrs": {},
                                   "attr_src": {}, "sources": [], "aliases": {}, "defined": False, "flags": [],
                                   "unclear": [], "memory": [], "orders": set()}
        if defined and not n["defined"]:
            n["defined"], n["tag"] = True, str(raw)
        if defined:
            n.setdefault("defined_by", []).append(src)
        n["aliases"].setdefault(str(raw), []).append(src)
        if src not in n["sources"]:
            n["sources"].append(src)
        if src.get("order"):
            n["orders"].add(src["order"])
        return n

    def merge_attrs(self, n, attrs, src):
        for k, v in attrs.items():
            if k == "calibrations":
                have = n["attrs"].setdefault(k, [])
                for cal in v:
                    entry = {**cal, "result_class": cal_result(cal.get("result")), "source": src}
                    if not any(c["date"] == entry["date"] and c.get("result") == entry.get("result") for c in have):
                        have.append(entry)
                continue
            if k == "items":
                have = n["attrs"].setdefault(k, [])
                for item in v:
                    have.append({**item, "source": {**src, "page": item.get("page") or src.get("page")}})
                continue
            if k in n["attrs"] and n["attrs"][k] != v and v not in (None, ""):
                if n["attrs"][k] in (None, ""):
                    n["attrs"][k], n["attr_src"][k] = v, src
                    continue
                self.conflicts.append({"node": n["id"], "attr": k, "values": [
                    {"value": n["attrs"][k], "source": n["attr_src"][k]}, {"value": v, "source": src}]})
                continue
            if k not in n["attrs"] or n["attrs"][k] in (None, ""):
                n["attrs"][k], n["attr_src"][k] = v, src

    def edge(self, a, b, src, unclear=False, rel=None):
        ra, rb = TYPES[a["type"]]["rank"], TYPES[b["type"]]["rank"]
        if ra > rb:
            a, b = b, a
        if a["id"] == b["id"]:
            return
        key = (a["id"], b["id"])
        e = self.edges.get(key)
        if e is None:
            e = self.edges[key] = {"from": a["id"], "to": b["id"], "rel": rel or f"{a['type']}>{b['type']}",
                                   "sources": [], "unclear": unclear}
        e["unclear"] = e["unclear"] and unclear
        if src not in e["sources"]:
            e["sources"].append(src)


def build(docs):
    g = Graph()
    seen_docs = {}
    for doc in docs:
        d = doc["document"]
        key = d["id"]
        if key in seen_docs:
            raise RecordError(f"document id {key} appears twice: {seen_docs[key]} and {doc['_path']}. "
                              "Document ids must be unique, also across orders.")
        seen_docs[key] = doc["_path"]
        g.documents.append({**{k: v for k, v in d.items()}, "work": doc["_work"], "path": doc["_path"],
                            "entities": len(doc["entities"])})
        for ent in doc["entities"]:
            src = doc_source(doc, ent)
            if ent.get("id") in (None, ""):
                g.unclear.append({"what": f"{ent['type']} with unreadable id", "source": src,
                                  "note": ent.get("note", "")})
                continue
            n = g.node(ent["type"], ent["id"], ent.get("scope"), src, True)
            attrs = dict(ent.get("attrs", {}))
            g.merge_attrs(n, attrs, src)
            if ent.get("origin") == "model_memory":
                n["memory"].append({"attr": "*", "source": src})
                g.memory.append({"node": n["id"], "attr": "whole record", "source": src})
            for a in ent.get("memory", []):
                n["memory"].append({"attr": a, "source": src})
                g.memory.append({"node": n["id"], "attr": a, "value": attrs.get(a), "source": src})
            for a in ent.get("unclear", []):
                n["unclear"].append({"attr": a, "source": src})
                g.unclear.append({"what": f"{TYPES[n['type']]['label']} {n['tag']}: '{a}' not readable with "
                                          "certainty", "node": n["id"], "source": src, "note": ent.get("note", "")})
            for item in attrs.get("items", []) if ent["type"] == "certificate" else []:
                isrc = {**src, "page": item.get("page") or src.get("page")}
                h = g.node("heat", item["heat"], None, isrc, True)
                g.edge(n, h, isrc)
                if item.get("unclear"):
                    g.unclear.append({"what": f"Certificate {n['tag']}, heat {item['heat']}: "
                                              f"{', '.join(item['unclear'])} not readable with certainty",
                                      "node": n["id"], "source": isrc})
            for ref in ent.get("refs", []):
                rsrc = doc_source(doc, ref, ent)
                if ref.get("id") in (None, ""):
                    g.unclear.append({"what": f"{TYPES[n['type']]['label']} {n['tag']} names a "
                                              f"{TYPES[ref['type']]['label'].lower()} that is not readable",
                                      "node": n["id"], "source": rsrc, "note": ref.get("note", "")})
                    continue
                m = g.node(ref["type"], ref["id"], ref.get("scope"), rsrc, False)
                if ref.get("origin") == "model_memory":
                    g.memory.append({"node": n["id"], "attr": f"link to {m['tag']}", "source": rsrc})
                g.edge(n, m, rsrc, unclear=bool(ref.get("unclear")), rel=ref.get("rel"))
                if ref.get("unclear"):
                    g.unclear.append({"what": f"{TYPES[n['type']]['label']} {n['tag']} -> "
                                              f"{TYPES[m['type']]['label'].lower()} {ref['id']}: reading not certain",
                                      "node": n["id"], "source": rsrc})
    link_mentions(g)
    reduce_supplier_edges(g)
    return g


MENTION = re.compile(r"\b[A-Z]{1,5}-?\d[A-Z0-9-]*\b")
MENTION_TYPES = ["weld", "ndt_report", "dim_report", "part", "heat", "ht_batch"]


def link_mentions(g):
    for n in list(g.nodes.values()):
        if n["type"] != "ncr":
            continue
        text = " ".join(str(n["attrs"].get(k) or "") for k in ("description", "disposition", "root_cause"))
        scope = norm_text(n["attrs"].get("machine") or "")
        src = {**(n.get("defined_by") or n["sources"])[0], "note": "linked from free text"}
        for token in sorted(set(MENTION.findall(text.upper()))):
            for kind in MENTION_TYPES:
                key = norm_key(kind, token)
                hits = [m for m in g.nodes.values() if m["type"] == kind and m["defined"] and m["id"] != n["id"]
                        and (m["id"].split(":", 1)[1] == key or m["id"].split(":", 1)[1] == f"{scope}/{key}")]
                if len(hits) == 1:
                    g.edge(n, hits[0], src, rel="named in NCR text")
                    break


def adjacency(edges):
    down, up = defaultdict(list), defaultdict(list)
    for e in edges:
        down[e["from"]].append(e["to"])
        up[e["to"]].append(e["from"])
    return down, up


def reach(start, nbrs, stop=None):
    seen, queue = {start: 0}, deque([start])
    while queue:
        cur = queue.popleft()
        for nxt in nbrs.get(cur, []):
            if nxt not in seen:
                seen[nxt] = seen[cur] + 1
                if not (stop and stop(nxt)):
                    queue.append(nxt)
    seen.pop(start)
    return seen


def reduce_supplier_edges(g):
    edges = list(g.edges.values())
    for e in edges:
        if not e["from"].startswith("supplier:") or not e["to"].startswith(("part:", "heat:")):
            continue
        others = [x for x in edges if x is not e]
        _, up = adjacency(others)
        if e["from"] in reach(e["to"], up):
            del g.edges[(e["from"], e["to"])]


class View:
    def __init__(self, data):
        self.data = data
        self.nodes = {n["id"]: n for n in data["nodes"]}
        self.edges = data["edges"]
        self.down, self.up = adjacency(self.edges)

    def n(self, nid):
        return self.nodes[nid]

    def children(self, nid, kind=None):
        return [x for x in self.down.get(nid, []) if kind is None or self.nodes[x]["type"] == kind]

    def parents(self, nid, kind=None):
        return [x for x in self.up.get(nid, []) if kind is None or self.nodes[x]["type"] == kind]

    def descendants(self, nid):
        return reach(nid, self.down)

    def ancestors(self, nid):
        return reach(nid, self.up)

    def machines_of(self, nid):
        if self.nodes[nid]["type"] == "machine":
            return [nid]
        return sorted(x for x in self.descendants(nid) if self.nodes[x]["type"] == "machine")

    def shipped(self, nid):
        return any(self.nodes[m]["attrs"].get("shipped_date") for m in self.machines_of(nid))

    def edge(self, a, b):
        for e in self.edges:
            if {e["from"], e["to"]} == {a, b}:
                return e
        return None

    def edge_source(self, a, b):
        for e in self.edges:
            if {e["from"], e["to"]} == {a, b}:
                return e["sources"][0] if e["sources"] else None
        return None


DEFINING = {"part": ["as_built"], "assembly": ["as_built"], "machine": ["shipping_release", "as_built"],
            "heat": ["material_certificate"], "welder": ["welder_qualifications"],
            "ndt_inspector": ["ndt_qualifications"], "instrument": ["calibration_register"], "ncr": ["ncr_log"],
            "weld": ["weld_map"], "supplier": ["material_certificate"], "certificate": ["material_certificate"], "ht_batch": ["heat_treatment_record"]}


def first_source(n):
    for dtype in DEFINING.get(n["type"], []):
        for s in n["sources"]:
            if s.get("dtype") == dtype:
                return s
    own = [s for s in n.get("defined_by", [])]
    if own:
        return own[0]
    return n["sources"][0] if n["sources"] else None


def calibration_state(n):
    cals = sorted(n["attrs"].get("calibrations", []), key=lambda c: c["date"])
    fails = [c for c in cals if c["result_class"] == "fail"]
    if not fails:
        return None
    fail = fails[-1]
    passes = [c for c in cals if c["result_class"] == "pass" and c["date"] < fail["date"]]
    return {"fail": fail, "last_pass": passes[-1] if passes else None}


def describe(n, view=None):
    a, t = n["attrs"], n["type"]
    tag = n["tag"]
    if t == "part":
        desc = a.get("description") or tag
        mach = view.machines_of(n["id"]) if view else []
        label = f"{desc} · {view.nodes[mach[0]]['tag']}" if mach else desc
        detail = f"Serial {tag}" + (f", {a['part_type']}" if a.get("part_type") else "")
    elif t == "certificate":
        label = f"{a.get('cert_type', '')} {tag}".strip()
        heats = ", ".join(i["heat"] for i in a.get("items", []))
        detail = " ".join(x for x in [f"EN 10204 {a['cert_type']}" if a.get("cert_type") else "",
                                      f"heat {heats}" if heats else "", a.get("grade", "")] if x)
    elif t == "weld":
        label = f"{tag} · {show_date(a.get('date'))}" if a.get("date") else tag
        detail = a.get("description", "")
    elif t in ("dim_report", "ndt_report"):
        label = f"{tag} · {show_date(a.get('date'))}" if a.get("date") else tag
        detail = " ".join(x for x in [a.get("method", ""), a.get("result", "")] if x)
    elif t == "ncr":
        label = f"{tag} {a.get('cause', '')}".strip()
        detail = ", ".join(x for x in [a.get("description", ""), a.get("status", "")] if x)
    elif t == "instrument":
        kind = (a.get("description") or "").split(" ")[0].lower()
        label = f"{tag} {kind}".strip()
        detail = a.get("description", "")
    elif t == "welder":
        label = f"Welder {tag}"
        detail = f"Qualification valid until {show_date(a['valid_until'])}" if a.get("valid_until") else \
            "No qualification record"
    elif t == "ndt_inspector":
        label = f"{tag} {a.get('name', '')}".strip()
        detail = f"{a.get('methods', '')} level {a.get('level', '')}, valid until {show_date(a.get('valid_until'))}" \
            if a.get("valid_until") else "No qualification record"
    elif t == "hold_point":
        label = f"{tag} {a.get('description', '')}".strip()
        detail = (a.get("status") or "") + (f", signed {show_date(a['date'])}" if a.get("date") else "")
    elif t == "machine":
        label = tag
        detail = f"Shipped {show_date(a['shipped_date'])}" + (f" to {a['customer']}" if a.get("customer") else "") \
            if a.get("shipped_date") else (a.get("status") or "Not shipped according to the records")
    elif t == "ht_batch":
        label = tag
        detail = " ".join(x for x in [f"furnace {a['furnace']}" if a.get("furnace") else "",
                                      show_date(a.get("date")), a.get("cycle", "")] if x)
    elif t == "heat":
        label = tag
        grade = a.get("grade", "")
        if not grade and view:
            grade = next((i.get("grade") for c in view.parents(n["id"], "certificate")
                          for i in view.nodes[c]["attrs"].get("items", [])
                          if node_id("heat", i["heat"]) == n["id"] and i.get("grade")), "")
        detail = grade
    else:
        label, detail = tag, a.get("description", "") or a.get("name", "")
    return label, detail


def compute_flags(view):
    for n in view.nodes.values():
        n["flags"] = []

    def flag(n, level, code, text, src):
        n["flags"].append({"level": level, "code": code, "text": text, "source": src})

    for n in view.nodes.values():
        a, t = n["attrs"], n["type"]
        if t == "heat" and a.get("blocked"):
            b = a["blocked"]
            flag(n, "hit", "HEAT_BLOCKED", f"Blocked by {b.get('by', 'the supplier')} on {show_date(b.get('date'))}"
                 + (f": {b['reason']}" if b.get("reason") else ""), n["attr_src"].get("blocked"))
        if t == "part" and a.get("field_failure"):
            f = a["field_failure"]
            flag(n, "hit", "FIELD_FAILURE", f"Field failure {show_date(f.get('date'))}: {f.get('description', '')}",
                 n["attr_src"].get("field_failure"))
        if t == "ncr" and str(a.get("status", "")).lower().startswith("open"):
            flag(n, "warn", "NCR_OPEN", "NCR open", n["attr_src"].get("status"))
        if t == "instrument":
            st = calibration_state(n)
            if st:
                lp = st["last_pass"]
                flag(n, "hit", "CAL_FAILED", f"Failed calibration on {show_date(st['fail']['date'])}"
                     + (f", last passed calibration {show_date(lp['date'])}" if lp else ", no earlier passed "
                        "calibration in the register"), st["fail"]["source"])
                for rep in view.children(n["id"], "dim_report"):
                    r = view.nodes[rep]
                    rd = parse_iso(r["attrs"].get("date"))
                    lpd = parse_iso(lp["date"]) if lp else None
                    if rd is None:
                        flag(r, "warn", "CAL_SUSPECT", f"Measured with {n['tag']}, which failed calibration; report "
                             "date not recorded", first_source(r))
                    elif lpd is None or rd > lpd:
                        flag(r, "warn", "CAL_SUSPECT", f"Measured with {n['tag']} on {show_date(rd)}, after its last "
                             f"passed calibration ({show_date(lpd) if lpd else 'none'}); {n['tag']} failed calibration "
                             f"on {show_date(st['fail']['date'])}", first_source(r))
                    elif rd == lpd:
                        flag(r, "warn", "CAL_SAME_DAY", f"Measured with {n['tag']} on the day of its last passed "
                             "calibration; order of the two not recorded", first_source(r))
        if t in ("welder", "ndt_inspector") and (a.get("valid_until") or a.get("valid_from")):
            child_type = "weld" if t == "welder" else "ndt_report"
            vu, vf = parse_iso(a.get("valid_until")), parse_iso(a.get("valid_from"))
            lapsed = []
            for c in view.children(n["id"], child_type):
                r = view.nodes[c]
                rd = parse_iso(r["attrs"].get("date"))
                what = "Welded" if t == "welder" else "Examined"
                if rd is None:
                    flag(r, "warn", "QUAL_NO_DATE", f"{what} by {n['tag']}; date not recorded, qualification "
                         "cannot be compared", first_source(r))
                elif (vu and rd > vu) or (vf and rd < vf):
                    flag(r, "hit", "QUAL_EXPIRED", f"{what} on {show_date(rd)} by {n['tag']}, qualification valid "
                         f"{'from ' + show_date(vf) + ' ' if vf else ''}until {show_date(vu)}",
                         n["attr_src"].get("valid_until"))
                    lapsed.append(r["tag"])
            if lapsed:
                flag(n, "hit", "QUAL_LAPSED", f"Qualification expired {show_date(vu)}; "
                     f"{len(lapsed)} {'weld(s)' if t == 'welder' else 'report(s)'} dated after it: {', '.join(lapsed)}",
                     n["attr_src"].get("valid_until"))
    for c in contradictions(view):
        for nid in c["nodes"]:
            flag(view.nodes[nid], "warn", c["code"], c["text"], c["source"])
    for row in mass_balance(view):
        if row["status"] == "over":
            h = view.nodes[row["heat"]]
            flag(h, "hit", "BALANCE_OVER", row["text"], row["cert_source"])


PIECE = re.compile(r"^(.*?)(\d+)$")
PIECE_ATTRS = ("piece_no", "forging_no", "casting_no")


def piece_numbers(text):
    tokens = re.findall(r"[A-Za-z0-9]+(?:[-/][A-Za-z0-9]+)*", str(text or ""))
    by = defaultdict(list)
    for t in tokens:
        m = PIECE.match(t.upper())
        if m and m.group(1) and any(ch.isdigit() for ch in m.group(1)):
            by[norm_text(m.group(1))].append(int(m.group(2)))
    ranged = bool(re.search(r"\bto\b|\bbis\b|\.\.|\u2013", str(text or "")))
    out = {}
    for prefix, nums in by.items():
        out[prefix] = set(range(min(nums), max(nums) + 1)) if ranged and len(nums) == 2 else set(nums)
    return out


def contradictions(view):
    out = []

    def add(code, nodes, text, src):
        out.append({"code": code, "nodes": nodes, "text": text, "source": src})

    for w in view.nodes.values():
        if w["type"] != "weld":
            continue
        wd = parse_iso(w["attrs"].get("date"))
        for r in view.children(w["id"], "ndt_report"):
            rn = view.nodes[r]
            rd = parse_iso(rn["attrs"].get("date"))
            if wd and rd and rd < wd:
                add("DATE_ORDER", [r, w["id"]], f"NDT report {rn['tag']} is dated {show_date(rd)}, before weld "
                    f"{w['tag']} it covers was welded ({show_date(wd)})", view.edge_source(w["id"], r))
    for m in view.nodes.values():
        sd = parse_iso(m["attrs"].get("shipped_date")) if m["type"] == "machine" else None
        if not sd:
            continue
        for a in view.ancestors(m["id"]):
            an = view.nodes[a]
            d = parse_iso(an["attrs"].get("date"))
            if an["type"] in ("weld", "ndt_report", "dim_report", "ht_batch") and d and d > sd:
                add("DATE_ORDER", [a], f"{TYPES[an['type']]['label']} {an['tag']} is dated {show_date(d)}, after "
                    f"machine {m['tag']} was shipped ({show_date(sd)})", first_source(an))
    for n in view.nodes.values():
        a = n["attrs"]
        if n["type"] == "ncr" and parse_iso(a.get("closed_date")) and parse_iso(a.get("date")) and \
                parse_iso(a["closed_date"]) < parse_iso(a["date"]):
            add("DATE_ORDER", [n["id"]], f"NCR {n['tag']} is closed ({show_date(a['closed_date'])}) before it was "
                f"raised ({show_date(a['date'])})", n["attr_src"].get("closed_date"))
    for c in view.nodes.values():
        if c["type"] != "certificate":
            continue
        for item in c["attrs"].get("items", []):
            rng = piece_numbers(item.get("piece_numbers") or item.get("identification"))
            if not rng:
                continue
            hid = node_id("heat", item["heat"])
            for p in view.children(hid, "part") if hid in view.nodes else []:
                pn = view.nodes[p]
                for k in PIECE_ATTRS:
                    if not pn["attrs"].get(k):
                        continue
                    for prefix, nums in piece_numbers(pn["attrs"][k]).items():
                        if prefix in rng and not nums & rng[prefix]:
                            add("PIECE_OUT_OF_RANGE", [p], f"Part {pn['tag']} carries {k.replace('_', ' ')}. "
                                f"{pn['attrs'][k]} ({source_text(pn['attr_src'].get(k))}); certificate {c['tag']} "
                                f"covers {item.get('piece_numbers') or item.get('identification')} for heat "
                                f"{item['heat']}", pn["attr_src"].get(k))
    return out


def cert_items_by_heat(view):
    out = defaultdict(list)
    for n in view.nodes.values():
        if n["type"] != "certificate":
            continue
        for item in n["attrs"].get("items", []):
            out[node_id("heat", item["heat"])].append((n, item))
    return out


def mass_balance(view, tolerance=1.0):
    rows = []
    items = cert_items_by_heat(view)
    for hid, h in sorted(view.nodes.items()):
        if h["type"] != "heat":
            continue
        parts = sorted(view.children(hid, "part"))
        certs = items.get(hid, [])
        base = {"heat": hid, "parts": parts, "certificates": [c["id"] for c, _ in certs],
                "cert_source": certs[0][1]["source"] if certs else first_source(h)}
        if not certs:
            rows.append({**base, "status": "no_certificate",
                         "text": f"No certificate in the records; {len(parts)} part(s) claim the heat"})
            continue
        pieces = [i.get("pieces") for _, i in certs]
        weights = [to_kg(i.get("weight"), i.get("weight_unit")) for _, i in certs]
        forms = {str(i.get("product_form", "")).lower() for _, i in certs}
        stock = bool(forms & STOCK_FORMS)
        notes, status = [], "ok"
        d_pcs = sum(p for p in pieces if isinstance(p, (int, float))) if all(
            isinstance(p, (int, float)) for p in pieces) else None
        c_pcs = sum(float(view.nodes[p]["attrs"].get("raw_pieces", 1)) for p in parts)
        d_kg = sum(weights) if all(w is not None for w in weights) else None
        part_kg = [to_kg(view.nodes[p]["attrs"].get("raw_weight"), view.nodes[p]["attrs"].get("raw_weight_unit"))
                   for p in parts]
        c_kg = sum(w for w in part_kg if w is not None)
        compared = False
        if d_pcs is not None and not stock:
            compared = True
            if c_pcs > d_pcs:
                status = "over"
                notes.append(f"certificate delivered {d_pcs:g} pcs, {len(parts)} parts claim the heat")
        elif stock and d_pcs is not None:
            notes.append(f"pieces not compared ({', '.join(sorted(forms))} is stock material, cut into parts)")
        if d_kg is not None:
            if any(w is None for w in part_kg):
                missing = [view.nodes[p]["tag"] for p, w in zip(parts, part_kg) if w is None]
                notes.append(f"no raw weight for {', '.join(missing)}")
                if status == "ok":
                    status = "unclear"
            if part_kg and any(w is not None for w in part_kg):
                compared = True
                if c_kg > d_kg * (1 + tolerance / 100):
                    status = "over"
                    notes.append(f"certificate delivered {d_kg:g} kg, parts claim {c_kg:g} kg")
        if not compared and status == "ok":
            status = "not_compared"
            notes.append("no delivered quantity on the certificate" if d_pcs is None and d_kg is None
                         else "no part claims this heat" if not parts else "quantities not comparable")
        if not parts and status in ("ok", "not_compared"):
            status = "unused"
        text = "; ".join(notes) if notes else (
            f"delivered {d_pcs:g} pcs" if d_pcs is not None else "delivered") + (
            f", {d_kg:g} kg" if d_kg is not None else "") + f"; claimed by {len(parts)} part(s)" + (
            f", {c_kg:g} kg" if parts and d_kg is not None else "")
        rows.append({**base, "status": status, "delivered_pcs": d_pcs, "delivered_kg": d_kg,
                     "claimed_pcs": c_pcs, "claimed_kg": c_kg if parts else None, "stock": stock, "text": text})
    return rows


def near(a, b):
    if a == b or abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        diff = [i for i in range(len(a)) if a[i] != b[i]]
        if len(diff) == 1:
            return True
        return len(diff) == 2 and diff[1] == diff[0] + 1 and a[diff[0]] == b[diff[1]] and a[diff[1]] == b[diff[0]]
    s, t = (a, b) if len(a) < len(b) else (b, a)
    return any(t[:i] + t[i + 1:] == s for i in range(len(t)))


def loose_ends(view):
    out = []

    def add(kind, n, text, src=None):
        out.append({"kind": kind, "node": n["id"] if n else None, "text": text,
                    "source": src or (first_source(n) if n else None)})

    defined = defaultdict(list)
    for n in view.nodes.values():
        if n["defined"]:
            defined[n["type"]].append(n)
    for n in sorted(view.nodes.values(), key=lambda x: (x["type"], x["id"])):
        t, a = n["type"], n["attrs"]
        names = sources_short(n["sources"])
        if not n["defined"] and t not in NO_RECORD_NEEDED:
            key = n["id"].split(":", 1)[1]
            close = [m["tag"] for m in defined[t] if near(key, m["id"].split(":", 1)[1])]
            hint = f" Close to {', '.join(close)}: a person must confirm which is right; not linked." if close else ""
            what = {"heat": "no certificate in the records covers this heat",
                    "part": "the part is not in the as-built list",
                    "welder": "the welder is not in the qualification list",
                    "ndt_inspector": "the inspector is not in the qualification list",
                    "instrument": "the instrument is not in the calibration register",
                    "certificate": "the certificate is not in the records"}.get(t, "no record of it in the package")
            add("named_not_recorded", n, f"{TYPES[t]['label']} {n['tag']}: named in {names}, but {what}.{hint}")
        if t == "heat" and n["defined"] and not view.children(n["id"], "part"):
            certs = ", ".join(view.nodes[c]["tag"] for c in view.parents(n["id"], "certificate"))
            add("certificate_without_part", n, f"Heat {n['tag']} (certificate {certs or 'none'}): no part claims it.")
        if t == "part":
            heats = view.parents(n["id"], "heat")
            if not heats and n["defined"]:
                add("part_without_heat", n, f"Part {n['tag']} ({a.get('description', '')}): no heat recorded.")
            cited = a.get("certificate_cited")
            if cited:
                cid = node_id("certificate", cited)
                covering = {c for h in heats for c in view.parents(h, "certificate")}
                if cid not in view.nodes:
                    add("cited_certificate_missing", n, f"Part {n['tag']} cites certificate {cited}, which is not in "
                        "the records.", n["attr_src"].get("certificate_cited"))
                elif heats and cid not in covering:
                    add("cited_certificate_other_heat", n, f"Part {n['tag']} cites certificate {cited}, which does "
                        f"not cover its heat {', '.join(view.nodes[h]['tag'] for h in heats)}.",
                        n["attr_src"].get("certificate_cited"))
        if t == "dim_report" and not view.parents(n["id"], "instrument"):
            add("report_without_instrument", n, f"Dimensional report {n['tag']}: no instrument number recorded.")
        if t == "dim_report" and not view.children(n["id"], "part"):
            add("report_without_part", n, f"Dimensional report {n['tag']}: names no part serial.")
        if t == "ndt_report" and not view.parents(n["id"], "ndt_inspector"):
            add("report_without_inspector", n, f"NDT report {n['tag']}: no inspector recorded.")
        if t == "ndt_report" and not view.children(n["id"], "part") and not view.parents(n["id"], "weld"):
            add("report_without_object", n, f"NDT report {n['tag']}: names no weld and no part.")
        if t == "weld":
            if not view.parents(n["id"], "welder"):
                add("weld_without_welder", n, f"Weld {n['tag']}: no welder recorded.")
            done = {m for r in view.children(n["id"], "ndt_report")
                    for m in ([view.nodes[r]["attrs"].get("method")] if isinstance(view.nodes[r]["attrs"].get("method"), str)
                              else view.nodes[r]["attrs"].get("method") or [])}
            for m in a.get("ndt_required", []) or []:
                if m not in done:
                    add("weld_without_ndt", n, f"Weld {n['tag']}: {m} required by the weld map, no {m} report names it.")
        if t == "ncr" and not view.children(n["id"]):
            add("ncr_without_part", n, f"NCR {n['tag']}: names no part.")
        if n["defined"] and t == "welder" and not a.get("valid_until") and view.children(n["id"], "weld"):
            add("no_qualification", n, f"Welder {n['tag']}: no qualification validity recorded.")
        if n["defined"] and t == "instrument" and not a.get("calibrations"):
            add("no_calibration", n, f"Instrument {n['tag']}: no calibration record.")
    return out


def export(g):
    nodes = []
    for n in g.nodes.values():
        aliases = [{"value": k, "sources": v} for k, v in n["aliases"].items()]
        nodes.append({"id": n["id"], "type": n["type"], "tag": n["tag"], "scope": n["scope"], "attrs": n["attrs"],
                      "attr_src": n["attr_src"], "sources": n["sources"], "aliases": aliases,
                      "defined": n["defined"], "defined_by": n.get("defined_by", []), "unclear": n["unclear"], "memory": n["memory"],
                      "orders": sorted(n["orders"]), "flags": []})
    nodes.sort(key=lambda x: (TYPES[x["type"]]["rank"], x["id"]))
    edges = sorted(g.edges.values(), key=lambda e: (e["from"], e["to"]))
    return {"nodes": nodes, "edges": edges}


def finish(data):
    view = View(data)
    compute_flags(view)
    for n in view.nodes.values():
        n["label"], n["detail"] = describe(n, view)
    data["loose_ends"] = loose_ends(view)
    data["contradictions"] = contradictions(view)
    return view


def load_graph(path):
    p = Path(path)
    if p.is_dir():
        p = p / "output" / "graph.json"
    if not p.exists():
        raise RecordError(f"{p} not found. Run build_graph.py first.")
    return json.loads(p.read_text()), p

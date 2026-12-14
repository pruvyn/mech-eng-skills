"""Answer traceability questions on the quality graph with deterministic subcommands. Every result row carries
its source (file, page or sheet and row).

    python graph_query.py <workdir> trace <node> [--upstream] [--since DATE | --after DATE]
    python graph_query.py <workdir> evidence <part>
    python graph_query.py <workdir> common <part>
    python graph_query.py <workdir> balance heat [--tolerance 1]
    python graph_query.py <workdir> pattern ncr --by supplier|cause|part-type [--min 2]
    python graph_query.py <workdir> show <node>
    python graph_query.py <workdir> find <text>
    python graph_query.py <workdir> flags
    python graph_query.py <workdir> loose
    python graph_query.py <workdir> answer <name> "<plain-language answer>"

<node> is type:tag (heat:H-4711, instrument:MS-0815, welder:W-12, part:IMP-24-0102) or a tag alone if it is
unique. Printed variants are accepted (Heat 4711). Add --save <name> --question "<the user's question>" to keep a
result as <workdir>/output/queries/<name>.json and .md; render_viewer.py turns every saved result into a tab.
--json prints JSON instead of markdown. Without --since/--after, trace takes the date window from the graph:
for an instrument the time after its last passed calibration before the failed one, for a welder or NDT
inspector the time after the qualification expired. flags lists every subject a question can start from
(blocked heat, failed calibration, expired qualification, field failure, open NCR, over-claimed heat,
contradiction) with the command to follow it up; loose lists what could not be linked.
"""
import argparse
import json
import shlex
import sys
from collections import Counter, defaultdict, deque
from pathlib import Path

import qg_lib as q

PILL = {"hit": "AFFECTED", "warn": "CHECK", "ok": "NOT AFFECTED", "info": "RECORD", "root": "ASKED"}
DATED = {"weld", "ndt_report", "dim_report", "ncr", "ht_batch"}


class Stop(Exception):
    pass


def resolve(view, spec):
    kind, _, tag = spec.partition(":") if ":" in spec and spec.split(":")[0] in q.TYPES else ("", "", spec)
    kinds = [kind] if kind else list(q.TYPES)
    found = []
    for k in kinds:
        key = q.norm_key(k, tag)
        for n in view.nodes.values():
            if n["type"] != k:
                continue
            nk = n["id"].split(":", 1)[1]
            if nk == key or nk.endswith("/" + key):
                found.append(n)
    if not found:
        close = [n["id"] for n in view.nodes.values() if q.norm_text(tag) in n["id"].upper()][:8]
        raise Stop(f"No node for '{spec}'." + (f" Similar: {', '.join(close)}" if close else ""))
    if len(found) > 1:
        raise Stop(f"'{spec}' is ambiguous: {', '.join(n['id'] for n in found)}. Give type:tag.")
    return found[0]


def src(n):
    return q.source_text(q.first_source(n))


def where(view, nid):
    ms = view.machines_of(nid)
    if not ms:
        return "no machine recorded"
    out = []
    for m in ms:
        a = view.nodes[m]["attrs"]
        out.append(f"{view.nodes[m]['tag']}, shipped {q.show_date(a['shipped_date'])}"
                   + (f" to {a['customer']}" if a.get("customer") else "") if a.get("shipped_date")
                   else f"{view.nodes[m]['tag']}, not shipped according to the records")
    return "; ".join(out)


def product_status(view, nid):
    return "hit" if view.shipped(nid) else "warn"


def row(status, item, detail, source, node=None, pill=None):
    return {"status": status, "pill": pill or PILL[status], "item": item, "detail": detail, "source": source,
            "node": node}


def record_rows(view, n, status, item=None, pill=None):
    out = [row(status, item or f"{q.TYPES[n['type']]['label']} {n['label']}", n["detail"] or "", src(n), n["id"],
               pill)]
    for f in n["flags"]:
        out.append(row("hit" if f["level"] == "hit" else "warn", item or f"{q.TYPES[n['type']]['label']} {n['label']}",
                       f["text"], q.source_text(f.get("source")), n["id"], "WARNING"))
    return out


def window_for(view, root, since, after):
    if since:
        return {"date": since, "inclusive": True, "why": f"from {q.show_date(since)} (given)"}
    if after:
        return {"date": after, "inclusive": False, "why": f"after {q.show_date(after)} (given)"}
    a = root["attrs"]
    if root["type"] == "instrument":
        st = q.calibration_state(root)
        if st:
            lp = st["last_pass"]
            return {"date": lp["date"] if lp else "0001-01-01", "inclusive": False, "same_day_unclear": True,
                    "why": f"after the last passed calibration ({q.show_date(lp['date'])})" if lp else
                    "no passed calibration before the failure", "end": st["fail"]["date"]}
    if root["type"] in ("welder", "ndt_inspector") and a.get("valid_until"):
        return {"date": a["valid_until"], "inclusive": False,
                "why": f"after the qualification expired ({q.show_date(a['valid_until'])})"}
    return None


def in_window(d, w):
    if d is None:
        return None
    b = q.parse_iso(w["date"])
    if d > b or (w["inclusive"] and d == b):
        return "in"
    if d == b and w.get("same_day_unclear"):
        return "same"
    return "out"


def trace(view, root, upstream, since, after):
    step = view.up if upstream else view.down
    w = window_for(view, root, since, after) if not upstream else None
    statuses, rows, first = {root["id"]: "root"}, [], []
    queue, seen = deque([root["id"]]), {root["id"]}
    reached = []
    while queue:
        cur = queue.popleft()
        for nxt in step.get(cur, []):
            if nxt in seen:
                continue
            if not upstream and view.nodes[cur]["type"] == "machine" and view.nodes[nxt]["type"] == "hold_point":
                continue
            seen.add(nxt)
            n = view.nodes[nxt]
            expand, status = True, None
            if cur == root["id"] and w and n["type"] in DATED:
                d = q.parse_iso(n["attrs"].get("date"))
                res = in_window(d, w)
                if res == "in":
                    status = "hit"
                elif res == "same":
                    status = "warn"
                elif res is None:
                    status = "warn"
                else:
                    status, expand = "ok", False
                first.append((n, status, d))
            elif upstream:
                status = "warn" if n["flags"] else "info"
            elif n["type"] in q.PRODUCT_TYPES:
                status = product_status(view, nxt)
            else:
                status = "hit"
            if not upstream and view.nodes[cur]["type"] == "weld" and n["type"] in ("ndt_report", "ncr"):
                expand = False
            statuses[nxt] = status
            reached.append(nxt)
            if expand:
                queue.append(nxt)
    if not upstream:
        for anc, dist in view.ancestors(root["id"]).items():
            if dist <= 2 and anc not in statuses:
                statuses[anc] = "info"
    label = f"{q.TYPES[root['type']]['label']} {root['tag']}"
    for n, status, d in sorted(first, key=lambda x: (x[2] is None, x[2] or q.parse_iso("0001-01-01"))):
        when = q.show_date(d) if d else "date not recorded"
        why = {"hit": w["why"] if w else "", "ok": "before the window", "warn": "same day as the window start, order "
               "not recorded" if d else "no date, cannot be placed"}[status]
        objs = ", ".join(view.nodes[c]["label"] for c in view.children(n["id"], "part")) or n["detail"]
        rows.append(row(status, f"{n['label']}", f"{when}, {why}. {objs}".strip(), src(n), n["id"]))
    for nid in reached:
        n = view.nodes[nid]
        if n["type"] == "part" or n["type"] == "machine" or (n["type"] == "hold_point" and not upstream):
            if n["type"] == "part":
                detail = f"Serial {n['tag']}. In {where(view, nid)}"
            elif n["type"] == "machine":
                detail = n["detail"]
            else:
                detail = n["detail"] or "status not recorded"
            st = statuses[nid]
            pill = ("SHIPPED" if st == "hit" else "IN SHOP") if not upstream and n["type"] in ("part", "machine") \
                else None
            rows.append(row(st, n["label"], detail, src(n), nid, pill))
        elif upstream and n["type"] not in ("part",):
            rows += record_rows(view, n, statuses[nid], n["label"])
    parts = [x for x in reached if view.nodes[x]["type"] == "part"]
    shipped = [p for p in parts if view.shipped(p)]
    if upstream:
        summary = f"{len(reached)} upstream nodes of {label}, {sum(1 for x in reached if statuses[x] == 'warn')} " \
                  "with a warning."
    elif w:
        hits = [n for n, s, _ in first if s == "hit"]
        outs = [n for n, s, _ in first if s == "ok"]
        summary = f"{len(first)} records of {label}; {len(hits)} {w['why']}" + \
                  (f" ({', '.join(n['tag'] for n in hits)})" if hits else "") + \
                  (f", {len(outs)} before ({', '.join(n['tag'] for n in outs)})" if outs else "") + \
                  f". They reach {len(parts)} part(s), {len(shipped)} of them in shipped machines."
    else:
        mach = Counter(view.nodes[m]["tag"] for p in parts for m in view.machines_of(p))
        summary = f"{len(parts)} part(s) reached from {label}: " + ", ".join(
            f"{c} in {m}{' (shipped)' if view.shipped(q.node_id('machine', m)) else ''}" for m, c in mach.items()) + "."
    view_kind = "timeline" if w else "flow"
    data = {"direction": "upstream" if upstream else "downstream"}
    if w:
        markers = []
        a = root["attrs"]
        if root["type"] == "instrument":
            for c in sorted(a.get("calibrations", []), key=lambda c: c["date"]):
                markers.append({"date": c["date"], "kind": c["result_class"],
                                "label": f"{'passed' if c['result_class'] == 'pass' else 'failed' if c['result_class'] == 'fail' else c.get('result')} {q.show_date(c['date'])}",
                                "source": q.source_text(c.get("source"))})
        else:
            if a.get("valid_from"):
                markers.append({"date": a["valid_from"], "kind": "pass", "label": f"qualified {q.show_date(a['valid_from'])}",
                                "source": q.source_text(root["attr_src"].get("valid_from"))})
            if a.get("valid_until"):
                markers.append({"date": a["valid_until"], "kind": "fail",
                                "label": f"expired {q.show_date(a['valid_until'])}",
                                "source": q.source_text(root["attr_src"].get("valid_until"))})
        if since or after:
            markers.append({"date": w["date"], "kind": "given", "label": w["why"], "source": ""})
        data.update({"markers": markers, "window": {"from": w["date"], "to": w.get("end"), "why": w["why"]},
                     "items": [{"node": n["id"], "date": d.isoformat() if d else None, "status": s}
                               for n, s, d in first]})
    return {"kind": "trace", "view": view_kind, "title": f"Trace {label}", "summary": summary,
            "roots": [root["id"]], "statuses": statuses, "rows": rows, "data": data}


def evidence(view, root):
    if root["type"] != "part":
        raise Stop(f"evidence needs a part, {root['id']} is a {root['type']}.")
    anc = view.ancestors(root["id"])
    statuses = {root["id"]: "root"}
    rows = [row("hit" if f["level"] == "hit" else "warn", root["label"], f["text"], q.source_text(f.get("source")),
                root["id"], "ON PART") for f in root["flags"]]
    order = {t: i for i, t in enumerate(["certificate", "heat", "supplier", "lot", "ht_batch", "ndt_report",
                                         "ndt_inspector", "weld", "welder", "wps", "dim_report", "instrument", "ncr"])}
    for w in [a for a in anc if view.nodes[a]["type"] == "weld"]:
        for r in view.children(w, "ndt_report"):
            anc.setdefault(r, anc[w] + 1)
    for nid in sorted(anc, key=lambda x: (order.get(view.nodes[x]["type"], 99), anc[x], x)):
        n = view.nodes[nid]
        if n["type"] == "part":
            continue
        st = ("hit" if any(f["level"] == "hit" for f in n["flags"]) else "warn") if n["flags"] else "info"
        statuses[nid] = st
        rows += record_rows(view, n, st, pill="RECORD")
    for nid in view.descendants(root["id"]):
        n = view.nodes[nid]
        statuses[nid] = "info"
        rows.append(row("info", f"{q.TYPES[n['type']]['label']} {n['label']}", n["detail"], src(n), nid, "CONTEXT"))
    heats = view.parents(root["id"], "heat")
    if not heats:
        rows.append(row("warn", "Heat", "No heat recorded for this part", src(root), None, "MISSING"))
    for h in heats:
        if not view.parents(h, "certificate"):
            rows.append(row("warn", f"Certificate for heat {view.nodes[h]['tag']}", "No certificate in the records",
                            src(view.nodes[h]), h, "MISSING"))
    if not any(view.nodes[a]["type"] == "dim_report" for a in anc):
        rows.append(row("info", "Dimensional report", "None in the records for this part", "", None, "NONE"))
    warn = [r for r in rows if r["pill"] in ("WARNING", "ON PART", "MISSING")]
    summary = f"{sum(1 for r in rows if r['pill'] == 'RECORD')} records upstream of {root['label']} " \
              f"(serial {root['tag']}), {len(warn)} with a warning carried along."
    tree = build_tree(view, root["id"])
    return {"kind": "evidence", "view": "tree", "title": f"Evidence for {root['tag']}", "summary": summary,
            "roots": [root["id"]], "statuses": statuses, "rows": rows, "data": {"tree": tree}}


def build_tree(view, rid):
    seen = {rid}

    def kids(nid, depth):
        out = []
        cand = view.parents(nid) + (view.children(nid, "ndt_report") if view.nodes[nid]["type"] == "weld" else [])
        for p in sorted(cand, key=lambda x: (q.TYPES[view.nodes[x]["type"]]["rank"], x)):
            if p in seen or view.nodes[p]["type"] == "part":
                continue
            seen.add(p)
            n = view.nodes[p]
            out.append({"node": p, "badges": [f["text"] for f in n["flags"]],
                        "children": kids(p, depth + 1) if depth < 4 else []})
        return out

    return {"node": rid, "badges": [f["text"] for f in view.nodes[rid]["flags"]], "children": kids(rid, 0)}


COMMON_TYPES = ["ht_batch", "ndt_report", "dim_report", "heat", "lot", "ndt_inspector", "welder", "instrument",
                "supplier", "assembly", "machine"]
CONTEXT_TYPES = {"supplier", "assembly", "machine"}


def common(view, root):
    if root["type"] != "part":
        raise Stop(f"common needs a part, {root['id']} is a {root['type']}.")
    anc = view.ancestors(root["id"])
    shared = []
    for nid in anc:
        n = view.nodes[nid]
        if n["type"] not in COMMON_TYPES:
            continue
        others = sorted(p for p in view.descendants(nid) if view.nodes[p]["type"] == "part" and p != root["id"])
        shared.append((n, others))
    for nid in view.descendants(root["id"]):
        n = view.nodes[nid]
        if n["type"] in ("assembly", "machine"):
            others = sorted(p for p in view.ancestors(nid) if view.nodes[p]["type"] == "part" and p != root["id"])
            shared.append((n, others))
    shared.sort(key=lambda x: (-len(x[1]), COMMON_TYPES.index(x[0]["type"]), x[0]["id"]))
    statuses = {root["id"]: "root"}
    rows = [row("hit", root["label"], f["text"], q.source_text(f.get("source")), root["id"], "FAILED")
            for f in root["flags"]]
    own_heats = {h for h in view.parents(root["id"], "heat")}
    out_shared = []
    for n, others in shared:
        statuses[n["id"]] = "warn" if others else "ok"
        other_machines = sorted({view.nodes[m]["tag"] for p in others for m in view.machines_of(p)})
        heats = sorted({view.nodes[h]["tag"] for p in others for h in view.parents(p, "heat")})
        detail = (f"Shared with {len(others)} other part(s): " + ", ".join(
            f"{view.nodes[p]['label']} ({view.nodes[p]['tag']}{', shipped' if view.shipped(p) else ''})"
            for p in others) + (f". Machines: {', '.join(other_machines)}" if other_machines else "")) if others \
            else "Not shared with any other part"
        if others and n["type"] not in ("heat", "supplier"):
            detail += f". Heats of the other parts: {', '.join(heats) or 'none recorded'}"
        rows.append(row("warn" if others else "ok", f"{q.TYPES[n['type']]['label']} {n['label']}", detail, src(n),
                        n["id"], f"{len(others)} OTHER" if others else "NOT SHARED"))
        out_shared.append({"node": n["id"], "count": len(others), "others": others,
                           "different_heats": bool({h for p in others for h in view.parents(p, "heat")} - own_heats)})
    other_parts = sorted({p for _, o in shared for p in o})
    for p in other_parts:
        statuses[p] = product_status(view, p)
        for m in view.machines_of(p):
            statuses.setdefault(m, product_status(view, m))
    for m in view.machines_of(root["id"]):
        statuses.setdefault(m, "info")
    specific = [s for s in out_shared if s["count"] and view.nodes[s["node"]]["type"] not in CONTEXT_TYPES]
    specific.sort(key=lambda s: (s["count"], COMMON_TYPES.index(view.nodes[s["node"]]["type"])))
    strongest = specific[0] if specific else None
    top = [s for s in out_shared if s["count"]][:3]
    summary = f"{root['label']} (serial {root['tag']}) shares {sum(1 for s in out_shared if s['count'])} " \
              f"node(s) with other parts. Most shared: " + "; ".join(
        f"{view.nodes[s['node']]['label']} with {s['count']}" for s in top) + "." if top else \
        f"{root['label']} shares no upstream node with other parts."
    if strongest:
        sn = view.nodes[strongest["node"]]
        summary += f" Narrowest shared link: {q.TYPES[sn['type']]['label']} {sn['label']}, shared with " \
                   f"{strongest['count']} other part(s)" + (" of other heats" if strongest["different_heats"] else "") + "."
    others_info = [{"node": p, "machine": ", ".join(view.nodes[m]["tag"] for m in view.machines_of(p)),
                    "shipped": view.shipped(p)} for p in other_parts]
    return {"kind": "common", "view": "radial", "title": f"Common cause for {root['tag']}", "summary": summary,
            "roots": [root["id"]], "statuses": statuses, "rows": rows,
            "data": {"center": root["id"], "shared": out_shared, "others": others_info,
                     "strongest": strongest["node"] if strongest else None}}


def balance(view, tolerance):
    rows, statuses, heats = [], {}, []
    order = {"over": 0, "unclear": 1, "no_certificate": 2, "ok": 3, "unused": 4, "not_compared": 5}
    for r in sorted(q.mass_balance(view, tolerance), key=lambda r: (order[r["status"]], r["heat"])):
        h = view.nodes[r["heat"]]
        certs = ", ".join(view.nodes[c]["tag"] for c in r["certificates"]) or "none"
        st, pill = {"over": ("hit", "OVER"), "unclear": ("warn", "UNCLEAR"), "no_certificate": ("warn", "NO CERT"),
                    "ok": ("ok", "BALANCED"), "unused": ("info", "UNUSED"),
                    "not_compared": ("info", "NOT COMPARED")}[r["status"]]
        parts = ", ".join(view.nodes[p]["tag"] for p in r["parts"])
        rows.append(row(st, f"Heat {h['tag']} ({certs})", f"{r['text']}" + (f". Parts: {parts}" if parts else ""),
                        q.source_text(r["cert_source"]), r["heat"], pill))
        if st in ("hit", "warn"):
            statuses[r["heat"]] = st
            for c in r["certificates"]:
                statuses[c] = "info"
            for p in r["parts"]:
                statuses[p] = "warn" if st == "hit" else "info"
        pieces = [c for c in view.data.get("contradictions", []) if c["code"] == "PIECE_OUT_OF_RANGE"
                  and set(c["nodes"]) & set(r["parts"])]
        if pieces:
            rows.append(row(st, f"Heat {h['tag']}: piece number", "; ".join(c["text"] for c in pieces),
                            q.source_text(pieces[0]["source"]), r["heat"], "PIECE NO."))
        outside = {n for c in pieces for n in c["nodes"]}
        heats.append({"heat": r["heat"], "certificates": r["certificates"], "status": r["status"],
                      "delivered_pcs": r.get("delivered_pcs"), "delivered_kg": r.get("delivered_kg"),
                      "stock": r.get("stock", False),
                      "claimed": [{"node": p, "kg": q.to_kg(view.nodes[p]["attrs"].get("raw_weight"),
                                                            view.nodes[p]["attrs"].get("raw_weight_unit")),
                                   "machine": ", ".join(view.nodes[m]["tag"] for m in view.machines_of(p)),
                                   "piece_no": next((view.nodes[p]["attrs"][k] for k in q.PIECE_ATTRS
                                                     if view.nodes[p]["attrs"].get(k)), None),
                                   "outside": p in outside,
                                   "source": src(view.nodes[p])} for p in r["parts"]],
                      "source": q.source_text(r["cert_source"])})
    over = [h for h in heats if h["status"] == "over"]
    summary = f"{len(heats)} heats compared. " + (
        "; ".join(f"Heat {view.nodes[h['heat']]['tag']}: certificate delivered "
                  f"{h['delivered_pcs']:g} pcs, {len(h['claimed'])} parts claim it" for h in over)
        + "." if over else "No heat is claimed by more parts or more weight than delivered.")
    return {"kind": "balance", "view": "balance", "title": "Mass and piece balance per heat", "summary": summary,
            "roots": [h["heat"] for h in over], "statuses": statuses, "rows": rows, "data": {"heats": heats}}


def pattern(view, by, minimum):
    ncrs = [n for n in view.nodes.values() if n["type"] == "ncr"]

    def suppliers_of(n):
        s = view.parents(n["id"], "supplier")
        if not s:
            s = sorted({a for p in view.children(n["id"], "part") for a in view.ancestors(p)
                        if view.nodes[a]["type"] == "supplier"})
        return s or [None]

    def cause_of(n):
        return str(n["attrs"].get("cause") or "cause not recorded").strip().lower()

    def types_of(n):
        return sorted({view.nodes[p]["attrs"].get("part_type") or "part type not recorded"
                       for p in view.children(n["id"], "part")}) or ["no part"]

    groups = defaultdict(list)
    for n in ncrs:
        keys = suppliers_of(n) if by == "supplier" else [cause_of(n)] if by == "cause" else types_of(n)
        for k in keys:
            groups[k].append(n)
    if by == "supplier":
        for s in view.nodes.values():
            if s["type"] == "supplier":
                groups.setdefault(s["id"], [])
    rows, statuses = [], {}
    recurring = []
    for k, items in sorted(groups.items(), key=lambda kv: (-len(kv[1]), str(kv[0]))):
        name = view.nodes[k]["label"] if by == "supplier" and k else (k or "supplier not recorded")
        causes = Counter(cause_of(n) for n in items)
        rec = [c for c, cnt in causes.items() if cnt >= minimum] if by != "cause" else (
            [k] if len(items) >= minimum else [])
        machines = sorted({view.nodes[m]["tag"] for n in items for p in view.children(n["id"], "part")
                           for m in view.machines_of(p)})
        heats = sorted({view.nodes[h]["tag"] for n in items for p in view.children(n["id"], "part")
                        for h in view.parents(p, "heat")})
        if not items:
            rows.append(row("ok", name, "No NCR in the records", "", k, "NO NCR"))
            continue
        lst = ", ".join(f"{n['tag']} ({cause_of(n)})" for n in items)
        detail = f"{len(items)} of {len(ncrs)} NCRs: {lst}. Machines: {', '.join(machines) or 'none'}; heats: " \
                 f"{', '.join(heats) or 'none'}"
        st = "hit" if rec else "ok"
        rows.append(row(st, name, detail, q.sources_short([q.first_source(n) for n in items]),
                        k if by == "supplier" else None,
                        "RECURRING" if rec else "SINGLE"))
        for n in items:
            if rec and (by == "cause" or cause_of(n) in rec):
                statuses[n["id"]] = "hit"
                recurring.append(n["id"])
                for p in view.children(n["id"], "part"):
                    statuses[p] = "warn"
                    for m in view.machines_of(p):
                        statuses.setdefault(m, "info")
            else:
                statuses.setdefault(n["id"], "ok")
        if by == "supplier" and k:
            statuses[k] = "warn" if rec else "info"
    sups = sorted({s for n in ncrs for s in suppliers_of(n)}, key=str)
    causes_all = sorted({cause_of(n) for n in ncrs})
    cells = []
    for s in sups:
        for c in causes_all:
            items = [n["id"] for n in ncrs if s in suppliers_of(n) and cause_of(n) == c]
            if items:
                cells.append({"row": s, "col": c, "count": len(items), "ncrs": items})
    top = max(cells, key=lambda c: c["count"]) if cells else None
    summary = (f"{len(ncrs)} NCRs. " + ("Recurring: " + "; ".join(
        f"{r['item']}: {r['detail'].split(':')[0]}" for r in rows if r["pill"] == "RECURRING") + "." if any(
        r["pill"] == "RECURRING" for r in rows) else f"No cause occurs {minimum} times or more in one group."))
    roots = [top["row"]] if top and top["row"] and by == "supplier" else []
    for r in roots:
        statuses[r] = "root"
    return {"kind": "pattern", "view": "matrix", "title": f"NCR pattern by {by}", "summary": summary,
            "roots": roots, "statuses": statuses, "rows": rows,
            "data": {"by": by, "rows": [{"key": s, "label": view.nodes[s]["label"] if s else "not recorded"}
                                        for s in sups], "cols": causes_all, "cells": cells,
                     "highlight": {"row": top["row"], "col": top["col"]} if top and top["count"] >= minimum else None}}


def show(view, n):
    rows = [row("info", "Type", q.TYPES[n["type"]]["label"], "", n["id"]),
            row("info", "Detail", n["detail"], src(n), n["id"])]
    for k, v in n["attrs"].items():
        rows.append(row("info", k, json.dumps(v, default=str) if isinstance(v, (dict, list)) else str(v),
                        q.source_text(n["attr_src"].get(k)), n["id"]))
    for f in n["flags"]:
        rows.append(row("hit" if f["level"] == "hit" else "warn", "Warning", f["text"], q.source_text(f["source"]),
                        n["id"]))
    for direction, others in (("upstream", view.parents(n["id"])), ("downstream", view.children(n["id"]))):
        for o in others:
            e = view.edge(n["id"], o)
            how = " (named in NCR text)" if e and e.get("rel") == "named in NCR text" else ""
            rows.append(row("info", f"{direction} {q.TYPES[view.nodes[o]['type']]['label']}",
                            view.nodes[o]["label"] + how, q.source_text(e["sources"][0] if e and e["sources"] else None),
                            o, "LINK"))
    statuses = {n["id"]: "root", **{x: "info" for x in view.parents(n["id"]) + view.children(n["id"])}}
    return {"kind": "show", "view": "flow", "title": f"{q.TYPES[n['type']]['label']} {n['tag']}",
            "summary": f"{n['label']}: {n['detail']}", "roots": [n["id"]], "statuses": statuses, "rows": rows,
            "data": {}}


def find(view, text):
    t = q.norm_text(text)
    hits = [n for n in view.nodes.values() if t in n["id"].upper() or t in q.norm_text(n["label"])
            or any(t in q.norm_text(a["value"]) for a in n["aliases"])]
    rows = [row("info", f"{q.TYPES[n['type']]['label']} {n['tag']}", f"{n['label']}" + (f": {n['detail']}" if n["detail"]
            else ""), src(n), n["id"], f"{n['type']}:{n['tag']}") for n in hits]
    return {"kind": "find", "view": "flow", "title": f"Find '{text}'", "summary": f"{len(hits)} nodes match.",
            "roots": [], "statuses": {n["id"]: "info" for n in hits}, "rows": rows, "data": {}}


FOLLOW = {"HEAT_BLOCKED": "trace heat:{tag} --downstream", "CAL_FAILED": "trace instrument:{tag} --downstream",
          "QUAL_LAPSED": "trace {type}:{tag} --downstream", "FIELD_FAILURE": "common part:{tag}",
          "BALANCE_OVER": "balance heat", "NCR_OPEN": "pattern ncr --by supplier",
          "DATE_ORDER": "show {type}:{tag}", "PIECE_OUT_OF_RANGE": "balance heat"}


def flags(view):
    rows, statuses, roots = [], {}, []
    order = list(FOLLOW)
    items = [(f, n) for n in view.nodes.values() for f in n["flags"] if f["code"] in FOLLOW]
    seen = set()
    for f, n in sorted(items, key=lambda x: (order.index(x[0]["code"]), x[1]["id"])):
        if (f["code"], f["text"]) in seen:
            continue
        seen.add((f["code"], f["text"]))
        nxt = FOLLOW[f["code"]].format(type=n["type"], tag=n["tag"])
        rows.append(row("hit" if f["level"] == "hit" else "warn", f"{q.TYPES[n['type']]['label']} {n['tag']}",
                        f"{f['text']}. Next: {nxt}", q.source_text(f.get("source")), n["id"],
                        f["code"].replace("_", " ")))
        statuses[n["id"]] = "hit" if f["level"] == "hit" else "warn"
        roots.append(n["id"])
    summary = f"{len(rows)} findings to start from: " + ", ".join(
        f"{c} {k.lower()}" for k, c in Counter(r["pill"] for r in rows).items()) + "." \
        if rows else "No blocked heat, failed calibration, expired qualification, open NCR or contradiction."
    return {"kind": "flags", "view": "flow", "title": "Findings to start from", "summary": summary,
            "roots": sorted(set(roots)), "statuses": statuses, "rows": rows, "data": {}}


def loose(view):
    rows = [row("warn", le["kind"].replace("_", " "), le["text"], q.source_text(le.get("source")), le.get("node"),
                "LOOSE END") for le in view.data.get("loose_ends", [])]
    rows += [row("warn", c["code"].replace("_", " ").lower(), c["text"], q.source_text(c["source"]), c["nodes"][0],
                 "CONTRADICTION") for c in view.data.get("contradictions", [])]
    statuses = {r["node"]: "warn" for r in rows if r["node"]}
    return {"kind": "loose", "view": "flow", "title": "Loose ends and contradictions",
            "summary": f"{len(rows)} points could not be linked or contradict each other. Each is a question for the "
                       "quality manager, not a verdict.", "roots": [], "statuses": statuses, "rows": rows, "data": {}}


def to_md(res):
    L = [f"# {res['title']}", ""]
    if res.get("question"):
        L.append(f"Question: {res['question']}")
    L += [f"Command: `{res['command']}`", "", res.get("answer") or res["summary"], ""]
    L += ["| Status | Item | Detail | Source |", "|---|---|---|---|"]
    for r in res["rows"]:
        L.append("| " + " | ".join(str(x).replace("|", "/") for x in (r["pill"], r["item"], r["detail"], r["source"]))
                 + " |")
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("workdir")
    ap.add_argument("command", choices=["trace", "evidence", "common", "balance", "pattern", "show", "find", "flags", "loose",
                                       "answer"])
    ap.add_argument("args", nargs="*")
    ap.add_argument("--upstream", action="store_true")
    ap.add_argument("--downstream", action="store_true")
    ap.add_argument("--since")
    ap.add_argument("--after")
    ap.add_argument("--by", choices=["supplier", "cause", "part-type"], default="supplier")
    ap.add_argument("--min", type=int, default=2)
    ap.add_argument("--tolerance", type=float, default=1.0)
    ap.add_argument("--save")
    ap.add_argument("--question", default="")
    ap.add_argument("--tab", default="")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    qdir = Path(a.workdir) / "output" / "queries"
    try:
        if a.command == "answer":
            if len(a.args) != 2:
                raise Stop("answer <name> \"<text>\"")
            f = qdir / f"{a.args[0]}.json"
            if not f.exists():
                raise Stop(f"{f} not found. Save the query first with --save {a.args[0]}.")
            res = json.loads(f.read_text())
            res["answer"] = a.args[1]
            f.write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n")
            (qdir / f"{a.args[0]}.md").write_text(to_md(res))
            print(f"answer stored in {f}")
            return
        data, _ = q.load_graph(a.workdir)
        view = q.View(data)
        for d in (a.since, a.after):
            if d and not q.parse_iso(d):
                raise Stop(f"{d} is not a date YYYY-MM-DD.")
        need = {"trace": 1, "evidence": 1, "common": 1, "balance": 1, "pattern": 1, "show": 1, "find": 1, "flags": 0,
                "loose": 0}[a.command]
        if len(a.args) != need:
            raise Stop(f"{a.command} takes {need} argument(s).")
        arg = a.args[0] if a.args else None
        if a.command == "trace":
            res = trace(view, resolve(view, arg), a.upstream, a.since, a.after)
        elif a.command == "evidence":
            res = evidence(view, resolve(view, arg))
        elif a.command == "common":
            res = common(view, resolve(view, arg))
        elif a.command == "balance":
            if arg != "heat":
                raise Stop("balance knows 'heat'.")
            res = balance(view, a.tolerance)
        elif a.command == "pattern":
            if arg != "ncr":
                raise Stop("pattern knows 'ncr'.")
            res = pattern(view, a.by, a.min)
        elif a.command == "show":
            res = show(view, resolve(view, arg))
        elif a.command == "flags":
            res = flags(view)
        elif a.command == "loose":
            res = loose(view)
        else:
            res = find(view, arg)
    except (Stop, q.RecordError) as e:
        print(f"STOPPED: {e}", file=sys.stderr)
        sys.exit(2)
    cmd = ["graph_query.py", a.command] + a.args
    if a.command == "trace":
        cmd.append("--upstream" if a.upstream else "--downstream")
    for flag, v in (("--since", a.since), ("--after", a.after)):
        if v:
            cmd += [flag, v]
    if a.command == "pattern":
        cmd += ["--by", a.by]
    res["command"] = "$ python " + shlex.join(cmd)
    res["question"] = a.question
    res["answer"] = ""
    if a.save:
        qdir.mkdir(parents=True, exist_ok=True)
        f = qdir / f"{a.save}.json"
        old = json.loads(f.read_text()) if f.exists() else {}
        seq = old.get("seq") or len(list(qdir.glob("*.json"))) + 1
        res.update({"name": a.save, "seq": seq, "tab": a.tab or old.get("tab") or a.save.replace("-", " ").title()})
        f.write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n")
        (qdir / f"{a.save}.md").write_text(to_md(res))
    print(json.dumps(res, indent=1, ensure_ascii=False) if a.json else to_md(res))


if __name__ == "__main__":
    main()

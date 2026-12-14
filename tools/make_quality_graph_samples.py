"""Builds the fictitious quality records of order 24-117 for the quality-graph skill.

    python tools/make_quality_graph_samples.py

Writes into examples/quality-graph/records/:
    certificates/MC-*.pdf                    seven material certificates EN 10204 3.1 and 3.2, one scanned
    supplier-letter_EF-QA-2026-031.pdf       the forge blocks heat H-4711
    heat-treatment-records_Example-Forge.pdf three furnace runs with charts, one page scanned
    weld-map_C-2398.pdf, weld-map_C-2401.pdf weld maps of both casings
    ndt-reports_24-117.pdf                   RT, PT and UT reports, one page scanned
    dimensional-reports_24-117.pdf           six dimensional reports, one page scanned
    itp_C-2401_rev3.pdf                      inspection and test plan with hold points
    shipping-release_SR-2398.pdf             release and shipment of C-2398
    field-report_FR-2398-01.pdf              crack in service, impeller stage 2 of C-2398
    as-built-serial-list_24-117.xlsx         parts, serials, heats, certificates, heat treatment batches, weights
    qualifications.xlsx                      welders and NDT personnel
    calibration-register.xlsx                calibration history of the measuring instruments
    ncr-log_24-117.xlsx                      nonconformance reports of the order
All companies, people, numbers and values are invented.
"""
import io
import random
from datetime import date
from pathlib import Path

import numpy as np
import pymupdf
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from PIL import Image, ImageFilter
from reportlab.graphics.shapes import Drawing, Line, PolyLine, String
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

OUT = Path(__file__).resolve().parent.parent / "examples" / "quality-graph" / "records"

N = ParagraphStyle("n", fontName="Helvetica", fontSize=9, leading=12.5, spaceAfter=5)
S = ParagraphStyle("s", fontName="Helvetica", fontSize=7.5, leading=10, spaceAfter=3)
C = ParagraphStyle("c", fontName="Helvetica", fontSize=8, leading=10)
H = ParagraphStyle("h", fontName="Helvetica-Bold", fontSize=10.5, leading=14, spaceBefore=8, spaceAfter=4)
T = ParagraphStyle("t", fontName="Helvetica-Bold", fontSize=15, leading=19, spaceAfter=4)
GRID = [("GRID", (0, 0), (-1, -1), 0.5, colors.black), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("FONTSIZE", (0, 0), (-1, -1), 8), ("TOPPADDING", (0, 0), (-1, -1), 2.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5)]
GREY = colors.Color(0.87, 0.87, 0.87)
ECW = "EXAMPLE COMPRESSOR WORKS"
ORDER = "24-117"

PARTS = [
    ("C-2398", "Rotor C-2398", "100", "Shaft", "shaft", "SH-23-077", "1.6582", "H-3302", "MC-0954", "", "Example Steel Mills", 620),
    ("C-2398", "Rotor C-2398", "110", "Impeller stage 1", "impeller", "IMP-23-0411", "1.4313", "H-4711", "MC-1187", "HT-0387", "Example Forge AG", 410),
    ("C-2398", "Rotor C-2398", "120", "Impeller stage 2", "impeller", "IMP-23-0412", "1.4313", "Heat 4711", "MC-1187", "HT-0388", "Example Forge AG", 410),
    ("C-2398", "Rotor C-2398", "130", "Impeller stage 3", "impeller", "IMP-23-0413", "1.4313", "H-4890", "MC-1244", "HT-0388", "Example Forge AG", 415),
    ("C-2398", "Casing C-2398", "200", "Casing", "casing", "CS-23-019", "GP240GH", "H-5120", "MC-0870", "", "Example Castings Ltd", 2850),
    ("C-2401", "Rotor C-2401", "100", "Shaft", "shaft", "SH-24-012", "1.6582", "H-3415", "MC-1201", "", "Example Steel Mills", 640),
    ("C-2401", "Rotor C-2401", "110", "Impeller stage 1", "impeller", "IMP-24-0102", "1.4313", "4711", "MC-1187", "HT-0387", "Example Forge AG", 410),
    ("C-2401", "Rotor C-2401", "120", "Impeller stage 2", "impeller", "IMP-24-0103", "1.4313", "H-4890", "MC-1244", "HT-0388", "Example Forge AG", 415),
    ("C-2401", "Rotor C-2401", "130", "Impeller stage 3", "impeller", "IMP-24-0104", "1.4313", "H-4890", "MC-1244", "HT-0391", "Example Forge AG", 415),
    ("C-2401", "Rotor C-2401", "140", "Impeller stage 4", "impeller", "IMP-24-0105", "1.4313", "H-4890", "MC-1244", "HT-0391", "Example Forge AG", 415),
    ("C-2401", "Casing C-2401", "200", "Casing", "casing", "CS-24-004", "GP240GH", "H-5188", "MC-1302", "", "Example Castings Ltd", 2870),
    ("C-2401", "Casing C-2401", "210", "Nozzle flange DN 300", "flange", "FL-24-031", "P250GH", "H-6021", "", "", "Example Steel Mills", 85),
    ("C-2401", "Diaphragms C-2401", "310", "Diaphragm 1", "diaphragm", "DI-24-021", "GP240GH", "H-7004", "MC-1310", "", "Example Castings Ltd", 380),
    ("C-2401", "Diaphragms C-2401", "320", "Diaphragm 2", "diaphragm", "DI-24-022", "GP240GH", "H-7004", "MC-1310", "", "Example Castings Ltd", 380),
]

CHEM_CRNIMO = ["0.34", "0.27", "0.68", "0.011", "0.004", "1.52", "1.48", "0.21"]
CERTS = [
    dict(number="MC-1187", issuer="Example Forge AG", ctype="3.1", date="2025-12-15", po="4500231187",
         product="Impeller forgings, die forged, quenched and tempered", form="forging", heat="H-4711",
         grade="X3CrNiMo13-4 (1.4313)", qty="3 pcs", weight="1230 kg", ident="Forging no. F-4711-1 to F-4711-3",
         chem=["0.028", "0.41", "0.72", "0.019", "0.002", "12.71", "4.12", "0.52"],
         mech=["742", "861", "19", "64", "92"], ht="Quenched 1020 °C / oil, tempered 590 °C / 6 h"),
    dict(number="MC-1244", issuer="Example Forge AG", ctype="3.1", date="2025-12-19", po="4500231244",
         product="Impeller forgings, die forged, quenched and tempered", form="forging", heat="H-4890",
         grade="X3CrNiMo13-4 (1.4313)", qty="3 pcs", weight="1245 kg", ident="Forging no. F-4890-1 to F-4890-3",
         chem=["0.031", "0.38", "0.69", "0.021", "0.003", "12.64", "4.07", "0.55"],
         mech=["735", "852", "20", "66", "88"], ht="Quenched 1020 °C / oil, tempered 590 °C / 6 h", scanned=True),
    dict(number="MC-0954", issuer="Example Steel Mills", ctype="3.1", date="2025-10-07", po="4500230954",
         product="Forged round bar, diameter 320 mm, length 2.4 m", form="bar", heat="H-3302",
         grade="34CrNiMo6 (1.6582)", qty="1 bar", weight="980 kg", ident="Bar no. 3302-07",
         chem=CHEM_CRNIMO, mech=["812", "968", "15", "58", "71"], ht="Quenched and tempered"),
    dict(number="MC-1201", issuer="Example Steel Mills", ctype="3.1", date="2026-01-26", po="4500231201",
         product="Forged round bar, diameter 320 mm, length 2.5 m", form="bar", heat="H-3415",
         grade="34CrNiMo6 (1.6582)", qty="1 bar", weight="1000 kg", ident="Bar no. 3415-02",
         chem=["0.35", "0.25", "0.66", "0.009", "0.003", "1.55", "1.46", "0.22"], mech=["798", "951", "16", "60", "68"], ht="Quenched and tempered"),
    dict(number="MC-0870", issuer="Example Castings Ltd", ctype="3.2", date="2025-09-30", po="4500230870",
         product="Compressor casing, steel casting, pattern CP-2398", form="casting", heat="H-5120",
         grade="GP240GH (1.0619)", qty="1 pc", weight="2900 kg", ident="Casting no. EC-5120-1",
         chem=["0.18", "0.42", "1.02", "0.014", "0.008", "0.12", "0.09", "0.03"],
         mech=["276", "498", "26", "-", "54"], ht="Normalized 930 °C, tempered 680 °C"),
    dict(number="MC-1302", issuer="Example Castings Ltd", ctype="3.2", date="2026-01-14", po="4500231302",
         product="Compressor casing, steel casting, pattern CP-2398", form="casting", heat="H-5188",
         grade="GP240GH (1.0619)", qty="1 pc", weight="2910 kg", ident="Casting no. EC-5188-1",
         chem=["0.19", "0.42", "1.02", "0.014", "0.008", "0.12", "0.09", "0.03"],
         mech=["281", "502", "25", "-", "49"], ht="Normalized 930 °C, tempered 680 °C"),
    dict(number="MC-1310", issuer="Example Castings Ltd", ctype="3.1", date="2026-02-03", po="4500231310",
         product="Diaphragm castings, pattern DP-2401-1 and DP-2401-2", form="casting", heat="H-7004",
         grade="GP240GH (1.0619)", qty="2 pcs", weight="770 kg", ident="Casting no. EC-7004-1, EC-7004-2",
         chem=["0.17", "0.39", "0.98", "0.012", "0.007", "0.10", "0.08", "0.02"],
         mech=["268", "489", "27", "-", "51"], ht="Normalized 930 °C, tempered 680 °C"),
]

HT_RUNS = [
    dict(batch="HT-0387", furnace="F2", date="2025-11-18", parts=["IMP-23-0411", "IMP-24-0102"],
         forgings=["F-4711-1", "F-4711-3"], heats=["H-4711", "H-4711"], q=1020, t=590),
    dict(batch="HT-0388", furnace="F2", date="2025-11-25", parts=["IMP-23-0412", "IMP-23-0413", "IMP-24-0103"],
         forgings=["F-4711-2", "F-4890-1", "F-4890-2"], heats=["H-4711", "H-4890", "H-4890"], q=1020, t=590,
         scanned=True),
    dict(batch="HT-0391", furnace="F3", date="2025-12-09", parts=["IMP-24-0104", "IMP-24-0105"],
         forgings=["F-4890-3", "F-4890-4"], heats=["H-4890", "H-4890"], q=1020, t=590),
]

WELDS = {
    "C-2398": dict(number="WM-2398", rev="1", drawing="DWG 2398-200", rows=[
        ["WN-03", "Nozzle boss to casing", "CS-23-019", "WPS-031", "W-07", "2026-01-20", "RT"],
        ["WN-05", "Suction nozzle to casing", "CS-23-019", "WPS-044", "W-12", "2026-02-14", "RT"]]),
    "C-2401": dict(number="WM-2401", rev="2", drawing="DWG 2401-200", rows=[
        ["WN-01", "Nozzle flange to casing", "FL-24-031 / CS-24-004", "WPS-044", "W-12", "2026-03-10", "RT"],
        ["WN-02", "Repair weld casing, NCR-031", "CS-24-004", "WPS-031", "W-12", "2026-04-02", "PT"],
        ["WN-04", "Repair weld diaphragm, NCR-029", "DI-24-021", "WPS-031", "W-07", "2026-05-11", "PT"]]),
}

NDT = [
    dict(number="RT-2210", method="RT", date="2026-01-28", machine="C-2398", inspector="NI-09", name="S. Brenner",
         items=[["WN-03", "CS-23-019", "No recordable indication", "Accepted"],
                ["WN-05", "CS-23-019", "No recordable indication", "Accepted"]], technique="X-ray, film class C5"),
    dict(number="RT-2240", method="RT", date="2026-04-08", machine="C-2401", inspector="NI-09", name="S. Brenner",
         items=[["WN-01", "FL-24-031 / CS-24-004", "No recordable indication", "Accepted"]],
         technique="X-ray, film class C5"),
    dict(number="PT-2251", method="PT", date="2026-05-14", machine="C-2401", inspector="NI-09", name="S. Brenner",
         items=[["WN-02", "CS-24-004", "No relevant indication", "Accepted"],
                ["WN-04", "DI-24-021", "No relevant indication", "Accepted"]], technique="Red dye, solvent removable"),
    dict(number="UT-3301", method="UT", date="2025-12-05", machine="C-2398", inspector="NI-14", name="R. Albers",
         items=[["", "IMP-23-0411", "No reportable indication", "Accepted"],
                ["", "IMP-23-0412", "No reportable indication", "Accepted"],
                ["", "IMP-23-0413", "No reportable indication", "Accepted"]],
         technique="Contact, 2 MHz straight beam, hub and shroud", scanned=True),
    dict(number="UT-3355", method="UT", date="2025-12-08", machine="C-2401", inspector="NI-14", name="R. Albers",
         items=[["", "IMP-24-0102", "No reportable indication", "Accepted"],
                ["", "IMP-24-0103", "No reportable indication", "Accepted"]],
         technique="Contact, 2 MHz straight beam, hub and shroud"),
    dict(number="UT-3362", method="UT", date="2025-12-16", machine="C-2401", inspector="NI-09", name="S. Brenner",
         items=[["", "IMP-24-0104", "No reportable indication", "Accepted"],
                ["", "IMP-24-0105", "No reportable indication", "Accepted"]],
         technique="Contact, 2 MHz straight beam, hub and shroud"),
]

DIMS = [
    dict(number="DR-198", date="2026-02-20", serial="IMP-23-0411", part="Impeller stage 1", machine="C-2398",
         drawing="DWG 2398-110", rows=[["1", "Bore diameter", "120.000 H7", "120.012", "MS-0815"],
                                       ["2", "Hub length", "86.0 +/-0.1", "86.04", "MS-0815"],
                                       ["3", "Outer diameter", "640.0 +/-0.2", "640.06", "MS-0815"]]),
    dict(number="DR-201", date="2026-04-08", serial="IMP-24-0102", part="Impeller stage 1", machine="C-2401",
         drawing="DWG 2401-110", rows=[["1", "Bore diameter", "120.000 H7", "120.018", "MS-0815"],
                                       ["2", "Hub length", "86.0 +/-0.1", "86.07", "MS-0815"],
                                       ["3", "Outer diameter", "640.0 +/-0.2", "639.88", "MS-0815"]]),
    dict(number="DR-202", date="2026-06-22", serial="SH-24-012", part="Shaft", machine="C-2401",
         drawing="DWG 2401-100", rows=[["1", "Bearing journal DE", "110.000 g6", "109.982", "MM-0210"],
                                       ["2", "Bearing journal NDE", "110.000 g6", "109.979", "MM-0210"],
                                       ["3", "Overall length", "1840 +/-0.5", "1840.2", "MS-0815"],
                                       ["4", "Impeller seat length", "352.0 +/-0.1", "352.06", "MS-0815"]],
         scanned=True),
    dict(number="DR-203", date="2026-07-30", serial="DI-24-021", part="Diaphragm 1", machine="C-2401",
         drawing="DWG 2401-310", rows=[["1", "Fit diameter", "880.0 h8", "879.91", "MS-0815"],
                                       ["2", "Width", "64.0 +/-0.1", "64.03", "MS-0815"]]),
    dict(number="DR-204", date="2026-07-02", serial="IMP-24-0103", part="Impeller stage 2", machine="C-2401",
         drawing="DWG 2401-120", rows=[["1", "Bore diameter", "120.000 H7", "120.014", "MM-0210"],
                                       ["2", "Hub length", "86.0 +/-0.1", "85.97", "MM-0210"]]),
    dict(number="DR-205", date="2026-08-05", serial="CS-24-004", part="Casing", machine="C-2401",
         drawing="DWG 2401-200", rows=[["1", "Bearing bore DE", "180.000 H6", "180.011", ""],
                                       ["2", "Split flange flatness", "0.05", "0.03", ""],
                                       ["3", "Nozzle face height", "455.0 +/-0.3", "455.12", ""]]),
]


def table(rows, widths, head_rows=1, extra=()):
    t = Table(rows, colWidths=widths, repeatRows=head_rows)
    t.setStyle(TableStyle(GRID + [("BACKGROUND", (0, 0), (-1, head_rows - 1), GREY),
                                  ("FONTNAME", (0, 0), (-1, head_rows - 1), "Helvetica-Bold")] + list(extra)))
    return t


def kv(rows, widths=(34 * mm, 54 * mm, 34 * mm, 52 * mm)):
    t = Table(rows, colWidths=list(widths))
    t.setStyle(TableStyle(GRID + [("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                                  ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold")]))
    return t


def pdf(story, header, footer, title):
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=20 * mm,
                            bottomMargin=20 * mm, title=title)

    def draw(canvas, d):
        canvas.saveState()
        canvas.setFont("Helvetica-Bold", 8)
        canvas.drawString(18 * mm, A4[1] - 12 * mm, header)
        canvas.setFont("Helvetica", 7)
        canvas.drawString(18 * mm, 12 * mm, footer)
        canvas.drawRightString(A4[0] - 18 * mm, 12 * mm, f"Page {d.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=draw, onLaterPages=draw)
    return buf.getvalue()


def scan(page_pdf, seed, angle, dpi=130):
    random.seed(seed)
    rng = np.random.default_rng(seed)
    src = pymupdf.open(stream=page_pdf, filetype="pdf")
    out = pymupdf.open()
    for page in src:
        img = Image.open(io.BytesIO(page.get_pixmap(dpi=dpi).tobytes("png"))).convert("L")
        img = img.rotate(angle + random.uniform(-0.15, 0.15), resample=Image.BICUBIC, fillcolor=255)
        arr = np.asarray(img, dtype=np.float32) * 0.9 + 16 + rng.normal(0, 6, img.size[::-1])
        img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.4))
        b = io.BytesIO()
        img.save(b, "JPEG", quality=58)
        new = out.new_page(width=page.rect.width, height=page.rect.height)
        new.insert_image(new.rect, stream=b.getvalue())
    return out.tobytes()


def join(parts, path):
    book = pymupdf.open()
    for part in parts:
        book.insert_pdf(pymupdf.open(stream=part, filetype="pdf"))
    book.save(path, garbage=3, deflate=True)


def fictitious():
    return Paragraph("Fictitious sample document for demonstration", S)


def certificate(c):
    head = f"{c['issuer'].upper()}  |  Inspection certificate EN 10204 {c['ctype']}"
    story = [Paragraph(c["issuer"].upper(), T), fictitious(), Spacer(1, 3 * mm),
             Paragraph(f"INSPECTION CERTIFICATE EN 10204 - {c['ctype']}", H),
             kv([["Certificate no.", c["number"], "Date", c["date"]],
                 ["Customer", "Example Compressor Works", "Purchase order", c["po"]],
                 ["Order ref.", f"Job {ORDER}", "Delivery cond.", Paragraph(c["ht"], C)],
                 ["Product", Paragraph(c["product"], C), "Material", Paragraph(c["grade"], C)]]),
             Spacer(1, 4 * mm), Paragraph("Delivered items", H),
             table([["Heat no.", "Quantity", "Net weight", "Identification"],
                    [c["heat"], c["qty"], c["weight"], Paragraph(c["ident"], C)]],
                   [30 * mm, 26 * mm, 28 * mm, 90 * mm]),
             Spacer(1, 4 * mm),
             Paragraph("Chemical composition, heat analysis, mass %", N),
             table([["Heat", "C", "Si", "Mn", "P", "S", "Cr", "Ni", "Mo"], [c["heat"]] + c["chem"]],
                   [26 * mm] + [18.5 * mm] * 8),
             Spacer(1, 3 * mm),
             Paragraph("Mechanical properties, room temperature; impact test at 0 °C, mean of three", N),
             table([["Heat", "Rp0.2 MPa", "Rm MPa", "A %", "Z %", "KV J"], [c["heat"]] + c["mech"]],
                   [30 * mm] + [28.8 * mm] * 5),
             Spacer(1, 4 * mm),
             Paragraph(f"Heat treatment: {c['ht']}.", N),
             Paragraph("Marking: heat number and identification hard-stamped. We hereby certify that the products "
                       "described above comply with the terms of the order.", N),
             Spacer(1, 6 * mm),
             kv([["Inspected by", "Quality department", "Date", c["date"]]]
                + ([["Validated by", "Independent inspector, Example Inspection Body", "Date", c["date"]]]
                   if c["ctype"] == "3.2" else []))]
    data = pdf(story, head, f"{c['issuer']}  |  {c['number']}", c["number"])
    return scan(data, seed=11, angle=-0.8) if c.get("scanned") else data


def supplier_letter():
    story = [Paragraph("EXAMPLE FORGE AG", T), fictitious(), Spacer(1, 6 * mm),
             Paragraph("Example Compressor Works<br/>Quality Department<br/>Purchasing", N), Spacer(1, 4 * mm),
             kv([["Our ref.", "EF-QA-2026-031", "Date", "8 September 2026"],
                 ["Your orders", "4500231187", "Subject", "Blocking of heat H-4711"]]),
             Spacer(1, 6 * mm),
             Paragraph("<b>Quality notification: blocking of heat H-4711</b>", N),
             Paragraph("During a periodic retest of retained samples we found impact energy values below the order "
                       "requirement for heat H-4711, material X3CrNiMo13-4. The retest was done on samples from the "
                       "same heat treatment lot as the delivered forgings.", N),
             Paragraph("We block heat H-4711 with immediate effect. Our certificate MC-1187 of 15 December 2025 "
                       "covers three impeller forgings from this heat, forging no. F-4711-1 to F-4711-3, delivered "
                       "under your purchase order 4500231187.", N),
             Paragraph("Please identify where the forgings were used and inform us. We will propose the further "
                       "steps after our root cause investigation, report EF-RCA-2026-012.", N),
             Spacer(1, 10 * mm),
             Paragraph("Kind regards<br/>Example Forge AG, Quality Management", N)]
    return pdf(story, "EXAMPLE FORGE AG  |  Quality notification", "EF-QA-2026-031", "EF-QA-2026-031")


def ht_chart(run):
    d = Drawing(170 * mm, 62 * mm)
    x0, y0, w, h = 14 * mm, 8 * mm, 150 * mm, 48 * mm
    d.add(Line(x0, y0, x0 + w, y0, strokeWidth=0.8))
    d.add(Line(x0, y0, x0, y0 + h, strokeWidth=0.8))
    for k in range(0, 1201, 200):
        yy = y0 + h * k / 1100
        if k <= 1100:
            d.add(Line(x0 - 2, yy, x0 + w, yy, strokeWidth=0.2, strokeColor=colors.grey))
            d.add(String(x0 - 12 * mm, yy - 2, f"{k} °C", fontSize=6))
    for hr in range(0, 25, 4):
        xx = x0 + w * hr / 24
        d.add(String(xx - 2, y0 - 6, f"{hr} h", fontSize=6))
    q, t = run["q"], run["t"]
    pts = [(0, 20), (3, q), (5, q), (5.2, 60), (8, 40), (11, t), (17, t), (22, 80), (24, 40)]
    flat = []
    for hr, temp in pts:
        flat += [x0 + w * hr / 24, y0 + h * temp / 1100]
    d.add(PolyLine(flat, strokeColor=colors.Color(0.7, 0.1, 0.1), strokeWidth=1.2))
    d.add(String(x0 + w * 3 / 24, y0 + h * q / 1100 + 3, f"austenitize {q} °C", fontSize=6.5))
    d.add(String(x0 + w * 11 / 24, y0 + h * t / 1100 + 3, f"temper {t} °C / 6 h", fontSize=6.5))
    d.add(String(x0 + w - 40 * mm, y0 + h + 2, f"Furnace {run['furnace']}  run {run['batch']}", fontSize=7))
    return d


def ht_record(run):
    rows = [["Pos.", "Forging no.", "Customer serial", "Heat no.", "Thermocouple"]]
    for i, (f, s, h) in enumerate(zip(run["forgings"], run["parts"], run["heats"]), 1):
        rows.append([str(i), f, s, h, f"TC{i}"])
    story = [Paragraph("EXAMPLE FORGE AG", T), fictitious(),
             Paragraph("HEAT TREATMENT RECORD", H),
             kv([["Furnace run", run["batch"], "Date", run["date"]],
                 ["Furnace", f"{run['furnace']}, car bottom, survey SV-{run['furnace']}-2025", "Customer",
                  "Example Compressor Works"],
                 ["Cycle", "Quench and temper", "Customer order", "Job " + ORDER]]),
             Spacer(1, 4 * mm), Paragraph("Load", N),
             table(rows, [12 * mm, 32 * mm, 40 * mm, 30 * mm, 30 * mm]),
             Spacer(1, 4 * mm), Paragraph("Time-temperature chart (recorder print, thermocouple TC1)", N),
             ht_chart(run),
             Spacer(1, 4 * mm),
             kv([["Operator", "Furnace shift B", "Checked", "Heat treatment supervisor"]])]
    data = pdf(story, "EXAMPLE FORGE AG  |  Heat treatment record", f"Heat treatment record {run['batch']}",
               run["batch"])
    return scan(data, seed=21, angle=0.7) if run.get("scanned") else data


def weld_map(machine):
    w = WELDS[machine]
    rows = [["Weld no.", "Description", "Parts joined (serial)", "WPS", "Welder", "Date welded", "NDT"]]
    rows += [[r[0], Paragraph(r[1], C), Paragraph(r[2], C), r[3], r[4], r[5], r[6]] for r in w["rows"]]
    story = [Paragraph(ECW, T), fictitious(), Paragraph(f"WELD MAP, CASING {machine}", H),
             kv([["Document no.", w["number"], "Revision", w["rev"]],
                 ["Machine", f"Centrifugal compressor {machine}", "Drawing", w["drawing"]],
                 ["Order", ORDER, "Customer", "Example Refining Co." if machine == "C-2398" else "stock order"]]),
             Spacer(1, 4 * mm),
             table(rows, [18 * mm, 40 * mm, 36 * mm, 18 * mm, 16 * mm, 24 * mm, 14 * mm]),
             Spacer(1, 4 * mm),
             Paragraph("Welders and procedures: see the welder qualification register of Example Compressor Works. "
                       "NDT extent 100 % for all welds listed.", N),
             Spacer(1, 6 * mm),
             kv([["Prepared", "Welding coordinator", "Date", w["rows"][-1][5]]])]
    return pdf(story, f"{ECW}  |  Weld map", f"{w['number']} Rev. {w['rev']}", w["number"])


def ndt_report(r):
    rows = [["Weld no.", "Part serial", "Result of examination", "Evaluation"]] + r["items"]
    story = [Paragraph(ECW + ", NDT LABORATORY", T), fictitious(),
             Paragraph(f"NON-DESTRUCTIVE EXAMINATION REPORT, {r['method']}", H),
             kv([["Report no.", r["number"], "Date of examination", r["date"]],
                 ["Machine", r["machine"], "Order", ORDER],
                 ["Technique", Paragraph(r["technique"], C), "Extent", "100 %"],
                 ["Examiner", f"{r['name']}, stamp {r['inspector']}", "Level", "2"]]),
             Spacer(1, 4 * mm),
             table(rows, [22 * mm, 42 * mm, 66 * mm, 44 * mm]),
             Spacer(1, 4 * mm),
             Paragraph("Acceptance according to the order specification. Equipment and consumables recorded in the "
                       "laboratory log.", N),
             Spacer(1, 6 * mm),
             kv([["Examined by", f"{r['name']} ({r['inspector']})", "Date", r["date"]]])]
    data = pdf(story, f"{ECW}  |  NDT report {r['method']}", r["number"], r["number"])
    return scan(data, seed=31, angle=-0.6) if r.get("scanned") else data


def dim_report(r):
    rows = [["Char.", "Feature", "Nominal / tolerance", "Actual", "Instrument no."]] + r["rows"]
    story = [Paragraph(ECW, T), fictitious(), Paragraph("DIMENSIONAL INSPECTION REPORT", H),
             kv([["Report no.", r["number"], "Date", r["date"]],
                 ["Part", r["part"], "Serial no.", r["serial"]],
                 ["Machine", r["machine"], "Drawing", r["drawing"]]]),
             Spacer(1, 4 * mm),
             table(rows, [14 * mm, 50 * mm, 40 * mm, 30 * mm, 40 * mm]),
             Spacer(1, 4 * mm),
             Paragraph("All dimensions in mm. Measured at 20 °C +/- 2 °C.", N),
             Spacer(1, 6 * mm),
             kv([["Inspector", "Quality inspection, shift A", "Date", r["date"]]])]
    data = pdf(story, f"{ECW}  |  Dimensional inspection report", r["number"], r["number"])
    return scan(data, seed=41, angle=0.6) if r.get("scanned") else data


def itp():
    rows = [["Step", "Activity", "Object", "Type", "Status", "Signed"],
            ["03", "Material certificates review", "All pressure parts", "R", "Done", "2026-02-10"],
            ["06", "Impeller UT", "Impellers", "W", "Done", "2025-12-16"],
            ["HP-09", "Rotor balancing", "Rotor C-2401", "H", "Done", "2026-08-14"],
            ["10", "Dimensional check casing", "Casing C-2401", "R", "Done", "2026-08-05"],
            ["HP-12", "Hydrostatic test", "Casing C-2401", "H", "Open", ""],
            ["HP-15", "Mechanical run test", "C-2401", "H", "Open", ""],
            ["16", "Final documentation review", "C-2401", "R", "Open", ""]]
    story = [Paragraph(ECW, T), fictitious(), Paragraph("INSPECTION AND TEST PLAN", H),
             kv([["ITP no.", "ITP-2401", "Revision", "3"],
                 ["Machine", "Centrifugal compressor C-2401", "Order", ORDER],
                 ["Planned shipment", "15 January 2027", "Date", "2026-08-14"]]),
             Spacer(1, 4 * mm),
             table(rows, [16 * mm, 52 * mm, 36 * mm, 12 * mm, 22 * mm, 30 * mm]),
             Spacer(1, 3 * mm),
             Paragraph("Type: H hold point, W witness point, R review. Status as of the revision date.", S)]
    return pdf(story, f"{ECW}  |  Inspection and test plan", "ITP-2401 Rev. 3", "ITP-2401")


def shipping_release():
    story = [Paragraph(ECW, T), fictitious(), Paragraph("SHIPPING RELEASE", H),
             kv([["Release no.", "SR-2398", "Date", "14 Aug 2026"],
                 ["Machine", "Centrifugal compressor C-2398", "Order", ORDER],
                 ["Consignee", "Example Refining Co.", "Delivery note", "DN-26-0815"]]),
             Spacer(1, 4 * mm),
             table([["Item", "Assembly", "Remark"], ["1", "Rotor C-2398", "Installed in casing"],
                    ["2", "Casing C-2398", "Preserved for transport"]], [16 * mm, 60 * mm, 98 * mm]),
             Spacer(1, 4 * mm),
             Paragraph("Compressor C-2398 was released and shipped on 14 Aug 2026 to Example Refining Co.", N),
             Spacer(1, 6 * mm),
             kv([["Released by", "Quality manager", "Date", "14 Aug 2026"]])]
    return pdf(story, f"{ECW}  |  Shipping release", "SR-2398", "SR-2398")


def field_report():
    story = [Paragraph("EXAMPLE REFINING CO.", T), fictitious(), Paragraph("FIELD FAILURE REPORT", H),
             kv([["Report no.", "FR-2398-01", "Date", "4 Nov 2026"],
                 ["Equipment", "Centrifugal compressor C-2398", "Supplier", "Example Compressor Works"],
                 ["Found during", "Borescope inspection, 2 Nov 2026", "Operating hours", "1,920 h"]]),
             Spacer(1, 4 * mm),
             Paragraph("<b>Finding</b>", N),
             Paragraph("A crack of about 14 mm length was found at the blade root of the impeller of stage 2, serial "
                       "IMP-23-0412, leading edge side. The compressor was shut down. The other impellers showed no "
                       "indication during the borescope inspection.", N),
             Paragraph("We ask Example Compressor Works for a root cause analysis and for a statement on other "
                       "machines with impellers of the same origin.", N),
             Spacer(1, 6 * mm),
             kv([["Reported by", "Maintenance engineering", "Date", "4 Nov 2026"]])]
    return pdf(story, "EXAMPLE REFINING CO.  |  Field failure report", "FR-2398-01", "FR-2398-01")


def sheet(wb, title, head, rows, widths, first=False, pre=()):
    ws = wb.active if first else wb.create_sheet()
    ws.title = title
    for line in pre:
        ws.append(line)
    ws.append(head)
    hr = ws.max_row
    for cell in ws[hr]:
        cell.font = Font(bold=True)
        cell.fill = PatternFill("solid", fgColor="DDDDDD")
        cell.alignment = Alignment(wrap_text=True, vertical="top")
    for r in rows:
        ws.append(r)
    for i, w in enumerate(widths):
        ws.column_dimensions[chr(65 + i)].width = w
    return ws


def d(s):
    return date.fromisoformat(s)


def excel_lists():
    wb = Workbook()
    head = ["Machine", "Assembly", "Pos.", "Description", "Part type", "Serial no.", "Material", "Heat no.",
            "Certificate", "HT batch", "Supplier", "Raw weight kg"]
    sheet(wb, "As-built 24-117", head, [list(p) for p in PARTS], [9, 18, 6, 22, 10, 13, 10, 10, 11, 10, 20, 12],
          first=True, pre=[["As-built serial list, order 24-117, Example Compressor Works (fictitious)"],
                           ["Status 2026-08-14. Heat no. as transferred from the material marking."], []])
    wb.save(OUT / "as-built-serial-list_24-117.xlsx")

    wb = Workbook()
    sheet(wb, "Welders", ["Welder ID", "Name", "Standard", "Process", "Qualified on", "Valid until", "Certificate"],
          [["W-07", "T. Lindqvist", "ISO 9606-1", "111 / 141", d("2024-01-11"), d("2027-01-11"), "WQ-07-24"],
           ["W-12", "M. Ferreira", "ISO 9606-1", "111 / 141", d("2023-03-03"), d("2026-03-03"), "WQ-12-23"],
           ["W-15", "A. Kowalski", "ISO 9606-1", "135", d("2025-06-30"), d("2027-06-30"), "WQ-15-25"]],
          [10, 14, 12, 10, 13, 13, 12], first=True)
    sheet(wb, "NDT personnel", ["Stamp", "Name", "Methods", "Level", "Standard", "Valid until"],
          [["NI-09", "S. Brenner", "RT, PT, UT", "2", "ISO 9712", d("2028-02-01")],
           ["NI-14", "R. Albers", "UT", "2", "ISO 9712", d("2027-05-15")]], [8, 14, 12, 7, 10, 13])
    for ws in wb.worksheets:
        for row in ws.iter_rows(min_row=2):
            for cell in row:
                if isinstance(cell.value, date):
                    cell.number_format = "DD.MM.YYYY"
    wb.save(OUT / "qualifications.xlsx")

    wb = Workbook()
    rows = [["MS-0815", "Caliper 0-300 mm", d("2025-09-10"), "passed", "KC-0815-25", d("2026-03-10")],
            ["MM-0210", "Outside micrometer 100-125 mm", d("2025-05-02"), "passed", "KC-0210-25", d("2026-05-02")],
            ["HG-0033", "Height gauge 600 mm", d("2026-01-20"), "passed", "KC-0033-26", d("2027-01-20")],
            ["MS-0815", "Caliper 0-300 mm", d("2026-03-12"), "passed", "KC-0815-26A", d("2026-09-12")],
            ["MS-0816", "Caliper 0-300 mm", d("2026-04-15"), "passed", "KC-0816-26", d("2026-10-15")],
            ["MM-0210", "Outside micrometer 100-125 mm", d("2026-05-02"), "passed", "KC-0210-26", d("2027-05-02")],
            ["MS-0815", "Caliper 0-300 mm", d("2026-09-10"), "failed, out of tolerance +0.04 mm", "KC-0815-26B", None]]
    ws = sheet(wb, "Register", ["Instrument no.", "Description", "Calibration date", "Result", "Certificate",
                                "Next due"], rows, [14, 28, 15, 30, 13, 12], first=True)
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            if isinstance(cell.value, date):
                cell.number_format = "DD.MM.YYYY"
    wb.save(OUT / "calibration-register.xlsx")

    wb = Workbook()
    rows = [["NCR-027", d("2026-01-12"), "CS-23-019", "Casing", "C-2398", "Example Castings Ltd", "Porosity",
             "Porosity in split flange face after rough machining", "Closed", d("2026-02-02")],
            ["NCR-029", d("2026-04-20"), "DI-24-021", "Diaphragm 1", "C-2401", "Example Castings Ltd", "porosity",
             "Porosity cluster at vane root, repair welded WN-04", "Closed", d("2026-05-20")],
            ["NCR-030", d("2026-03-02"), "IMP-24-0103", "Impeller stage 2", "C-2401", "Example Forge AG",
             "Surface indication", "Linear indication on hub face after machining, removed by grinding", "Closed",
             d("2026-03-09")],
            ["NCR-031", d("2026-03-25"), "CS-24-004", "Casing", "C-2401", "Example Castings Ltd", "Porosity",
             "Porosity at nozzle boss, repair welded WN-02, re-test open", "Open", None]]
    ws = sheet(wb, "NCR log", ["NCR no.", "Date", "Part serial", "Part", "Machine", "Supplier", "Cause",
                               "Description", "Status", "Closed on"], rows, [10, 12, 13, 16, 9, 20, 16, 50, 8, 12],
               first=True)
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            if isinstance(cell.value, date):
                cell.number_format = "DD.MM.YYYY"
    wb.save(OUT / "ncr-log_24-117.xlsx")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "certificates").mkdir(exist_ok=True)
    for c in CERTS:
        join([certificate(c)], OUT / "certificates" / f"{c['number']}_{c['heat']}.pdf")
    join([supplier_letter()], OUT / "supplier-letter_EF-QA-2026-031.pdf")
    join([ht_record(r) for r in HT_RUNS], OUT / "heat-treatment-records_Example-Forge.pdf")
    for m in WELDS:
        join([weld_map(m)], OUT / f"weld-map_{m}.pdf")
    join([ndt_report(r) for r in NDT], OUT / "ndt-reports_24-117.pdf")
    join([dim_report(r) for r in DIMS], OUT / "dimensional-reports_24-117.pdf")
    join([itp()], OUT / "itp_C-2401_rev3.pdf")
    join([shipping_release()], OUT / "shipping-release_SR-2398.pdf")
    join([field_report()], OUT / "field-report_FR-2398-01.pdf")
    excel_lists()
    total = sum(p.stat().st_size for p in OUT.rglob("*") if p.is_file())
    print(f"wrote {OUT}, {total // 1024} KB")


if __name__ == "__main__":
    main()

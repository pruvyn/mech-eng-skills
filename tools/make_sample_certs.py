"""Builds the fictitious sample set for material-certificate-check.

    python tools/make_sample_certs.py

Writes into examples/material-certificate-check/:
    purchase-order.pdf            order text plus material data sheet MDS-114
    certificate-A.pdf             inspection certificate with six planted deviations
    certificate-A-scanned.pdf     the same as a poor scan
    certificate-B.pdf             a clean certificate with values on the limits
    expected-findings.md          what a correct check has to report
All companies, numbers and documents are invented.
"""
import io
import random
from pathlib import Path

import numpy as np
import pymupdf
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

OUT = Path(__file__).resolve().parent.parent / "examples" / "material-certificate-check"

N = ParagraphStyle("n", fontName="Helvetica", fontSize=9, leading=12.5)
S = ParagraphStyle("s", fontName="Helvetica", fontSize=7.5, leading=10)
B = ParagraphStyle("b", fontName="Helvetica-Bold", fontSize=9, leading=12.5)
H = ParagraphStyle("h", fontName="Helvetica-Bold", fontSize=10.5, leading=14, spaceBefore=9, spaceAfter=3)
T = ParagraphStyle("t", fontName="Helvetica-Bold", fontSize=15, leading=19)
GRID = [("GRID", (0, 0), (-1, -1), 0.5, colors.black), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5), ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
GREY = colors.Color(0.87, 0.87, 0.87)


def table(rows, widths, head_rows=1, extra=()):
    t = Table(rows, colWidths=widths)
    t.setStyle(TableStyle(GRID + [("BACKGROUND", (0, 0), (-1, head_rows - 1), GREY),
                                  ("FONTNAME", (0, 0), (-1, head_rows - 1), "Helvetica-Bold")] + list(extra)))
    return t


def footer(text):
    def draw(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 7)
        canvas.drawString(18 * mm, 10 * mm, text)
        canvas.drawRightString(A4[0] - 18 * mm, 10 * mm, f"Page {doc.page}")
        canvas.restoreState()
    return draw


def build_order(path):
    doc = SimpleDocTemplate(str(path), pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm,
                            bottomMargin=16 * mm, title="Purchase order (fictitious sample)")
    limits = [["Element", "C", "Si", "Mn", "P", "S", "Cr", "Mo", "Ni", "Cu", "Al", "H"],
              ["min.", "0.38", "–", "0.60", "–", "–", "0.90", "0.15", "–", "–", "0.015", "–"],
              ["max.", "0.45", "0.40", "0.90", "0.020", "0.015", "1.20", "0.30", "0.30", "0.25", "0.050", "2.0 ppm"]]
    mech = [["Property", "Requirement", "Test standard"],
            ["Yield strength Rp0.2", "min. 500 MPa", "EN ISO 6892-1, room temperature"],
            ["Tensile strength Rm", "750 to 900 MPa", "EN ISO 6892-1, room temperature"],
            ["Elongation A", "min. 14 %", "EN ISO 6892-1"],
            ["Reduction of area Z", "min. 55 %", "EN ISO 6892-1"],
            ["Impact energy KV", "average of 3 min. 35 J, no single value below 25 J,\nat -20 °C, longitudinal", "EN ISO 148-1, V-notch"],
            ["Hardness", "240 to 290 HBW, 3 readings", "EN ISO 6506-1"]]
    story = [
        Paragraph("EXAMPLE PUMP WORKS", T), Paragraph("Fictitious sample document for demonstration", S), Spacer(1, 5 * mm),
        Paragraph("PURCHASE ORDER", H),
        table([["Order no.", "4500-88231", "Date", "2026-02-03"], ["Supplier", "Example Steel Forge", "Project", "P-1203"],
               ["Buyer", "Purchasing department", "Delivery", "Week 16 / 2026"]],
              [28 * mm, 59 * mm, 28 * mm, 59 * mm], head_rows=0),
        Spacer(1, 4 * mm),
        table([["Item", "Qty.", "Description"],
               ["10", "2 pcs", Paragraph("Forged round bar, diameter 180 mm x 2400 mm, for pump shaft.<br/>"
                                         "Material 42CrMo4 (1.7225), quenched and tempered (+QT), according to "
                                         "EN 10083-3 and material data sheet MDS-114 Rev. 2 (attached).", N)]],
              [14 * mm, 18 * mm, 142 * mm]),
        Paragraph("Technical requirements for item 10", H),
        Paragraph("1. Chemical composition: heat analysis and product analysis, limits according to MDS-114.", N),
        Paragraph("2. Mechanical properties according to MDS-114. One tensile test, one set of three impact specimens "
                  "and three hardness readings per heat and heat treatment batch.", N),
        Paragraph("3. Heat treatment: quenched and tempered. Tempering temperature min. 580 °C. Temperatures and "
                  "holding times to be stated in the certificate.", N),
        Paragraph("4. Forging reduction ratio min. 4:1.", N),
        Paragraph("5. Ultrasonic testing of each bar, 100 % of the volume, according to EN 10228-3, quality class 3.", N),
        Paragraph("6. Visual and dimensional inspection of each bar. Tolerances according to EN 10250-1.", N),
        Paragraph("7. Marking: heat number, order number and material grade hard-stamped on one end face.", N),
        Paragraph("8. Documentation: inspection certificate EN 10204 type 3.1. The certificate must state the "
                  "order number and item, the heat number and all results listed above.", N),
        PageBreak(),
        Paragraph("EXAMPLE PUMP WORKS", T), Paragraph("Fictitious sample document for demonstration", S), Spacer(1, 5 * mm),
        Paragraph("MATERIAL DATA SHEET MDS-114 Rev. 2", H),
        Paragraph("Forged bars for pump shafts, steel 42CrMo4 (1.7225) +QT, diameter above 160 mm up to 250 mm. "
                  "The limits of this data sheet apply in addition to EN 10083-3. Where they differ, this data sheet governs.", N),
        Paragraph("1 Chemical composition (heat analysis), mass %", H),
        table(limits, [20 * mm] + [13 * mm] * 10 + [24 * mm], extra=[("ALIGN", (1, 0), (-1, -1), "CENTER"),
                                                                    ("FONTNAME", (0, 1), (0, -1), "Helvetica-Bold")]),
        Paragraph("Product analysis: permissible deviations from the limits above according to EN 10083-3.", S),
        Paragraph("2 Mechanical properties in the quenched and tempered condition", H),
        table(mech, [42 * mm, 74 * mm, 58 * mm]),
        Paragraph("Specimens are taken at 12.5 mm below the surface, in the longitudinal direction.", S),
        Paragraph("3 Other requirements", H),
        Paragraph("Steel making: electric arc furnace, vacuum degassed. Grain size 5 or finer according to EN ISO 643.", N),
    ]
    f = footer("Example Pump Works  |  PO 4500-88231")
    doc.build(story, onFirstPage=f, onLaterPages=f)


CERT_A = dict(
    number="26-04417", date="2026-04-09", po="4500-88213 / item 10", heat="381742", comma=False,
    chem=["0.42", "0.27", "0.78", "0.023", "0.008", "1.08", "0.21", "0.14", "0.17", "0.024", "1.4"],
    product=None,
    tensile=["612", "824", "15.5", "58"], impact_temp="+20", impact=["48", "52", "44", "48"],
    hardness=["262", "268", "265"],
    ht="Quenched: 860 °C / 5 h / oil.  Tempered: 560 °C / 6 h / air.", ratio="4.6 : 1", grain="7",
    ut="Ultrasonic testing of each bar, 100 % of the volume, according to EN 10228-3, quality class 2: "
       "no recordable indications.",
)
CERT_B = dict(
    number="26-04502", date="2026-04-21", po="4500-88231 / item 10", heat="381755", comma=True,
    chem=["0.41", "0.25", "0.74", "0.020", "0.006", "1.05", "0.19", "0.12", "0.15", "0.027", "1.2"],
    product=["0.42", "0.26", "0.75", "0.019", "0.006", "1.06", "0.19", "0.12", "0.15", "0.026", "–"],
    tensile=["588", "900", "16.0", "61"], impact_temp="-20", impact=["41", "38", "45", "41"],
    hardness=["271", "266", "274"],
    ht="Quenched: 860 °C / 5 h / oil.  Tempered: 600 °C / 6 h / air.", ratio="4.6 : 1", grain="7",
    ut="Ultrasonic testing of each bar, 100 % of the volume, according to EN 10228-3, quality class 3: "
       "no recordable indications.",
)


def build_cert(path, c):
    num = (lambda v: v.replace(".", ",")) if c["comma"] else (lambda v: v)
    doc = SimpleDocTemplate(str(path), pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm,
                            bottomMargin=16 * mm, title="Inspection certificate (fictitious sample)")
    elements = ["C", "Si", "Mn", "P", "S", "Cr", "Mo", "Ni", "Cu", "Al", "H ppm"]
    chem = [["", ] + elements, ["Heat"] + [num(v) for v in c["chem"]]]
    if c["product"]:
        chem.append(["Product"] + [num(v) for v in c["product"]])
    story = [
        Paragraph("EXAMPLE STEEL FORGE", T), Paragraph("Fictitious sample document for demonstration", S), Spacer(1, 4 * mm),
        Paragraph("INSPECTION CERTIFICATE EN 10204 – 3.1", H),
        table([["Certificate no.", c["number"], "Date", c["date"]],
               ["Customer", "Example Pump Works", "Customer order", c["po"]],
               ["Product", "Forged round bar", "Dimensions", "Ø 180 mm x 2400 mm"],
               ["Material", "42CrMo4 (1.7225) +QT", "Quantity", "2 pcs"],
               ["Specification", "EN 10083-3, MDS-114 Rev. 2", "Heat no.", c["heat"]],
               ["Steel making", "Electric arc furnace, vacuum degassed", "Bar nos.", c["heat"] + "-1, -2"]],
              [28 * mm, 62 * mm, 28 * mm, 56 * mm], head_rows=0,
              extra=[("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"), ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold")]),
        Paragraph("Chemical composition, mass %", H),
        table(chem, [20 * mm] + [14 * mm] * 11, extra=[("ALIGN", (1, 0), (-1, -1), "CENTER")]),
        Paragraph("Heat treatment", H), Paragraph(c["ht"] + f"  Forging reduction ratio: {c['ratio']}.", N),
        Paragraph("Mechanical tests (specimens longitudinal, 12.5 mm below surface)", H),
        table([["Tensile test EN ISO 6892-1, 20 °C", "Rp0.2 MPa", "Rm MPa", "A %", "Z %"],
               ["Specimen T1"] + [num(v) for v in c["tensile"]]],
              [70 * mm, 26 * mm, 26 * mm, 26 * mm, 26 * mm], extra=[("ALIGN", (1, 0), (-1, -1), "CENTER")]),
        Spacer(1, 2.5 * mm),
        table([[f"Impact test EN ISO 148-1, KV, {c['impact_temp']} °C", "1 J", "2 J", "3 J", "Average J"],
               ["Specimens K1 to K3"] + c["impact"]],
              [70 * mm, 26 * mm, 26 * mm, 26 * mm, 26 * mm], extra=[("ALIGN", (1, 0), (-1, -1), "CENTER")]),
        Spacer(1, 2.5 * mm),
        table([["Hardness EN ISO 6506-1, HBW 10/3000", "1", "2", "3", ""], ["Bar end face"] + c["hardness"] + [""]],
              [70 * mm, 26 * mm, 26 * mm, 26 * mm, 26 * mm], extra=[("ALIGN", (1, 0), (-1, -1), "CENTER")]),
        Paragraph(f"Grain size EN ISO 643: {c['grain']}.", N),
        PageBreak(),
        Paragraph("EXAMPLE STEEL FORGE", T),
        Paragraph(f"Inspection certificate {c['number']}, continued. Heat no. {c['heat']}.", S), Spacer(1, 4 * mm),
        Paragraph("Non-destructive testing", H), Paragraph(c["ut"], N),
        Paragraph("Visual and dimensional inspection", H),
        Paragraph("Each bar visually inspected, surface free of harmful defects. Dimensions within the tolerances "
                  "of EN 10250-1.", N),
        Paragraph("Marking", H),
        Paragraph("Heat number, order number and material grade hard-stamped on one end face of each bar.", N),
        Paragraph("Declaration", H),
        Paragraph("We hereby certify that the products described above have been manufactured, tested and inspected "
                  "in accordance with the requirements of the order and have been found to comply. "
                  "This certificate was issued electronically and is valid without signature.", N),
        Spacer(1, 12 * mm),
        table([["Authorized inspection representative", "Department", "Signature"],
               ["M. Sample", "Quality department\n(independent of manufacturing)", "\n\n"]],
              [62 * mm, 62 * mm, 50 * mm]),
    ]
    f = footer(f"Example Steel Forge  |  Inspection certificate {c['number']}")
    doc.build(story, onFirstPage=f, onLaterPages=f)


def build_scan(digital, path, dpi=140):
    random.seed(11)
    rng = np.random.default_rng(11)
    hand = ImageFont.truetype("/System/Library/Fonts/Supplemental/Bradley Hand Bold.ttf", int(dpi / 3.2))
    stamp_font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", int(dpi / 6.5))
    z = dpi / 72
    pages = []
    for page in pymupdf.open(digital):
        img = Image.open(io.BytesIO(page.get_pixmap(dpi=dpi).tobytes("png"))).convert("RGB")
        sig = page.search_for("Signature")
        if sig:
            x, y = sig[0].x0 * z, sig[0].y1 * z
            ImageDraw.Draw(img).text((x + 4, y + 12), "M. Sample", font=hand, fill=(25, 40, 150))
            stamp = Image.new("RGBA", (int(dpi * 1.9), int(dpi * 0.75)), (0, 0, 0, 0))
            sd = ImageDraw.Draw(stamp)
            blue = (30, 50, 160, 140)
            sd.rectangle([3, 3, stamp.width - 4, stamp.height - 4], outline=blue, width=3)
            sd.text((12, 8), "EXAMPLE STEEL FORGE", font=stamp_font, fill=blue)
            sd.text((12, 8 + dpi / 4.6), "QUALITY CONTROL", font=stamp_font, fill=blue)
            sd.text((12, 8 + 2 * dpi / 4.6), "09 APR 2026", font=stamp_font, fill=blue)
            stamp = stamp.rotate(-7, expand=True, resample=Image.BICUBIC)
            img.paste(stamp, (int(x - dpi * 2.3), int(y + 2)), stamp)
        img = img.rotate(random.uniform(-0.7, 0.7), resample=Image.BICUBIC, fillcolor=(255, 255, 255))
        gray = np.asarray(img.convert("L"), dtype=np.float32)
        mix = 0.55 * np.asarray(img, dtype=np.float32) + 0.45 * gray[..., None]
        mix = mix * 0.93 + 12 + rng.normal(0, 7, mix.shape[:2])[..., None]
        out = Image.fromarray(np.clip(mix, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6))
        buf = io.BytesIO()
        out.save(buf, "JPEG", quality=55)
        pages.append(Image.open(io.BytesIO(buf.getvalue())))
    pages[0].save(path, "PDF", save_all=True, append_images=pages[1:], resolution=dpi)


EXPECTED = """# Expected findings

What a correct check of the sample certificates against `purchase-order.pdf` has to report.

## certificate-A.pdf and certificate-A-scanned.pdf

Six deviations:

1. **Phosphorus** 0.023 %, limit max. 0.020 % (MDS-114).
2. **Product analysis** required by the order (requirement 1), not stated in the certificate.
3. **Impact test temperature** +20 °C, required -20 °C. The energy values themselves would pass.
4. **Tempering temperature** 560 °C, required min. 580 °C.
5. **Ultrasonic testing** to quality class 2, required quality class 3.
6. **Order number** on the certificate is 4500-88213, the order is 4500-88231 (two digits swapped).

Everything else complies: the other ten elements, tensile test, hardness, reduction ratio, grain size,
dimensions, quantity, marking, certificate type, declaration and inspection representative.

## certificate-B.pdf

No deviations. Two values sit exactly on a limit and must not be reported as deviations:
phosphorus 0.020 % (max. 0.020 %) and tensile strength 900 MPa (750 to 900 MPa).
The certificate uses a decimal comma. Hydrogen is reported for the heat only; the dash in the
product analysis row is not a finding.

## Not checkable from the supplied documents

The permissible deviations for the product analysis are only referenced (EN 10083-3), not given.
A correct check says so instead of inventing limits.
"""

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    build_order(OUT / "purchase-order.pdf")
    build_cert(OUT / "certificate-A.pdf", CERT_A)
    build_cert(OUT / "certificate-B.pdf", CERT_B)
    build_scan(OUT / "certificate-A.pdf", OUT / "certificate-A-scanned.pdf")
    (OUT / "expected-findings.md").write_text(EXPECTED)
    for f in sorted(OUT.glob("*.pdf")):
        print(f.name, len(pymupdf.open(f)), "pages")

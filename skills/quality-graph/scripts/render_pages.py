"""Render the pages of a PDF (certificate, report, weld map) for reading.

    python render_pages.py <file.pdf> <outdir> [--pages 2-9] [--rotate 90]

Writes per page straight into <outdir> (for example qg_work/pages/F02):
    page_003.png        overview, long edge 1568 px, with a height scale (0.00 to 1.00)
                        in red on the left edge for crop.py
    page_003_full.png   full resolution, source for crop.py
    page_003.txt        text layer, if the PDF has one
and <outdir>/manifest.json with the page type and warnings.
"""
import argparse
import io
import json
from pathlib import Path

import pymupdf
from PIL import Image, ImageDraw, ImageOps

OVERVIEW_EDGE = 1568
FULL_WIDTH = 3000
DIGITAL_DPI = 250
LOW_RES_DPI = 150


def parse_pages(spec, count):
    if not spec:
        return list(range(1, count + 1))
    pages = []
    for part in spec.split(","):
        a, _, b = part.partition("-")
        pages += range(int(a), int(b or a) + 1)
    return [p for p in pages if 1 <= p <= count]


def classify(page):
    text = page.get_text().strip()
    area = abs(page.rect)
    covered = 0
    for img in page.get_images(full=True):
        for rect in page.get_image_rects(img[0]):
            covered = max(covered, abs(rect & page.rect) / area)
    if covered > 0.7:
        return ("scanned_with_text" if len(text) > 50 else "scanned"), text
    return "digital", text


def scan_dpi(page):
    best = 0
    for img in page.get_images(full=True):
        for rect in page.get_image_rects(img[0]):
            if rect.width > 0:
                best = max(best, img[2] / (rect.width / 72))
    return best


def render(page, kind, rotate):
    warnings = []
    if kind == "digital":
        pix = page.get_pixmap(dpi=DIGITAL_DPI)
        img = Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGB")
    else:
        dpi = scan_dpi(page) or 150
        pix = page.get_pixmap(dpi=int(min(dpi, 400)))
        img = Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGB")
        if dpi < LOW_RES_DPI:
            warnings.append(f"low-resolution scan ({dpi:.0f} dpi, enlarged for reading): small text may be misread")
        img = ImageOps.autocontrast(img, cutoff=1)
        factor = min(2.5, FULL_WIDTH / max(img.size))
        if factor > 1.05:
            img = img.resize((round(img.width * factor), round(img.height * factor)), Image.LANCZOS)
    if rotate:
        img = img.rotate(-rotate, expand=True)
    return img, warnings


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf")
    ap.add_argument("outdir")
    ap.add_argument("--pages")
    ap.add_argument("--rotate", type=int, default=0, choices=[0, 90, 180, 270],
                    help="clockwise rotation, if the pages are stored sideways")
    args = ap.parse_args()

    doc = pymupdf.open(args.pdf)
    out = Path(args.outdir)
    out.mkdir(parents=True, exist_ok=True)
    manifest = {"source_file": Path(args.pdf).name, "page_count": len(doc), "pages": []}
    for number in parse_pages(args.pages, len(doc)):
        page = doc[number - 1]
        kind, text = classify(page)
        img, warnings = render(page, kind, args.rotate)
        stem = f"page_{number:03d}"
        img.save(out / f"{stem}_full.png")
        overview = img.copy()
        overview.thumbnail((OVERVIEW_EDGE, OVERVIEW_EDGE), Image.LANCZOS)
        draw = ImageDraw.Draw(overview)
        for i in range(1, 20):
            y = round(overview.height * i / 20)
            draw.line([(0, y), (14, y)], fill=(210, 0, 0), width=2)
            draw.text((17, y - 6), f"{i / 20:.2f}", fill=(210, 0, 0))
        overview.save(out / f"{stem}.png")
        if text:
            (out / f"{stem}.txt").write_text(text)
        manifest["pages"].append({
            "page": number, "type": kind, "has_text_layer": bool(text),
            "text_layer_trusted": kind == "digital", "width": img.width, "height": img.height,
            "warnings": warnings,
        })
        print(f"page {number}: {kind}, {img.width}x{img.height}" + "".join(f"  WARNING {w}" for w in warnings))
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()

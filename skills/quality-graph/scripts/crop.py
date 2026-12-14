"""Enlarge one region of a page for a closer look at a table or a doubtful value.

    python crop.py <outdir> <page> <x0> <y0> <x1> <y1> [--header TOP BOTTOM] [--split N]

<outdir> is the folder render_pages.py wrote. Coordinates are fractions of the page (0 0 = top left,
1 1 = bottom right); the red scale on the overview gives the heights. With --header the same x-range of
a header row is pasted on top, so the column of each cell stays visible. With --split the box is cut
into N bands of equal height, each with the header on top: one image per band, so a long table is read
in a few images instead of one per row. Writes page_NNN_crop_<box>[_<band>].png next to the pages.
"""
import argparse
from pathlib import Path

from PIL import Image

TARGET_EDGE = 1568


def enlarge(img, box, header):
    w, h = img.size
    x0, y0, x1, y1 = box
    region = img.crop((round(x0 * w), round(y0 * h), round(x1 * w), round(y1 * h)))
    if header:
        head = img.crop((round(x0 * w), round(header[0] * h), round(x1 * w), round(header[1] * h)))
        both = Image.new("RGB", (region.width, head.height + 6 + region.height), (200, 0, 0))
        both.paste(head, (0, 0))
        both.paste(region, (0, head.height + 6))
        region = both
    factor = min(4.0, TARGET_EDGE / max(region.size))
    return region.resize((round(region.width * factor), round(region.height * factor)), Image.LANCZOS)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("outdir")
    ap.add_argument("page", type=int)
    ap.add_argument("box", type=float, nargs=4, metavar=("X0", "Y0", "X1", "Y1"))
    ap.add_argument("--header", type=float, nargs=2, metavar=("TOP", "BOTTOM"))
    ap.add_argument("--split", type=int, default=1)
    args = ap.parse_args()

    pages = Path(args.outdir)
    stem = f"page_{args.page:03d}"
    img = Image.open(pages / f"{stem}_full.png")
    x0, y0, x1, y1 = args.box
    name = f"{stem}_crop_" + "_".join(f"{round(v * 1000):03d}" for v in args.box)
    n = max(1, args.split)
    step = (y1 - y0) / n
    for i in range(n):
        band = (x0, y0 + i * step - (0.005 if i else 0), x1, y0 + (i + 1) * step)
        out = pages / (f"{name}_{i + 1}.png" if n > 1 else f"{name}.png")
        enlarge(img, band, args.header).save(out)
        print(out)


if __name__ == "__main__":
    main()

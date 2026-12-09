"""Enlarge one region of a page for a closer look at a table or a doubtful value.

    python crop.py <workdir> <page> <x0> <y0> <x1> <y1> [--header TOP BOTTOM]

Coordinates are fractions of the page (0 0 = top left, 1 1 = bottom right).
With --header the same x-range of a header row is pasted on top, so
the column of each cell stays visible. Writes pages/page_NNN_crop_<box>.png,
so several crops of one page can be kept side by side.
"""
import argparse
from pathlib import Path

from PIL import Image

TARGET_EDGE = 1568


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("workdir")
    ap.add_argument("page", type=int)
    ap.add_argument("box", type=float, nargs=4, metavar=("X0", "Y0", "X1", "Y1"))
    ap.add_argument("--header", type=float, nargs=2, metavar=("TOP", "BOTTOM"))
    args = ap.parse_args()

    pages = Path(args.workdir) / "pages"
    stem = f"page_{args.page:03d}"
    img = Image.open(pages / f"{stem}_full.png")
    w, h = img.size
    x0, y0, x1, y1 = args.box
    region = img.crop((round(x0 * w), round(y0 * h), round(x1 * w), round(y1 * h)))
    if args.header:
        head = img.crop((round(x0 * w), round(args.header[0] * h), round(x1 * w), round(args.header[1] * h)))
        both = Image.new("RGB", (region.width, head.height + 6 + region.height), (200, 0, 0))
        both.paste(head, (0, 0))
        both.paste(region, (0, head.height + 6))
        region = both
    factor = min(4.0, TARGET_EDGE / max(region.size))
    region = region.resize((round(region.width * factor), round(region.height * factor)), Image.LANCZOS)
    name = pages / (f"{stem}_crop_" + "_".join(f"{round(v * 1000):03d}" for v in args.box) + ".png")
    region.save(name)
    print(name)


if __name__ == "__main__":
    main()

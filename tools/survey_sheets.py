"""Pack the unique renders of `nitro.py render` into numbered contact sheets for a graphics-text review.

  python -X utf8 tools/survey_sheets.py [--src work/gfx/survey] [--out work/gfx/sheets] [--size 1536]

Each render is cropped to its opaque pixels and drawn 1:1 (halved only when wider or taller than the sheet) with
its number in yellow above it. sheets.tsv lists: sheet, number, png, crop box (x y w h).
"""
import argparse
from pathlib import Path

from PIL import Image, ImageDraw

REPO = Path(__file__).resolve().parent.parent


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", type=Path, default=REPO / "work/gfx/survey")
    ap.add_argument("--out", type=Path, default=REPO / "work/gfx/sheets")
    ap.add_argument("--size", type=int, default=1536)
    ap.add_argument("--only", type=Path, help="file with the png names to pack, one per line")
    ap.add_argument("--first", type=int, default=0, help="number of the first picture (sheets start at first // 100)")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    size, label = a.size, 11
    rows = [line.split("\t") for line in (a.src / "index.tsv").read_text(encoding="utf-8").splitlines()[1:]]
    names = [r[0] for r in rows if r[5] == ""]
    if a.only:
        only = set(a.only.read_text(encoding="utf-8").split("\n"))
        names = [n for n in names if n in only]
    listing, sheet, draw, n_sheet = [], None, None, a.first // 100 - 1
    x = y = shelf = 0

    def new_sheet():
        nonlocal sheet, draw, n_sheet, x, y, shelf
        if sheet:
            sheet.save(a.out / f"s{n_sheet:03d}.png")
        n_sheet += 1
        sheet = Image.new("RGB", (size, size), (70, 80, 110))
        draw = ImageDraw.Draw(sheet)
        x = y = shelf = 0

    new_sheet()
    for i, name in enumerate(names, a.first):
        im = Image.open(a.src / name).convert("RGBA")
        box = im.getchannel("A").getbbox()
        im = im.crop(box)
        while im.width > size or im.height > size - label:
            im = im.resize((max(im.width // 2, 1), max(im.height // 2, 1)))
        cell_w = max(im.width, 26) + 4
        if x + cell_w > size:
            x, y, shelf = 0, y + shelf, 0
        if y + label + im.height > size:
            new_sheet()
        draw.text((x + 1, y), str(i), fill=(255, 255, 0))
        sheet.paste(im, (x, y + label), im)
        listing.append(f"{n_sheet}\t{i}\t{name}\t{box[0]} {box[1]} {box[2] - box[0]} {box[3] - box[1]}")
        x, shelf = x + cell_w, max(shelf, label + im.height + 3)
    sheet.save(a.out / f"s{n_sheet:03d}.png")
    (a.out / "sheets.tsv").write_text("sheet\tnum\tpng\tbox\n" + "\n".join(listing) + "\n", encoding="utf-8",
                                      newline="\n")
    print(f"{len(names)} renders on {n_sheet + 1 - a.first // 100} sheets -> {a.out}")


if __name__ == "__main__":
    main()

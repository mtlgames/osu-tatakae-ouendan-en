"""English lettering: draws the lines of gfx/letters/*.tsv into the pictures they name.

  python -X utf8 tools/letter.py [ID..]     PNGs of the result (all rows, or these) in work/gfx/en/
  tools/build.py inserts the same pictures, after gfx/en/ (hand-drawn PNGs, see insert.py).

One operation per line, top to bottom: `id  op  where  style  text`. id as in script/graphics.tsv; every copy of the row is
drawn alike. Places are x,y,w,h in the PNG that `gfx.py extract` writes.
  clear  rect                 paint over with the colour found most often on the rectangle's own edge
  rows   rect                 the same line by line with the line's leftmost colour, for stripes and gradients
  fill   rect  #rrggbb       paint a box; `#rrggbb/#rrggbb` = with a 1 pixel frame of the second colour; `-` = transparent
  text   rect  style  text    centred in the rectangle; `\\n` breaks the line, otherwise it wraps at spaces. A line that is
                              wider or a block that is higher than the rectangle is an error.
  cell   n,x,y,w,h,px,py      sprites only: cell n gets a box of w x h at x,y from its centre, drawn at px,py of the picture
                              (use a place outside the original picture: the canvas grows). The cell's old sprites go.
Style: name[:size][:colour][:outline colour][:l or r], e.g. `bubble:12`, `sfx:20:#ffe000:#c00000`, `bubble:11:#000000::l`.
"""
import argparse
import collections
import sys
from typing import NamedTuple

import numpy as np
from PIL import Image, ImageColor, ImageDraw, ImageFont

import gfx
import insert
import nitro
from gfx import REPO, DoesNotFit

LETTERS = REPO / "gfx/letters"
OUT = REPO / "work/gfx/en"


class Style(NamedTuple):
    font: str
    size: int
    leading: float  # line distance / size


STYLES = {
    "bubble": Style("Boogaloo-Regular.ttf", 13, 1.0),
    "narrow": Style("MouseMemoirs-Regular.ttf", 15, 0.95),  # columns under about 45 pixels
    "sfx": Style("Bangers-Regular.ttf", 22, 0.95),  # below 18 pixels it fills in: use bubble
}


class Op(NamedTuple):
    id: str
    op: str
    where: tuple
    style: str
    text: str
    line: str  # file:line, for messages


def operations():
    """{id: [Op]}"""
    out = collections.defaultdict(list)
    ids = {r[0] for r in gfx.table(gfx.ROWS)}
    for path in sorted(LETTERS.glob("*.tsv")):
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines()[1:], 2):
            where = f"{path.name}:{n}"
            cols = line.split("\t")
            if len(cols) != 5 or cols[0] not in ids or cols[1] not in ("clear", "rows", "fill", "text", "cell"):
                sys.exit(f"{where}: not `id  op  where  style  text` with an id of script/graphics.tsv")
            out[cols[0]].append(Op(cols[0], cols[1], tuple(int(v) for v in cols[2].split(",")), cols[3], cols[4], where))
    return out


def _wrap(text, font, width):
    out = []
    for part in text.split("\\n"):
        line = ""
        for word in part.split(" "):
            longer = f"{line} {word}".strip()
            if line and font.getlength(longer) > width:
                out.append(line)
                line = word
            else:
                line = longer
        out.append(line)
    return out


def _text(im, op):
    name, *more = op.style.split(":")
    size, colour, outline, side = (more + [""] * 4)[:4]
    style = STYLES[name]
    size = int(size or style.size)
    font = ImageFont.truetype(str(REPO / "fonts" / style.font), size)
    x, y, w, h = op.where
    edge = 1 if outline else 0
    lines = _wrap(op.text, font, w - 2 * edge)
    step = round(size * style.leading)
    top = font.getbbox("H")
    height = step * (len(lines) - 1) + top[3] - top[1] + 2 * edge
    wide = max(font.getlength(t) for t in lines) + 2 * edge
    if wide > w or height > h:
        raise DoesNotFit(f"{op.line}: the text is {wide:.0f}x{height}, its box {w}x{h}: {' / '.join(lines)}")
    draw = ImageDraw.Draw(im)
    y0 = y + (h - height) // 2 - top[1] + edge
    for i, t in enumerate(lines):
        room = w - font.getlength(t)
        x0 = x + (edge if side == "l" else room - edge if side == "r" else room / 2)
        draw.text((round(x0), y0 + i * step), t, font=font, fill=colour or "#000000", stroke_width=edge,
                  stroke_fill=outline or None)


def _edge_colour(im, rect):
    a = np.array(im)[rect[1]:rect[1] + rect[3], rect[0]:rect[0] + rect[2]]
    ring = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])
    colours, count = np.unique(ring, axis=0, return_counts=True)
    return tuple(int(v) for v in colours[count.argmax()])


def letter(pic, ops):
    """The picture with the operations done: what insert() takes."""
    px, colours = gfx.decode(pic)
    before = colours[px]
    im = Image.fromarray(before, "RGBA")
    boxes = []
    w, h = im.size
    for op in ops:
        if op.op == "cell":
            boxes.append(op.where)
            w, h = max(w, op.where[5] + op.where[3]), max(h, op.where[6] + op.where[4])
    if boxes and pic.kind != "cells":
        raise DoesNotFit(f"{pic.id}: `cell` is for sprites")
    w, h = -(-w // 8) * 8, -(-h // 8) * 8
    big = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    big.paste(im)
    im = big
    for op in ops:
        if op.op == "text":
            layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
            _text(layer, op)
            im.alpha_composite(layer)
        elif op.op != "cell":
            x, y, bw, bh = op.where
            if op.op == "rows":
                for y1 in range(y, y + bh):
                    ImageDraw.Draw(im).line((x, y1, x + bw - 1, y1), fill=im.getpixel((x, y1)))
                continue
            fill, _, frame = op.style.partition("/")
            colour = _edge_colour(im, op.where) if op.op == "clear" else (0, 0, 0, 0) if fill == "-" else ImageColor.getrgb(fill)
            ImageDraw.Draw(im).rectangle((x, y, x + bw - 1, y + bh - 1), fill=colour, outline=frame or None)
    after = np.array(im)
    if pic.kind == "tex":
        return _snap_texture(pic, px, colours, before, after)
    bpp = gfx.read_tiles(gfx.read(pic.tiles)).bpp
    out = np.zeros(after.shape[:2], np.uint8)
    out[:px.shape[0], :px.shape[1]] = px
    old = np.zeros_like(after)
    old[:before.shape[0], :before.shape[1]] = before
    changed = (old != after).any(-1)
    rows = np.unique(px[(px & 15) != 0] >> 4).tolist() if bpp == 4 else [0]
    n = 16 if bpp == 4 else 256
    # sprites have one palette row each, screens one per tile
    areas = [(x, y, 8, 8) for y in range(0, h, 8) for x in range(0, w, 8)]
    if pic.kind == "cells":
        cells = gfx.read_cells(gfx.read(pic.map))
        areas = [(x, y, *cells[c][k].box[2:]) for (c, k), (x, y) in insert._spots(cells)[0].items()]
        areas += [(b[5], b[6], b[3], b[4]) for b in boxes]
    for x, y, aw, ah in areas:
        at = np.s_[y:y + ah, x:x + aw]
        if not changed[at].any():
            continue
        t = after[at].astype(int)
        on = t[..., 3] >= 128
        best = None
        for r in rows:
            d = np.abs(t[..., None, :3] - colours[r * n + 1:(r + 1) * n, :3].astype(int)).sum(-1)
            total = np.where(on, d.min(-1), 0).sum()
            if best is None or total < best[0]:
                best = total, np.where(on, d.argmin(-1) + 1 + r * n, 0)
        out[at] = best[1]
        changed[at] = False
    if changed.any():
        y, x = np.argwhere(changed)[0]
        raise DoesNotFit(f"{ops[0].line}: draws at {x},{y}, where the picture has no sprite")
    return insert.Boxes(out, boxes) if boxes else out


def _snap_texture(pic, px, colours, before, after):
    if nitro.textures()[pic.tiles.removeprefix("3d/").removesuffix(".ntft_")][0] == 5:
        raise DoesNotFit(f"{pic.id}: compressed texture, not supported yet")
    changed = (before != after).any(-1)
    want = after[changed].astype(int)
    have = colours[np.unique(px)].astype(int)  # only values the picture uses: others can be past the palette's end
    d = np.abs(want[:, None] - have[None]).sum(-1) + 2 * np.abs(want[:, None, 3] - have[None, :, 3])
    out = px.copy()
    out[changed] = np.unique(px)[d.argmin(-1)]
    return out


def edits(ids=None):
    """{(kind, map, tiles): picture} for insert(), and what went wrong."""
    ops = operations()
    out, bad = {}, []
    for pic in gfx.pictures():
        if pic.id in ops and (not ids or pic.id in ids):
            try:
                out[pic.kind, pic.map, pic.tiles] = letter(pic, ops[pic.id])
            except DoesNotFit as e:
                bad.append(f"{pic.png}: {e}")
    return out, bad


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ids", nargs="*")
    a = ap.parse_args()
    done, bad = edits(set(a.ids))
    for pic in gfx.pictures():
        new = done.get((pic.kind, pic.map, pic.tiles))
        if new is not None:
            path = OUT / pic.png
            path.parent.mkdir(parents=True, exist_ok=True)
            gfx.save_png(path, new.px if isinstance(new, insert.Boxes) else new, gfx.decode(pic)[1])
    print(f"{len(done)} pictures -> {OUT.relative_to(REPO).as_posix()}")
    print("\n".join(bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

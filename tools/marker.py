"""Marker build: every picture of the script shows its own number, so a screenshot tells which picture is where.

  python -X utf8 tools/marker.py build [--out build/marker.nds]   build it (needs `tools/nitro.py unpack` once)
  python -X utf8 tools/marker.py read SHOT.png..                  the pictures a screenshot shows

Each tile with ink becomes half of a 16x8 block of four hex digits in a 3x5 font, two colours. A block holds 11 bits and a
check digit: blocks alternate between the picture's number (first digit 0-7) and the block's own number in the picture
(8-F). So a screenshot gives, per picture, which part of it is on screen and where. Nearly every tile is then different from
the others: the build also proves that a redraw may use as many tiles as this one.

Numbers: the lines of script/pictures.tsv, from 1; pictures that are the same map and tiles share the first one's.
"""
import argparse
import collections
import sys
from pathlib import Path

import numpy as np
from PIL import Image

import gfx
import insert
import nitro
from gfx import REPO, SRC, DoesNotFit

GLYPHS = """
### .#. ### ### #.# ### ### ### ### ### .#. ##. ### ##. ### ###
#.# ##. ..# ..# #.# #.. #.. ..# #.# #.# #.# #.# #.. #.# #.. #..
#.# .#. ### .## ### ### ### .#. ### ### ### ##. #.. #.# ##. ##.
#.# .#. #.. ..# ..# ..# #.# .#. #.# ..# #.# #.# #.. #.# #.. #..
### ### ### ### ..# ### ### .#. ### ### #.# ##. ### ##. ### #..
""".strip().splitlines()
FONT = np.array([[[c == "#" for c in line.split(" ")[d]] for line in GLYPHS] for d in range(16)])  # (16, 5, 3)


def block(value, tag):
    """The 8x16 picture (bool) of an 11-bit value; tag 0 = picture number, 1 = block number."""
    digits = [tag * 8 + (value ^ value >> 4 ^ value >> 8) % 8, value >> 8, value >> 4 & 15, value & 15]
    out = np.zeros((8, 16), bool)
    for i, d in enumerate(digits):
        out[1:6, 1 + 4 * i:4 + 4 * i] = FONT[d]
    out[7, 1:4] = True  # a bar under the first digit: without it a block read 4 pixels off also looks valid
    return out


def _colours(px, tiles_bpp, rgba, row):
    """(paper, ink) colour numbers of a palette row: the two used ones that differ most."""
    if tiles_bpp == 4:
        cand = np.arange(row * 16 + 1, row * 16 + 16)
    else:
        cand = np.unique(px)
        cand = cand[cand != 0]
        if len(cand) < 2:
            cand = np.arange(1, 256)
    c = rgba[cand, :3].astype(int)
    light = c @ [3, 6, 1]
    return int(cand[light.argmax()]), int(cand[light.argmin()])


def mark(pic, number, positions=True):
    """The picture `pic` with its ink replaced by marker blocks."""
    px, rgba = gfx.decode(pic)
    out = px.copy()
    h, w = px.shape
    if pic.kind == "tex":
        fmt = nitro.textures()[pic.tiles.removeprefix("3d/").removesuffix(".ntft_")][0]
        if fmt == 5:
            two = {None: (0, 1)}
        else:
            used = np.unique(px)
            solid = used[rgba[used, 3] >= rgba[used, 3].max()]
            light = rgba[solid, :3].astype(int) @ [3, 6, 1]
            two = {None: (int(solid[light.argmax()]), int(solid[light.argmin()]))}
        areas = [(x, y, 16, 8) for y in range(0, h - 7, 8) for x in range(0, w - 15, 16)]
        paint = _painter(px, out, lambda t: two[None], number, positions, whole=fmt == 5)
        for i, (x, y, _, _) in enumerate(areas):
            paint(i, x, y)
        return out
    tiles = gfx.read_tiles(gfx.read(pic.tiles))
    bpp = tiles.bpp
    pair = {}

    def two(t):
        if bpp == 4 and not (t & 15).any():
            return None
        row = int(t[t & 15 != 0][0] >> 4) if bpp == 4 else 0
        if row not in pair:
            pair[row] = _colours(px, bpp, rgba, row)
        return pair[row]
    paint = _painter(px, out, two, number, positions)
    if pic.kind == "screen":
        for i in range(w * h // 128):
            paint(i, i % (w // 16) * 16, i // (w // 16) * 8)
    else:
        cells = gfx.read_cells(gfx.read(pic.map))
        spots, _, _ = insert._spots(cells)
        i = 0
        for (c, k), (x, y) in sorted(spots.items()):
            _, _, ow, oh = cells[c][k].box
            for by in range(0, oh, 8):
                for bx in range(0, ow, 16):
                    paint(i, x + bx, y + by, min(ow, 16))
                    i += 1
    return out


def _painter(px, out, two, number, positions, whole=False):
    def paint(i, x, y, width=16):
        art = block(i % 2048, 1) if positions and (x // 16 + y // 8) % 2 else block(number, 0)
        for dx in range(0, width, 8):
            t = px[y:y + 8, x + dx:x + dx + 8]
            pair = two(t) if whole or t.any() else None
            if pair:
                paper, ink = pair
                out[y:y + 8, x + dx:x + dx + 8] = np.where(art[:, dx:dx + 8], ink, paper)
    return paint


def numbered():
    """{number: Picture} without repeats of the same map and tiles, {(map, tiles): number}"""
    pics, first = {}, {}
    for i, p in enumerate(gfx.pictures(), 1):
        if (p.map, p.tiles) not in first:
            first[p.map, p.tiles] = i
            pics[i] = p
    return pics, first


def _mark(job):
    return mark(*job)


def edits():
    """The marked pictures for insert(), and those that only fit without block numbers."""
    pics, _ = numbered()
    items = list(pics.items())
    marked = dict(zip(pics, gfx.for_all(_mark, [(p, n) for n, p in items])))
    todo = {(p.kind, p.map, p.tiles): marked[n] for n, p in items}
    number = {(p.kind, p.map, p.tiles): n for n, p in items}
    files, bad = insert.insert(todo)
    plain = []
    if bad:
        for key, why in bad:
            print(f"without block numbers: {number[key]} {key[1]}: {why}")
            plain.append(number[key])
        # a tile file goes in as a whole: mark all of its pictures plainly
        redo = {k for k in todo if k[2] in {b[0][2] for b in bad}}
        again, bad = insert.insert({k: mark(pics[number[k]], number[k], False) for k in redo})
        files.update(again)
    return files, bad, plain


# Reading ------------------------------------------------------------------------------------------------------------

_CODE = np.full(1 << 15, -1)
for _d in range(16):
    _CODE[int("".join("1" if b else "0" for b in FONT[_d].reshape(-1)), 2)] = _d


def read_blocks(rgb):
    """[(x, y, tag, value)] of all blocks in a picture of any size."""
    f = rgb[..., 0].astype(np.int32) << 16 | rgb[..., 1].astype(np.int32) << 8 | rgb[..., 2]
    h, w = f.shape
    H, W = h - 7, w - 15
    paper = f[:H, :W]

    def at(dy, dx):
        return f[dy:dy + H, dx:dx + W]
    ok = at(0, 3) == paper
    for dy, dx in [(0, c) for c in range(1, 16)] + [(r, c) for r in range(1, 6) for c in (0, 4, 8, 12)] + \
            [(6, c) for c in range(16)] + [(7, c) for c in range(16) if c not in (1, 2, 3)]:
        ok &= at(dy, dx) == paper
    ok &= (at(7, 1) != paper) & (at(7, 2) == at(7, 1)) & (at(7, 3) == at(7, 1))
    ys, xs = np.nonzero(ok)
    if not len(ys):
        return []
    out = []
    cells = np.stack([f[ys + 1 + r, xs + 1 + 4 * d + c] for d in range(4) for r in range(5) for c in range(3)], 1)
    ink = cells != f[ys, xs][:, None]
    codes = ink.reshape(-1, 4, 15) @ (1 << np.arange(14, -1, -1))
    digits = _CODE[codes]
    for i in np.flatnonzero((digits >= 0).all(1)):
        if set(cells[i][ink[i]].tolist()) != {int(f[ys[i] + 7, xs[i] + 1])}:
            continue
        a, b, c, d = digits[i].tolist()
        v = b << 8 | c << 4 | d
        if v < 2048 and a % 8 == (v ^ v >> 4 ^ v >> 8) % 8:
            out.append((int(xs[i]), int(ys[i]), a // 8, v))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("build")
    p.add_argument("--out", type=Path, default=REPO / "build/marker.nds")
    p = sub.add_parser("read")
    p.add_argument("shots", type=Path, nargs="+")
    a = ap.parse_args()
    if a.cmd == "read":
        pics, _ = numbered()
        for s in a.shots:
            found = collections.Counter(v for _, _, tag, v in read_blocks(np.array(Image.open(s).convert("RGB"))) if tag == 0)
            print(s.name, "; ".join(f"{n} {pics[n].id if n in pics else '?'} x{c}" for n, c in found.most_common()) or "-")
        return 0
    import build
    import ndsimage
    if not (SRC / "2d").is_dir():
        nitro.unpack(SRC.parent)
    files, bad, plain = edits()
    for (_, m, _), why in bad:
        print(f"LEFT OUT {m}: {why}")
    grow = sum(len(d) - len(gfx.read(n)) for n, d in files.items())
    image = ndsimage.rebuild(build.ROM.read_bytes(), {"data/" + n: d for n, d in files.items()}, align=4)
    a.out.parent.mkdir(exist_ok=True)
    a.out.write_bytes(image)
    print(f"{len(files)} files changed, {grow} bytes bigger unpacked, {len(plain)} without block numbers, {len(bad)} left "
          f"out -> {a.out}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

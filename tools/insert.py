"""Put redrawn pictures into the game's files: new tiles, new map entries, new sprites.

  python -X utf8 tools/insert.py list     write script/users.tsv again (needs `tools/nitro.py render` once)

Input: gfx/en/<id>.png, an indexed PNG like the ones `gfx.py extract` writes (same colour numbers, same size). Every copy
of the row gets it; a copy whose files number the colours differently needs its own, <id>@2.png. Most rows need no PNG:
tools/letter.py draws them from gfx/letters/*.tsv.

Screens: any tile may change. Tiles nothing uses any more are filled first, then new ones are added, as many as the layer
has room for (script/users.tsv). Pictures that share a tile file go in together, and what the other pictures of that file
show stays as it is.

Sprites: the same, for whole sprites. To move, resize or add sprites, put gfx/en/<id>.tsv beside the PNG: a heading, then one line
per box, front one first, `cell  x  y  w  h  px  py`: the box of w x h at (px, py) of the PNG goes to (x, y) from the cell's
centre. A cell named there is rebuilt from its boxes alone; the PNG may then have any size. Other cells stay.

Textures: same size, same format, the .ntfi_ of format 5 stays.

script/users.tsv: every map (or cell bank) that draws from a tile file of script/pictures.tsv.
  tiles  map  kind  room   room = tiles the file may hold (docs/re/graphics.md, Room)
"""
import argparse
import collections
import struct
import sys
from typing import NamedTuple

import numpy as np

import gfx
import model
import nitro
import omv
from gfx import REPO, SRC, DoesNotFit, Obj

USERS = REPO / "script/users.tsv"
EN = REPO / "gfx/en"
# A stage loads all of its pictures at once. Least free memory during play: 226 KB (stage 15, extra; tools/debug/memlog.lua).
STAGE_ROOM = 150_000
OBJ_REACH = 1024 # a sprite's tile number has 10 bits; it counts units of 32 or 64 bytes


class User(NamedTuple):
    tiles: str
    map: str
    kind: str
    room: int


def users():
    return [User(t, m, k, int(r)) for t, m, k, r in gfx.table(USERS)]


# Files --------------------------------------------------------------------------------------------------------------

def resize_tiles(data, px):
    """The tile file `data` holding the tiles `px`, any number of them."""
    old = gfx.read_tiles(data)
    raw = nitro.pack_bits(px, old.bpp)
    out = bytearray(data[:old.span[0]] + raw + data[old.span[1]:])
    grow = len(raw) - (old.span[1] - old.span[0])
    start, _ = gfx.body_of(data, b"RAHC")
    struct.pack_into("<I", out, start + 16, len(raw))
    if struct.unpack_from("<H", data, start)[0] != 0xFFFF:  # height x width in tiles; the game reads only the size
        w = struct.unpack_from("<H", data, start + 2)[0]
        struct.pack_into("<H", out, start, -(-len(px) // w))
    for at in (start - 4, 8):
        struct.pack_into("<I", out, at, struct.unpack_from("<I", out, at)[0] + grow)
    return bytes(out)


def resize_cells(data, cells):
    """The cell file `data` with these sprites, any number of them per cell."""
    if [len(c) for c in cells] == [n for _, n in gfx.cell_table(data)]:
        return gfx.write_cells(data, cells)
    start, end = gfx.body_of(data, b"KBEC")
    n, attr, off = struct.unpack_from("<HHI", data, start)
    step = 16 if attr & 1 else 8
    heads = bytearray(data[start + off:start + off + n * step])
    objs = bytearray()
    for i, cell in enumerate(cells):
        struct.pack_into("<H", heads, i * step, len(cell))
        struct.pack_into("<I", heads, i * step + 4, len(objs))
        if attr & 1 and cell:  # the cell's bounds: right, bottom, left, top
            boxes = [o.box for o in cell]
            struct.pack_into("<hhhh", heads, i * step + 8, max(b[0] + b[2] for b in boxes) - 1,
                             max(b[1] + b[3] for b in boxes) - 1, min(b[0] for b in boxes), min(b[1] for b in boxes))
        for o in cell:
            objs += struct.pack("<HHH", *o.pack())
    objs += bytes(-len(objs) % 4)
    body = data[start:start + off] + heads + objs
    out = bytearray(data[:start] + body + data[end:])
    for at in (start - 4, 8):
        struct.pack_into("<I", out, at, struct.unpack_from("<I", out, at)[0] + len(body) - (end - start))
    return bytes(out)


class _Pool:
    """The tiles of a file, given out again: `kept` ones stay, the rest is free, new ones go behind."""

    def __init__(self, px, kept, room, numbers=1 << 20):
        self.px, self.room = list(px), min(max(room, len(px)), numbers)
        self.free = np.ones(len(px), bool)
        self.free[list(kept)] = False
        self.free[numbers:] = False  # some files are longer than their map can count
        self.where = {}

    def find(self, block):
        return self.where.get(block.tobytes())

    def note(self, block, at):
        self.where.setdefault(block.tobytes(), at)

    def store(self, block, step=1, reach=None):
        """Put a run of tiles in the first gap (starts are multiples of `step`), else at the end."""
        n = len(block)
        at, size = 0, len(self.px)
        while at < size and not (self.free[at:at + n].all() if at + n <= size else self.free[at:].all()):
            at += step
        at += -at % step
        if at + n > self.room or (reach and at > reach):
            raise DoesNotFit(f"needs {at + n} tiles, there is room for {self.room}")
        while len(self.px) < at + n:
            self.px.append(np.zeros((8, 8), np.uint8))
            self.free = np.append(self.free, True)
        self.px[at:at + n] = list(block)
        self.free[at:at + n] = False
        return at


def _one_row(t, what):
    """The palette row of 16-colour pixels (row * 16 + colour); None if they are all transparent."""
    on = t & 15 != 0
    if not on.any():
        return None
    rows = np.unique(t[on] >> 4)
    if len(rows) > 1:
        raise DoesNotFit(f"{what} uses the palette rows {rows.tolist()}, one is allowed")
    return int(rows[0])


def _screens(data, tiles, maps, edits, room):
    """(tile file, {map name: map file}). maps = {name: file} of all users, edits = {name: new colour numbers}."""
    layouts = {n: gfx.screen_layout(gfx.read_screen(m), tiles) for n, m in maps.items()}
    kept, todo = set(), {}
    for n, lay in layouts.items():
        if n not in edits:
            kept.update(lay.tile.tolist())
            continue
        px = edits[n]
        if px.shape != (lay.h, lay.w):
            raise DoesNotFit(f"{px.shape[1]}x{px.shape[0]}, must be {lay.w}x{lay.h}")
        old, new = gfx.draw(lay, tiles)[gfx._at(lay)], px[gfx._at(lay)]
        same = (old == new).all((1, 2))
        kept.update(lay.tile[same].tolist())
        todo[n] = lay, new, ~same
    pool = _Pool(tiles.px, kept, room, 1024)  # a map entry has 10 bits for the tile
    for k in sorted(kept):
        pool.note(tiles.px[k], (k, 0, 0))
    out = {}
    for n, (lay, new, change) in todo.items():
        s = gfx.read_screen(maps[n])
        # a map entry past the end of the tile file draws nothing: the layout leaves it out
        index = np.flatnonzero(s.tile < len(tiles.px))
        tile, mirror, flip, row = (a.copy() for a in (s.tile, s.mirror, s.flip, s.row))
        for i in np.flatnonzero(change):
            t, r = new[i], None
            if tiles.bpp == 4:
                r = _one_row(t, f"the tile at {lay.x[i]},{lay.y[i]}")
                t = t & 15
            for m, f in ((0, 0), (1, 0), (0, 1), (1, 1)):
                u = t[:, ::-1] if m else t
                hit = pool.find(u[::-1] if f else u)
                if hit:
                    at, m, f = hit[0], m, f
                    break
            else:
                at, m, f = pool.store(t[None]), 0, 0
                pool.note(t, (at, 0, 0))
            k = index[i]
            tile[k], mirror[k], flip[k] = at, m, f
            if r is not None:
                row[k] = r
        out[n] = gfx.write_screen(maps[n], s._replace(tile=tile, mirror=mirror, flip=flip, row=row))
    return resize_tiles(data, np.array(pool.px)), out


class Boxes(NamedTuple):
    """Cells to rebuild: [(cell, x, y, w, h, px, py)] in a picture."""
    px: np.ndarray
    boxes: list


SIZES = sorted(((w, h, shape, size) for (shape, size), (w, h) in nitro.OBJ_SIZES.items()), key=lambda s: -s[0] * s[1])


def cover(ink):
    """Sprites [(x, y, w, h, shape, size)] that cover all ink of a picture (sides multiples of 8): the biggest first, as
    long as most of it is used."""
    h, w = ink.shape
    left = ink.reshape(h // 8, 8, w // 8, 8).any((1, 3))
    out = []
    while left.any():
        best = None
        ys, xs = np.nonzero(left)
        y = ys.min()
        x = xs[ys == y].min()
        for sw, sh, shape, size in SIZES:
            for x0 in range(max(x - sw // 8 + 1, 0), x + 1):
                part = left[y:y + sh // 8, x0:x0 + sw // 8]
                if y + sh // 8 > h // 8 or x0 + sw // 8 > w // 8:
                    continue
                score = part.sum() - 0.45 * (sw * sh // 64) - 0.6  # empty tiles and further sprites cost
                if best is None or score > best[0]:
                    best = score, x0, y, sw, sh, shape, size
        _, x0, y0, sw, sh, shape, size = best
        left[y0:y0 + sh // 8, x0:x0 + sw // 8] = False
        out.append((x0 * 8, y0 * 8, sw, sh, shape, size))
    return out


def _tiles_of(o, tiles):
    """Numbers of a sprite's tiles, in storage order."""
    w, h = nitro.OBJ_SIZES[o.shape, o.size]
    assert tiles.mapping, "2D sprite mapping"
    first = (o.tile << (tiles.mapping >> 20)) // (2 if o.eight else 1)
    return np.arange(first, first + w * h // 64)


def _spots(cells):
    """{(cell, sprite): (x, y) in the picture gfx.decode draws}"""
    groups, sizes, out = [], [], {}
    for i, cell in enumerate(cells):
        parts = gfx.layers(cell)
        if not parts:
            continue
        boxes = [o.box for part in parts for o in part]
        x0, y0 = min(b[0] for b in boxes), min(b[1] for b in boxes)
        for part in parts:
            groups.append((i, part, x0, y0))
            sizes.append((max(b[0] + b[2] for b in boxes) - x0, max(b[1] + b[3] for b in boxes) - y0))
    spots, w, h = nitro.grid_spots(sizes)
    for (i, part, x0, y0), (gx, gy) in zip(groups, spots):
        for o in part:
            k = next(j for j, p in enumerate(cells[i]) if p is o)
            out[i, k] = gx + o.box[0] - x0, gy + o.box[1] - y0
    return out, w, h


def _block(px, x, y, w, h, o):
    """The tiles of a picture's box as the sprite `o` stores them."""
    t = px[y:y + h, x:x + w]
    if not o.affine:
        t = t[:, ::-1] if o.turn >> 3 & 1 else t
        t = t[::-1] if o.turn >> 4 & 1 else t
    return t.reshape(h // 8, 8, w // 8, 8).swapaxes(1, 2).reshape(-1, 8, 8)


def _cells(data, tiles, banks, edits, room):
    """(tile file, {bank name: cell file}). edits = {name: colour numbers or Boxes}."""
    shift = tiles.mapping >> 20
    unit = 2 if tiles.bpp == 8 else 1  # 32-byte units per tile
    step = max((1 << shift) // unit, 1)
    all_cells = {n: gfx.read_cells(d) for n, d in banks.items()}
    kept, todo, seen = set(), [], []

    def keep(o):
        t = _tiles_of(o, tiles)
        t = t[t < len(tiles.px)]
        kept.update(t.tolist())
        seen.append((o, t))

    for n, cells in all_cells.items():
        e = edits.get(n)
        new = {b[0] for b in e.boxes} if isinstance(e, Boxes) else set()
        spots, w, h = _spots(cells) if e is not None else ({}, 0, 0)
        if e is not None and not new and e.shape != (h, w):
            raise DoesNotFit(f"{e.shape[1]}x{e.shape[0]}, must be {w}x{h}")
        whole = e is not None and (not new or (e.px.shape[0] >= h and e.px.shape[1] >= w))  # else only the boxes are given
        for i, cell in enumerate(cells):
            if i in new:
                continue
            for k, o in enumerate(cell):
                if whole and (i, k) in spots:
                    (x, y), (ow, oh) = spots[i, k], o.box[2:]
                    if any(x < b[5] + b[3] and b[5] < x + ow and y < b[6] + b[4] and b[6] < y + oh for b in (e.boxes if new else ())):
                        raise DoesNotFit(f"a new box lies over cell {i} at {x},{y}: use a free place below or beside the picture")
                if not whole or (i, k) not in spots:
                    keep(o)
                    continue
                at = _tiles_of(o, tiles)
                old = np.array([tiles.px[t] if t < len(tiles.px) else np.zeros((8, 8), np.uint8) for t in at])
                x, y = spots[i, k]
                t = _block(e.px if new else e, x, y, *o.box[2:], o)
                row = o.row
                if tiles.bpp == 4:
                    r = _one_row(t, f"the sprite at {x},{y}")
                    row = o.row if r is None else r
                    t = t & 15
                if (t == old).all() and row == o.row:
                    keep(o)
                else:
                    todo.append((n, i, k, o, t, row))
        if new:
            for i in sorted(new):
                like = cells[i][0] if cells[i] else next(o for c in cells for o in c)
                like = like._replace(affine=0, flag=0, turn=0)
                cells[i] = []
                for _, x, y, w, h, px, py in (b for b in e.boxes if b[0] == i):
                    part = e.px[py:py + h, px:px + w]
                    if part.shape != (h, w) or w % 8 or h % 8:
                        raise DoesNotFit(f"box {w}x{h} at {px},{py}: sides must be multiples of 8, inside the picture")
                    for r in np.unique(part[part & 15 != 0] >> 4) if tiles.bpp == 4 else [0]:
                        layer = np.where((part >> 4 == r) & (part & 15 != 0), part, 0) if tiles.bpp == 4 else part
                        for sx, sy, sw, sh, shape, size in cover(layer & (15 if tiles.bpp == 4 else 255) != 0):
                            o = like._replace(x=x + sx, y=y + sy, shape=shape, size=size, row=int(r))
                            if not (-256 <= o.x < 256 and -128 <= o.y < 128):
                                raise DoesNotFit(f"sprite at {o.x},{o.y} from the cell's centre: too far")
                            t = _block(layer, sx, sy, sw, sh, o)
                            cells[i].append(o)
                            todo.append((n, i, len(cells[i]) - 1, o, t & 15 if tiles.bpp == 4 else t, int(r)))
    pool = _Pool(tiles.px, kept, room)
    for o, t in seen:
        if len(t):
            pool.note(tiles.px[t], int(t[0]))
    for n, i, k, o, t, row in sorted(todo, key=lambda x: -len(x[4])):  # the big ones first: fewer gaps
        at = pool.find(t)
        if at is None:
            at = pool.store(t, step, (OBJ_REACH - 1) * step)
            pool.note(t, at)
        cells = all_cells[n]
        cells[i][k] = o._replace(tile=at * unit >> shift, row=row)
    # The game loads the next file right behind this one, and a sprite can only start at a multiple of `step`.
    pool.px += [np.zeros((8, 8), np.uint8)] * (-len(pool.px) % step)
    return (resize_tiles(data, np.array(pool.px)),
            {n: resize_cells(banks[n], c) for n, c in all_cells.items() if n in edits})


# All together -------------------------------------------------------------------------------------------------------

def hand_drawn():
    """The pictures of gfx/en/ for insert(), and what is wrong with them."""
    out, bad = {}, []
    for pic in gfx.pictures():
        path = EN / pic.png
        if not path.exists():
            path = EN / f"{pic.id}.png"
            if not path.exists():
                continue
            first = next(p for p in gfx.pictures() if p.id == pic.id)
            if not np.array_equal(gfx.decode(first)[0], gfx.decode(pic)[0]):
                bad.append(f"{pic.png}: this copy numbers its colours differently, it needs a PNG of its own")
                continue
        px = gfx.load_png(path)
        boxes = path.with_name(path.name.removesuffix(".png") + ".tsv")
        if boxes.exists():
            px = Boxes(px, [tuple(map(int, r[:7])) for r in gfx.table(boxes)])
        out[pic.kind, pic.map, pic.tiles] = px
    return out, bad


def changed_files():
    """{path in the ROM: bytes} of all English pictures, and of the movie shots with moved sprites (gfx/places.tsv).
    Exits with the list of the pictures that don't fit."""
    import letter  # it uses this module
    drawn, bad = hand_drawn()
    lettered, more = letter.edits()
    bad += more + [f"{k[1]}: both in gfx/en/ and gfx/letters/" for k in drawn.keys() & lettered.keys()]
    files, unfit = insert(drawn | lettered)
    bad += [f"{k[1]}: {why}" for k, why in unfit]
    stages = collections.Counter()
    for name, data in files.items():
        stages["/".join(name.split("/")[:3])] += len(data) - len(gfx.read(name))
    bad += [f"{s}: {n} bytes bigger, {STAGE_ROOM} are free during play" for s, n in stages.items() if n > STAGE_ROOM]
    if bad:
        sys.exit("pictures that don't fit:\n" + "\n".join(bad))
    return {"data/" + n: d for n, d in (files | omv.moved()).items()}


def insert(edits):
    """{file under data/: bytes} for {(kind, map, tiles): colour numbers or Boxes}, and [(picture, why it didn't fit)]."""
    by_tiles = collections.defaultdict(list)
    for u in users():
        by_tiles[u.tiles].append(u)
    jobs = collections.defaultdict(dict)
    files, bad = {}, []
    for (kind, name, tiles), px in edits.items():
        if kind == "tex":
            pic = gfx.Picture("", "", kind, name, tiles, "-")
            files[tiles] = gfx.encode(pic, px, None)
            if len(files[tiles]) != len(gfx.read(tiles)):
                bad.append(((kind, name, tiles), "size differs"))
        else:
            jobs[tiles][name] = px
    for name, job in jobs.items():
        same, data = by_tiles[name], gfx.read(name)
        work = _screens if same[0].kind == "screen" else _cells
        try:
            data, maps = work(data, gfx.read_tiles(data), {u.map: gfx.read(u.map) for u in same}, job, min(u.room for u in same))
        except DoesNotFit as e:
            bad += [((same[0].kind, m, name), str(e)) for m in job]
            continue
        files.update(maps)
        files[name] = data
    return model.fold(files, gfx.read), bad


def _write_users():
    real = {p.relative_to(SRC).as_posix().lower(): p.relative_to(SRC).as_posix() for p in SRC.rglob("*") if p.is_file()}
    wanted = {p.tiles for p in gfx.pictures() if p.kind != "tex"}
    room, kinds = {}, {}

    def add(tiles, map_, kind, r):
        t, m = real.get(tiles.lower()), real.get(map_.lower())
        if t and m:
            kinds[t, m] = kind
            room[t, m] = min(r or 1 << 20, room.get((t, m), 1 << 20))

    for s in omv.shots().values():
        for i, y in enumerate(s.layers):
            for f in {k[0] for k in y.maps} | {k[0] for k in y.tiles}:
                m, t = (omv.at(keys, f)[1] if keys else "" for keys in (y.maps, y.tiles))
                if m and t:
                    add(f"2d/{t}.NCGR_", f"2d/{m}.NSCR_", "screen", y.room)
        for p in s.sprites:
            if p.cells:
                add(f"2d/{p.tiles}.NCGR_", f"2d/{p.cells}.NCER_", "cells", 1024)
    for _, p in gfx.index_pictures().values():  # everything outside the movies, paired by name
        if p.kind != "tex" and p.tiles != "-" and p.map != "-":
            add(p.tiles, p.map, p.kind, 0)
    keep = {t for t, m in room if t in wanted}
    files_of, full = collections.defaultdict(set), set()
    for (t, m), kind in kinds.items():
        files_of[m].add(t)
        if t in keep and kind == "screen":
            own = len(gfx.read_tiles(gfx.read(t)).px)
            if (gfx.read_screen(gfx.read(m)).tile >= own).any():  # entries past the file's end would show new tiles
                full.add((t, m))
    # insert() changes maps without looking at other tile files: no map here may have two, no tile file two kinds of map
    assert all(len(files_of[m]) == 1 for t, m in room if t in keep)
    assert all(len({kinds[u] for u in kinds if u[0] == t}) == 1 for t in keep)
    with open(USERS, "w", encoding="utf-8", newline="\n") as f:
        f.write("tiles\tmap\tkind\troom\n")
        for (t, m), r in sorted(room.items()):
            if t in keep:
                own = gfx.read_tiles(gfx.read(t))
                n = len(own.px)
                if (t, m) in full:
                    r = n
                elif kinds[t, m] == "screen":  # layer not known: the smallest one holds 512
                    r = max((512 if r == 1 << 20 else r) // (2 if own.bpp == 8 else 1), n)
                else:
                    r = max(1024, n + 64)
                f.write(f"{t}\t{m}\t{kinds[t, m]}\t{r}\n")
    missing = [p for p in gfx.pictures() if p.kind != "tex" and (p.tiles, p.map) not in room]
    print(f"{len(keep)} tile files; pictures without a user: {[p.map for p in missing]}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("list",))
    ap.parse_args()
    _write_users()


if __name__ == "__main__":
    sys.exit(main())

"""Which English runs off the screen in the movies? A layer or sprite seldom sits at 0: what is lettered past the edge of
the screen is cut there, and a layer shows it again at the other side.

  python -X utf8 tools/offscreen.py [SCENE..]

Takes the places from the movie scripts (tools/omv.py), for every layer and sprite of a shot by itself:
  rests   it stands still for HOLD frames or more: named when the text is partly on the screen there and at least CUT pixels of
          its ink (outline included) are not
  moves   it never rests with the text on the screen: named when the text is not whole at any of its places, so that nobody
          can read all of it
Texts drawn across the edge in the original (a shout that is meant to be cut) and accepted ones are in OK, with the reason.
Not covered, the last line counts them: pictures that are in no movie (menus, warps) and multi cells. Look at those in the
game. Turning and stretching is not taken into account."""
import collections
import struct
import sys

import numpy as np

import gfx
import insert
import letter
import nitro
import omv

HOLD, CUT = 20, 1
WIDE, HIGH = 256, 192
OK = {  # {id: reason}
    "2d/mv/s04/PLA_01_GK/bg0_s.screen": "the street scrolls past: every sign crosses the edge",
    "2d/mv/s04/PLB_01_GK/bg0_s.screen": "the street scrolls past: every sign crosses the edge",
    "2d/mv/s05/IN_01/bg0_s.screen": "the wall of menu strips slides past: strips cross the edge, in the original too",
    "2d/mv/s09/IN_01/bg2_s.screen": "signs on the van, which drives through the picture",
    "2d/mv/s09/KNB_03/bg3_s.screen": "a sign on the van, which bumps in from the side",
    "2d/mv/s14/KNA_03_BD/bg1_s.screen": "the sign of a robot that stands half outside, in the original too",
    "2d/mv/s14/KNA_03_GD/obj_s.cells": "the sign of a fallen robot that lies half outside, in the original too",
    "2d/mv/s14/OV_01/bg0_s.screen": "signs of robots cut by the edge at the shot's end, in the original too",
}
ROLL = "misc/end/endroll"  # the staff roll moves up through the screen


def stops(keys, start, end):
    """{(x, y, does it stand still there long enough)} of a track between two frames."""
    keys = [k for k in keys if k[0] <= end] or [(0, 0, 0)]
    out = set()
    for k, after in zip(keys, keys[1:] + [(end,)]):
        time = min(after[0], end) - max(k[0], start)
        if time > 0:
            out.add((*k[1:3], time >= HOLD))
    return out


def shown(names, end):
    """[(name, from, to)] of a name track."""
    return [(n, t, u) for (t, n), u in zip(names, [k[0] for k in names[1:]] + [end]) if n and u > t]


def animations(name):
    """{animation: {cells}} of a .NANR file."""
    body = nitro.chunks(gfx.read(name))[b"KNBA"]
    count, _, seqs, frames, results = struct.unpack_from("<HHIII", body)
    out = {}
    for i in range(count):
        n, *_, first = struct.unpack_from("<IHHII", body, seqs + 16 * i)
        out[i] = {struct.unpack_from("<H", body, results + struct.unpack_from("<I", body, frames + first + 8 * k)[0])[0]
                  for k in range(n)}
    return out


def places():
    """{(map file, tiles file): {(shot, cell or None, layer or sprite): {(x, y, rests)}}}, file names in small letters."""
    out = collections.defaultdict(lambda: collections.defaultdict(set))
    for s in omv.shots(english=True).values():
        if s.name == ROLL:
            continue
        for y in s.layers:
            for m, a, b in shown(y.maps, s.length):
                for t, c, d in shown(y.tiles, s.length):
                    on = y.numbers[0] or [(0, 1)]
                    for (e, v), f in zip(on, [k[0] for k in on[1:]] + [s.length]):
                        lo, hi = max(a, c, e), min(b, d, f)
                        if v & 1 and hi > lo:
                            out[f"2d/{m}.nscr_".lower(), f"2d/{t}.ncgr_".lower()][s.name, None, f"{y.screen} bg{y.bg}"] |= {
                                (right, -up, still) for right, up, still in stops(y.scroll, lo, hi)}
        for i, p in enumerate(s.sprites):
            if p.type > 1 or not p.cells:
                continue
            on = p.tracks[1] or [(0, 1)]
            for (t, v), u in zip(on, [k[0] for k in on[1:]] + [s.length]):
                if not v & 1:
                    continue
                for (t1, n), u1 in zip(p.tracks[0] or [(0, 0)], [k[0] for k in p.tracks[0][1:]] + [s.length]):
                    lo, hi = max(t, t1), min(u, u1)
                    if hi <= lo:
                        continue
                    cells = animations(f"2d/{p.names[0]}.NANR_").get(n & 0xFF, ()) if p.type else (n & 0xFF,)
                    for c in cells:
                        out[f"2d/{p.cells}.ncer_".lower(), f"2d/{p.tiles}.ncgr_".lower()][s.name, c, f"sprite {i}"] |= {
                            (*p.place(x, y), still) for x, y, still in stops(p.tracks[2], lo, hi)}
    return {k: dict(v) for k, v in out.items()}


def ink(pic, ops):
    """(the lettered picture, [(op, mask of the pixels this text put there)])"""
    px, colours = gfx.decode(pic)
    new, texts = letter.letter(pic, ops), []
    bare = letter.letter(pic, [op for op in ops if op.op != "text"])
    a, b = (colours[v.px if isinstance(v, insert.Boxes) else v] for v in (new, bare))
    for op in ops:
        if op.op == "text":
            x, y, w, h = op.where[0] - 8, op.where[1] - 8, op.where[2] + 16, op.where[3] + 16  # turned letters stick out
            mask = np.zeros(a.shape[:2], bool)
            part = np.s_[max(y, 0):y + h, max(x, 0):x + w]
            mask[part] = (a[part] != b[part]).any(axis=2) & (a[part][..., 3] > 0)
            if mask.any():
                texts.append((op, mask))
        elif op.op == "drawn":
            texts.append((op, letter.drawn(a, op)))
    return new, texts


def cut(ink_at, x, y):
    """(pixels of ink on the screen, off the screen, how far off at each side) with the picture's corner at x, y"""
    ys, xs = ink_at
    xs, ys = xs + x, ys + y
    on = (xs >= 0) & (xs < WIDE) & (ys >= 0) & (ys < HIGH)
    return int(on.sum()), int((~on).sum()), int(max(0, -xs.min())), int(max(0, xs.max() - WIDE + 1)), \
        int(max(0, -ys.min())), int(max(0, ys.max() - HIGH + 1))


def _job(job):
    pic, ops, where = job
    new, texts = ink(pic, ops)
    out = []
    if pic.kind == "cells":
        cells = gfx.read_cells(gfx.read(pic.map))
        spots = insert._spots(cells)[0]
        rebuilt = new.boxes if isinstance(new, insert.Boxes) else []
    for op, mask in texts:
        worst = None
        for (shot, c, who), track in where.items():
            m, ways = mask, [(0, 0)]
            if pic.kind == "screen":
                h, w = mask.shape  # the layer repeats: take the copy that shows most of the text
                ways = [(i * w, j * h) for i in (-1, 0, 1) for j in (-1, 0, 1)]
            elif c is not None and c < len(cells):
                parts = [b[1:7] for b in rebuilt if b[0] == c] or \
                        [(*o.box, *spots[c, k]) for k, o in enumerate(cells[c]) if (c, k) in spots]
                m, ways = np.zeros((512, 512), bool), [(-256, -256)]
                for ox, oy, w, h, px, py in parts:
                    m[oy + 256:oy + 256 + h, ox + 256:ox + 256 + w] |= mask[py:py + h, px:px + w]
                if not m.any():
                    continue
            ink_at = np.nonzero(m)
            seen = {(x, y, still): max((cut(ink_at, x + a, y + b) for a, b in ways), key=lambda r: r[0]) for x, y, still in track}
            seen = {k: r for k, r in seen.items() if r[0]}  # partly on the screen, at least
            if not seen:
                continue
            if any(still for _, _, still in seen):
                how, got = "rests", max((r for k, r in seen.items() if k[2]), key=lambda r: max(r[2:]))
            else:
                how, got = "moves", min(seen.values(), key=lambda r: max(r[2:]))
            if max(got[2:]) >= CUT and (worst is None or max(got[2:]) > max(worst[1][2:])):
                worst = f"{shot} {who} {how}", got
        if worst:
            out.append((pic.id, op.text, *worst))
    return out


def main():
    scenes, where, ops = set(sys.argv[1:]), places(), letter.operations()
    jobs, others = [], 0
    for p in {p.id: p for p in gfx.pictures()}.values():
        at = where.get((p.map.lower(), p.tiles.lower()))
        if p.id in ops and (not scenes or scenes & set(p.id.split("/"))):
            if at:
                jobs.append((p, ops[p.id], at))
            else:
                others += 1
    bad = [r for found in gfx.for_all(_job, jobs) for r in found if r[0] not in OK]
    for name, text, shot, (on, off, left, right, top, bottom) in bad:
        sides = ", ".join(f"{n} px {side}" for side, n in (("left", left), ("right", right), ("top", top), ("bottom", bottom)) if n)
        print(f"{name}\t{shot}\t{100 * off // (on + off)}% cut: {sides}\t{text!r}")
    print(f"{len(jobs)} pictures, {len(bad)} texts run off the screen; not covered: {others} lettered pictures in no movie or "
          "in multi cells")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

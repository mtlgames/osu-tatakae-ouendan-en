"""Can every English text really be read on the game's screen? Compares the ink of each text with screenshots of the build.

  python -X utf8 tools/debug/view.py --all --hold 0 --every 20 --out work/qa/view_en     (about 2 minutes) first
  python -X utf8 tools/shotcheck.py [SCENE..] [--shots DIR] [--all]    the texts that are hidden or have no contrast

Every place of a layer or sprite that rests for HOLD frames or more (tools/omv.py) is looked up in the screenshots of that
time; the best one counts, so a fade or flash does no harm. Two measures per text and place:
  hidden    share of its ink that shows something else: per colour of the picture, the screenshot should show one colour
            too, whichever it is (palettes change, so the colours themselves are not compared)
  contrast  difference in brightness between the letters and what is around them, as a share of the lettered picture's
What the original hides too, or what is meant so, is in script/hidden_ok.tsv (id, text, reason). Not covered: places that
move all the time, turned or stretched sprites, multi cells, menus. --all prints every measure;
--sheets draws the worst place of each text found, original beside English, in work/qa/shotcheck_<n>.png.
"""
import argparse
import collections
import functools
import sys

import numpy as np
from PIL import Image, ImageDraw

import gfx
import insert
import letter
import offscreen
import omv
import story

HIDDEN, CONTRAST = 0.12, 0.45
OK = gfx.REPO / "script/hidden_ok.tsv"
SHOTS = gfx.REPO / "work/qa/view_en"
MARGIN = 2  # pixels around the ink that count as its surroundings


def places():
    """{(map file, tiles file): {(shot, cell or None, screen, x, y): [(from, to)]}}: as offscreen.places, with the times."""
    out = collections.defaultdict(lambda: collections.defaultdict(list))

    def rests(keys, start, end):
        keys = [k for k in keys if k[0] <= end] or [(0, 0, 0)]
        for k, after in zip(keys, keys[1:] + [(end,)]):
            lo, hi = max(k[0], start), min(after[0], end)
            if hi - lo >= offscreen.HOLD:
                yield k[1], k[2], lo, hi
    for s in omv.shots(english=True).values():
        if s.name == offscreen.ROLL:
            continue
        for y in s.layers:
            for m, a, b in offscreen.shown(y.maps, s.length):
                for t, c, d in offscreen.shown(y.tiles, s.length):
                    on = y.numbers[0] or [(0, 1)]
                    for (e, v), f in zip(on, [k[0] for k in on[1:]] + [s.length]):
                        lo, hi = max(a, c, e), min(b, d, f)
                        if v & 1 and hi > lo:
                            for right, up, p, q in rests(y.scroll, lo, hi):
                                out[f"2d/{m}.nscr_".lower(), f"2d/{t}.ncgr_".lower()][s.name, None, y.screen, right, -up].append((p, q))
        for p in s.sprites:
            if p.type > 1 or not p.cells:
                continue
            on = p.tracks[1] or [(0, 1)]
            numbers = p.tracks[0] or [(0, 0)]
            for (t, v), u in zip(on, [k[0] for k in on[1:]] + [s.length]):
                for (t1, n), u1 in zip(numbers, [k[0] for k in numbers[1:]] + [s.length]):
                    lo, hi = max(t, t1), min(u, u1)
                    if not v & 1 or hi <= lo:
                        continue
                    cells = offscreen.animations(f"2d/{p.names[0]}.NANR_").get(n & 0xFF, ()) if p.type else (n & 0xFF,)
                    for x, y, a, b in rests(p.tracks[2], lo, hi):
                        if any(k[1] & 0xFFFF for k in p.tracks[3]) or any(k[1:] != (4096, 4096) for k in p.tracks[4]):
                            continue  # the game turns or stretches it
                        for c in cells:
                            out[f"2d/{p.cells}.ncer_".lower(), f"2d/{p.tiles}.ncgr_".lower()][
                                s.name, c, "A" if p.head == 1 else "B", x >> 12, y >> 12].append((a, b))
    return {k: dict(v) for k, v in out.items()}


@functools.lru_cache(maxsize=60)
def shot(path):
    with Image.open(path) as im:
        return np.array(im.convert("RGB")).astype(int)


def light(c):
    return float(np.dot(c, (0.3, 0.59, 0.11)))


def common(colours, least=1):
    """[(colour, count)], the most frequent first."""
    c, n = np.unique(colours, axis=0, return_counts=True)
    order = np.argsort(-n)
    return [(tuple(int(v) for v in c[i]), int(n[i])) for i in order if n[i] >= least]


def measure(want, ink, seen):
    """(hidden, contrast) of one text: the colours wanted, which of them are its ink, the colours seen there."""
    off = np.zeros(len(want), bool)
    shows = {}
    for c, n in common(want[ink]):
        at = ink & (want == c).all(1)
        shows[c] = most = np.array(common(seen[at])[0][0])
        if n >= 6:
            off |= at & (np.abs(seen - most).sum(1) > 60)
    first, _ = common(want[ink])[0]
    others = [c for c, _ in common(want) if abs(light(c) - light(first)) > 70]
    if not others:
        return off.sum() / ink.sum(), 1.0
    near = common(seen[(want == others[0]).all(1)])[0][0]
    return off.sum() / ink.sum(), abs(light(near) - light(shows[first])) / abs(light(others[0]) - light(first))


def _job(job):
    pic, ops, where, frames = job
    new, texts = offscreen.ink(pic, ops)
    colours = gfx.decode(pic)[1]
    whole = colours[new.px if isinstance(new, insert.Boxes) else new]
    if pic.kind == "cells":
        cells = gfx.read_cells(gfx.read(pic.map))
        spots = insert._spots(cells)[0]
        rebuilt = new.boxes if isinstance(new, insert.Boxes) else []
    out = []
    for op, mask in texts:
        area = mask.copy()
        for _ in range(MARGIN):
            area = area | np.roll(area, 1, 0) | np.roll(area, -1, 0) | np.roll(area, 1, 1) | np.roll(area, -1, 1)
        area &= whole[..., 3] > 0
        for (name, c, screen, x, y), times in where.items():
            if pic.kind == "screen":
                ys, xs = np.nonzero(area)
                want, ink = whole[ys, xs, :3].astype(int), mask[ys, xs]
                h, w = mask.shape
                sx, sy = (xs + x) % w, (ys + y) % h
            else:
                if c is None or c >= len(cells):
                    continue
                parts = [b[1:7] for b in rebuilt if b[0] == c] or [(*o.box, *spots[c, k]) for k, o in enumerate(cells[c]) if (c, k) in spots]
                got = {}
                for ox, oy, w, h, px, py in parts:
                    ys, xs = np.nonzero(area[py:py + h, px:px + w])
                    for a, b in zip(xs, ys):
                        got.setdefault((ox + a + x, oy + b + y), (px + a, py + b))
                if not got:
                    continue
                sx, sy = np.array(list(got)).T
                xs, ys = np.array(list(got.values())).T
                want, ink = whole[ys, xs, :3].astype(int), mask[ys, xs]
            on = (sx >= 0) & (sx < offscreen.WIDE) & (sy >= 0) & (sy < offscreen.HIGH)
            if not (ink & on).any():
                continue
            low = 192 if screen == "A" else 0
            best = None
            for f, path in frames.get(name.replace("/", "-").lower(), {}).items():
                if any(a + 2 <= f < b for a, b in times) and shot(path)[low:low + 192].any():  # all black: a fade, or not drawn
                    seen = shot(path)[sy[on] + low, sx[on]]
                    box = tuple(int(v) for v in (sx[on & ink].min(), sy[on & ink].min() + low, sx[on & ink].max(), sy[on & ink].max() + low))
                    m = (*measure(want[on], ink[on], seen), f, box)
                    if best is None or (m[1] < CONTRAST, m[0]) < (best[1] < CONTRAST, best[0]):
                        best = m
            out.append((pic.id, op.text, name, c, best))
    return out


def sheets(rows, frames):
    """The screens of these texts, original | English, the text framed: work/qa/shotcheck_<n>.png, numbered as in the list."""
    old = story.screenshots(story.SHOTS)
    for p in (gfx.REPO / "work/qa").glob("shotcheck_*.png"):
        p.unlink()
    for n in range(0, len(rows), 21):
        sheet = Image.new("RGB", (3 * 524, 7 * 208), "#404040")
        d = ImageDraw.Draw(sheet)
        for k, (i, text, name, _, (_, _, f, box)) in enumerate(rows[n:n + 21]):
            x, y = k % 3 * 524, k // 3 * 208
            d.text((x + 2, y + 1), f"{n + k} {name} {f}: {text}".replace("\\n", " ")[:80], fill="#ffff00")
            low = box[1] // 192 * 192
            for j, shots in enumerate((old, frames)):
                path = shots.get(name.replace("/", "-").lower(), {}).get(f)
                if path:
                    with Image.open(path) as im:
                        sheet.paste(im.convert("RGB").crop((0, low, 256, low + 192)), (x + 2 + 260 * j, y + 14))
            d.rectangle((x + 260 + box[0], y + 12 + box[1] - low, x + 264 + box[2], y + 16 + box[3] - low), outline="#00ff00")
        sheet.save(gfx.REPO / f"work/qa/shotcheck_{n // 21 + 1}.png")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("scenes", nargs="*")
    ap.add_argument("--shots", type=type(SHOTS), default=SHOTS)
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--sheets", action="store_true")
    a = ap.parse_args()
    where, ops, frames = places(), letter.operations(), story.screenshots(a.shots)
    if not frames:
        sys.exit(f"no screenshots in {a.shots}: run tools/debug/view.py first (see the top of this file)")
    jobs = []
    for p in {p.id: p for p in gfx.pictures()}.values():
        at = where.get((p.map.lower(), p.tiles.lower()))
        if p.id in ops and at and (not a.scenes or set(a.scenes) & set(p.id.split("/"))):
            jobs.append((p, ops[p.id], at, {n: frames[n] for n in {k[0].replace("/", "-").lower() for k in at} if n in frames}))
    fine = {tuple(line.split("\t")[:2]) for line in OK.read_text(encoding="utf-8").splitlines()[1:]} if OK.exists() else set()
    found = [r for rows in gfx.for_all(_job, jobs) for r in rows]
    bad, blind, used = [], 0, set()
    for r in found:
        i, text, name, cell, best = r
        if best is None:
            blind += 1  # no screenshot falls into its time
        elif a.all or best[0] > HIDDEN or best[1] < CONTRAST:
            if (i, text) in fine and not a.all:
                used.add((i, text))
            else:
                bad.append(r)
    worst, places_of = {}, collections.Counter(r[:2] for r in found)
    for r in sorted(bad, key=lambda r: -r[4][0]):  # one line per text: its worst place, and how many are bad
        worst.setdefault(r[:2], []).append(r)
    if a.sheets:
        sheets([rows[0] for rows in worst.values()], frames)
    for n, ((i, text), rows) in enumerate(worst.items()):
        _, _, name, cell, (hidden, contrast, f, _) = rows[0]
        print(f"{n} {i}\t{name} {f}" + (f" cell {cell}" if cell is not None else "") + f"\thidden {hidden:.0%}, contrast "
              f"{contrast:.0%}\t{len(rows)} of {places_of[i, text]} places\t{text}")
    if not a.scenes:
        for i, text in sorted(fine - used):
            print(f"{OK.name}: {i} {text!r} is not hidden (any more)")
    print(f"{len(jobs)} pictures, {len(found)} places of texts, {len(bad)} hard to read, {len(fine & used)} accepted, "
          f"{blind} without a screenshot")
    return 1 if bad and not a.all else 0


if __name__ == "__main__":
    sys.exit(main())

"""Can every English text really be read on the game's screen? Compares the ink of each text with screenshots of the build.

  python -X utf8 tools/debug/view.py --all --hold 0 --every 20 --out work/qa/view_en     (about 2 minutes) first
  python -X utf8 tools/debug/view.py --stale --hold 0 --every 20 --out work/qa/view_en     after a change: only what it touches
  python -X utf8 tools/shotcheck.py --blind    names the shots with text that falls between those screenshots; take them closer:
  python -X utf8 tools/debug/view.py $(python -X utf8 tools/shotcheck.py --blind) --hold 0 --every 3 --out work/qa/view_en --tag close
  python -X utf8 tools/shotcheck.py [SCENE..] [--shots DIR] [--all]    the texts that are hidden or have no contrast

Every place of a layer or sprite that rests for HOLD frames or more (tools/omv.py) is looked up in the screenshots of that
time; the best one counts, so a fade or flash does no harm. One that never rests is looked up at all its places, and only the
best of them counts. The screenshots must be of build/ as it is now. Two measures per text and place:
  hidden    share of its ink that shows something else: per colour of the picture, the screenshot should show one colour
            too, whichever it is (palettes change, so the colours themselves are not compared)
  contrast  difference in brightness between the letters and what is around them, as a share of the lettered picture's
What the original hides too, or what is meant so, is in script/hidden_ok.tsv (id, text, reason). Not covered: turned or
stretched sprites, multi cells, menus, the shots in NOT_DRAWN. The last lines name every movie picture with a text that was
measured nowhere: look at those in the game. --all prints every measure;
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

sys.path.append(str(gfx.REPO / "tools/debug"))
import view  # noqa: E402

HIDDEN, CONTRAST = 0.12, 0.45
OK = gfx.REPO / "script/hidden_ok.tsv"
SHOTS = gfx.REPO / "work/qa/view_en"
MARGIN = 2  # pixels around the ink that count as its surroundings
# The versus previews stay black or white in the shot viewer; the menu shows them (warps link_pick_1 to link_pick_6: there are
# six songs, so 7 to 15 are spare copies nobody gets to).
NOT_DRAWN = {f"preview/m{n:02d}" for n in range(1, 16)}


def places():
    """{(map file, tiles file): {(shot, cell or None, screen, layer or sprite): {(x, y): [(from, to)]}}}: as offscreen.places,
    with the times."""
    out = collections.defaultdict(lambda: collections.defaultdict(lambda: collections.defaultdict(list)))

    def stops(keys, start, end):
        keys = [k for k in keys if k[0] <= end] or [(0, 0, 0)]
        for k, after in zip(keys, keys[1:] + [(end,)]):
            lo, hi = max(k[0], start), min(after[0], end)
            if hi > lo:
                yield k[1], k[2], lo, hi
    for s in omv.shots(english=True).values():
        if s.name == offscreen.ROLL or s.name in NOT_DRAWN:
            continue
        for y in s.layers:
            for m, a, b in offscreen.shown(y.maps, s.length):
                for t, c, d in offscreen.shown(y.tiles, s.length):
                    on = y.numbers[0] or [(0, 1)]
                    for (e, v), f in zip(on, [k[0] for k in on[1:]] + [s.length]):
                        lo, hi = max(a, c, e), min(b, d, f)
                        if v & 1 and hi > lo:
                            for right, up, p, q in stops(y.scroll, lo, hi):
                                out[f"2d/{m}.nscr_".lower(), f"2d/{t}.ncgr_".lower()][
                                    s.name, None, y.screen, f"{y.screen} bg{y.bg}"][right, -up].append((p, q))
        for i, p in enumerate(s.sprites):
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
                    if any(k[1] & 0xFFFF for k in p.tracks[3]) or any(k[1:] != (4096, 4096) for k in p.tracks[4]):
                        continue  # the game turns or stretches it
                    for x, y, a, b in stops(p.tracks[2], lo, hi):
                        for c in cells:
                            out[f"2d/{p.cells}.ncer_".lower(), f"2d/{p.tiles}.ncgr_".lower()][
                                s.name, c, "A" if p.head == 1 else "B", f"sprite {i}"][p.place(x, y)].append((a, b))
    return {k: {who: dict(track) for who, track in v.items()} for k, v in out.items()}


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


def rank(m):
    """Sorts measures, the most readable first."""
    return m[1] < CONTRAST, m[0]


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
        dots = {}  # {cell or None: (x, y in the shot, x, y in the picture) of every pixel that counts}
        for c in {who[1] for who in where}:
            if pic.kind == "screen":
                ys, xs = np.nonzero(area)
                dots[c] = xs, ys, xs, ys
            elif c is not None and c < len(cells):
                parts = [b[1:7] for b in rebuilt if b[0] == c] or [(*o.box, *spots[c, k]) for k, o in enumerate(cells[c]) if (c, k) in spots]
                got = {}
                for ox, oy, w, h, px, py in parts:
                    ys, xs = np.nonzero(area[py:py + h, px:px + w])
                    for a, b in zip(xs, ys):
                        got.setdefault((ox + a, oy + b), (px + a, py + b))
                if got:
                    dots[c] = *np.array(list(got)).T, *np.array(list(got.values())).T
        for (name, c, screen, _), track in where.items():
            if c not in dots:
                continue
            dx, dy, xs, ys = dots[c]
            want, ink = whole[ys, xs, :3].astype(int), mask[ys, xs]
            low = 192 if screen == "A" else 0
            seen_at = []  # (rests, x, y, on the screen, times) of the places where some of it can be seen
            for (x, y), times in track.items():
                sx, sy = dx + x, dy + y
                if pic.kind == "screen":
                    sx, sy = sx % mask.shape[1], sy % mask.shape[0]
                on = (sx >= 0) & (sx < offscreen.WIDE) & (sy >= 0) & (sy < offscreen.HIGH)
                if (ink & on).any():
                    rest = [(a + 2, b) for a, b in times if b - a >= offscreen.HOLD]
                    seen_at.append((bool(rest), sx, sy, on, rest or
                                    [(a + 2 if b - a > 4 else a, b + 2) for a, b in times]))  # the picture comes 2 frames late
            rests = any(s[0] for s in seen_at)
            bests = []
            for rest, sx, sy, on, times in seen_at:
                if rests and not rest or not rests and (ink & on).sum() < 0.9 * ink.sum():
                    continue  # on its way to a place where it rests; or a corner of it, which says nothing about the rest
                got = []
                for f, path in frames.get(name.replace("/", "-").lower(), {}).items():
                    if any(a <= f < b for a, b in times) and shot(path)[low:low + 192].any():  # all black: a fade, or not drawn
                        seen = shot(path)[sy[on] + low, sx[on]]
                        box = tuple(int(v) for v in (sx[on & ink].min(), sy[on & ink].min() + low, sx[on & ink].max(), sy[on & ink].max() + low))
                        got.append((*measure(want[on], ink[on], seen), f, box))
                best = min(got, key=rank, default=None)
                if best:  # and the frames that show it as well as that one
                    best += (tuple(m[2] for m in got if (m[1] < CONTRAST) == (best[1] < CONTRAST) and m[0] <= best[0] + 0.08),)
                bests.append(best)
            if seen_at and not rests:  # it never rests: one place where it can be read is enough
                bests = [min((b for b in bests if b), key=rank, default=None)]
            out += [(pic.id, op.text, name, c, best) for best in bests]
    return out


def sheets(rows, frames):
    """The screens of these texts, original | English, the text framed: work/qa/shotcheck_<n>.png, numbered as in the list."""
    old = story.screenshots(story.SHOTS)
    for p in (gfx.REPO / "work/qa").glob("shotcheck_*.png"):
        p.unlink()
    for n in range(0, len(rows), 21):
        sheet = Image.new("RGB", (3 * 524, 7 * 208), "#404040")
        d = ImageDraw.Draw(sheet)
        for k, (i, text, name, _, (_, _, f, box, _)) in enumerate(rows[n:n + 21]):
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


def find(folder=SHOTS, scenes=()):
    """(jobs, ids of the lettered pictures in no measurable place, screenshots, rows): a row = (picture id, text, shot, cell,
    None or (hidden, contrast, frame, box on the screens, frames that show it as well)) for every place of every text."""
    where, ops, frames = places(), letter.operations(), story.screenshots(folder)
    if not frames:
        sys.exit(f"no screenshots in {folder}: run tools/debug/view.py first (see the top of this file)")
    if old := view.stale(folder)[0]:
        sys.exit(f"{len(old)} shots in {folder} look different in build/ ({' '.join(old[:5])}..): run tools/debug/view.py --stale "
                 "(see the top of this file)")
    jobs, elsewhere = [], []
    for p in {p.id: p for p in gfx.pictures()}.values():
        at = where.get((p.map.lower(), p.tiles.lower()))
        if p.id in ops and (not scenes or set(scenes) & set(p.id.split("/"))):
            if at:
                jobs.append((p, ops[p.id], at, {n: frames[n] for n in {k[0].replace("/", "-").lower() for k in at} if n in frames}))
            else:
                elsewhere.append(p.id)
    return jobs, elsewhere, frames, [r for rows in gfx.for_all(_job, jobs) for r in rows]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("scenes", nargs="*")
    ap.add_argument("--shots", type=type(SHOTS), default=SHOTS)
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--sheets", action="store_true")
    ap.add_argument("--blind", action="store_true")
    a = ap.parse_args()
    jobs, elsewhere, frames, found = find(a.shots, a.scenes)
    fine = {tuple(line.split("\t")[:2]) for line in OK.read_text(encoding="utf-8").splitlines()[1:]} if OK.exists() else set()
    if a.blind:
        print(" ".join(sorted({r[2] for r in found if r[4] is None})))
        return 0
    bad, blind, used = [], 0, set()
    unseen = {(p.id, op.text) for p, texts, *_ in jobs for op in texts if op.op in letter.TEXTS} - {r[:2] for r in found if r[4]}
    for r in found:
        i, text, name, cell, best = r
        if best is None:
            blind += 1  # no screenshot falls into its time, or it is never whole on the screen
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
        _, _, name, cell, (hidden, contrast, f, _, _) = rows[0]
        print(f"{n} {i}\t{name} {f}" + (f" cell {cell}" if cell is not None else "") + f"\thidden {hidden:.0%}, contrast "
              f"{contrast:.0%}\t{len(rows)} of {places_of[i, text]} places\t{text}")
    if not a.scenes:
        for i, text in sorted(fine - used):
            print(f"{OK.name}: {i} {text!r} is not hidden (any more)")
    print(f"{len(jobs)} pictures, {len(found)} places of texts, {len(bad)} hard to read, {len(fine & used)} accepted, "
          f"{blind} without a screenshot")
    for i, text in sorted(unseen):
        print(f"measured nowhere: {i} {text!r}")
    movies = sorted(i for i in elsewhere if "/mv/" in i)
    print(f"not covered: {len(elsewhere) - len(movies)} lettered pictures of menus, and in movies "
          f"{len(movies)} that are only turned, stretched, in multi cells or not drawn in the viewer: {' '.join(movies)}")
    return 1 if bad and not a.all else 0


if __name__ == "__main__":
    sys.exit(main())

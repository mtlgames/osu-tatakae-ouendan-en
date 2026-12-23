"""The script in story order: `script/text.tsv`, one line per picture of script/graphics.tsv, and sheets of its scenes.

  python -X utf8 tools/story.py order            write script/text.tsv again from graphics.tsv, keeping its English
  python -X utf8 tools/story.py sheets [SCENE..] [--from DIR]   work/story/<scene>_<n>.png: screenshots of each scene in
                                                 play order (from work/qa/view_jp, the original's movie shots)

Columns of text.tsv: id, scene (s01.. = stage, m01.. = versus stage, menu, ..), shot (the first movie shot that shows it, with
the frames it is up), jp, en. In both languages ` | ` separates texts that stand apart in the picture; `/` in jp is a
line break of the drawing (English wraps by itself: write none, except ` / ` between the lines of the staff roll). A part
`~` stays as drawn, and so does every id in script/keep_jp.txt.
"""
import argparse
import collections
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw

import gfx
import movies
import omv

REPO = Path(__file__).resolve().parent.parent
TEXT = REPO / "script/text.tsv"
SHOTS = REPO / "work/qa/view_jp"
OUT = REPO / "work/story"
FIELDS = ["id", "scene", "shot", "jp", "en"]
PARTS = ("mov/intro", "seq", "mov/clr", "mov/govr")  # a stage's lists in the order the player sees them


def shown():
    """{row id: [(shot, first frame, last frame)]} from the movie scripts."""
    ids = collections.defaultdict(set)
    for p in gfx.pictures():
        ids[p.map.lower(), p.tiles.lower()].add(p.id)
    out = collections.defaultdict(list)

    def add(key, name, a, b):
        for i in ids.get(key, ()):
            old = out[i]
            if old and old[-1][0] == name and old[-1][2] == a:
                old[-1] = (name, old[-1][1], b)
            else:
                old.append((name, a, b))
    for s in omv.shots().values():
        for y in s.layers:
            tracks = [y.maps, y.tiles, y.numbers[0]]
            times = sorted({k[0] for tr in tracks for k in tr if k[0] < s.length} | {0})
            for a, b in zip(times, times[1:] + [s.length]):
                m, t, on = (omv.at(k, a)[1] if k else "" for k in tracks)
                if m and t and on & 1:
                    add((f"2d/{m}.nscr_".lower(), f"2d/{t}.ncgr_".lower()), s.name, a, b)
        for p in s.sprites:
            on = p.tracks[1] or [(0, 1)]
            for (a, v), (b, _) in zip(on, on[1:] + [(s.length, 0)]):
                if v & 1 and min(b, s.length) > a:
                    add((f"2d/{p.cells}.ncer_".lower(), f"2d/{p.tiles}.ncgr_".lower()), s.name, a, min(b, s.length))
    return out


def play_order():
    """{shot: rank}: the first place in a list, lists in the order of PARTS; shots in no list come last."""
    rank = {}
    lists = movies.lists()

    def key(f):
        part = next((i for i, p in enumerate(PARTS) if f.startswith(p)), len(PARTS))
        return part, "_x" in f, f
    for f in sorted(lists, key=key):
        for name in lists[f]:
            rank.setdefault(name.lower(), len(rank))
    return rank


def scene_of(i):
    m = re.match(r"2d/mv/(\w+)/", i)
    return m[1] if m else "menu"


def rows():
    """[{field: value}] of script/text.tsv."""
    lines = TEXT.read_text(encoding="utf-8").splitlines()
    head = lines[0].split("\t")
    return [dict(zip(head, line.split("\t"), strict=True)) for line in lines[1:]]


def order():
    old = {r["id"]: r["en"] for r in rows()} if TEXT.exists() else {}
    up, rank = shown(), play_order()
    out = []
    for i, _, _, used, jp, _ in gfx.table(gfx.ROWS):
        if used == "no":
            continue
        scene = scene_of(i)
        # a stage's picture may also turn up in another's list: its own shots go first
        best = min(up.get(i, []), key=lambda o: (not o[0].startswith(scene + "/"), rank.get(o[0].lower(), 9e9), o[0], o[1]),
                   default=None)
        shot = f"{best[0]} {best[1]}-{best[2]}" if best else "-"
        place = (rank.get(best[0].lower(), 9e9), best[0], best[1]) if best else (9e9, "~", 0)
        story = not scene.startswith("s") or not scene[1:].isdigit()
        out.append(((story, scene, *place, i), [i, scene, shot, jp, old.pop(i, "")]))
    text = "\n".join("\t".join(r) for r in [FIELDS] + [r for _, r in sorted(out)]) + "\n"
    TEXT.write_text(text, encoding="utf-8", newline="\n")
    print(f"{len(out)} rows; English lost with rows that are gone: {sorted(i for i, en in old.items() if en) or 'none'}")


def screenshots(folder):
    """{shot in lower case: {frame: path}}"""
    out = collections.defaultdict(dict)
    for p in folder.glob("*/v_*.png"):
        m = re.fullmatch(r"v_(.+)_(\d+)", p.stem)
        out[m[1].lower()][int(m[2])] = p
    return out


def moments(up, scenes):
    """{scene: [(shot, frame, [ids first readable there])]}: few frames that together show every row of the scene."""
    rank = play_order()
    by_shot = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in rows():
        if r["shot"] != "-" and r["scene"] in scenes:
            name, span = r["shot"].split(" ")
            a, b = map(int, span.split("-"))
            by_shot[r["scene"]][name].append((a, b, r["id"]))
    out = {}
    for scene, shots in by_shot.items():
        out[scene] = []
        for name in sorted(shots, key=lambda n: (rank.get(n.lower(), 9e9), n)):
            left = sorted(shots[name], key=lambda s: s[1])
            while left:  # the latest moment before the first one goes away shows the most
                a, b, _ = left[0]
                t = a + (b - a) * 3 // 4
                now = [s for s in left if s[0] <= t < s[1]]
                out[scene].append((name, t, [s[2] for s in now]))
                left = [s for s in left if s not in now]
    return out


def sheets(scenes, folder):
    have = screenshots(folder)
    scenes = scenes or sorted({r["scene"] for r in rows()} - {"menu"})
    OUT.mkdir(parents=True, exist_ok=True)
    missing = []
    for scene, shots in moments(shown(), scenes).items():
        for p in OUT.glob(f"{scene}_*.png"):
            p.unlink()
        for n in range(0, len(shots), 10):
            sheet = Image.new("RGB", (5 * 264, 2 * 412), "#404040")
            draw = ImageDraw.Draw(sheet)
            for k, (name, t, _) in enumerate(shots[n:n + 10]):
                x, y = k % 5 * 264, k // 5 * 412
                frames = have.get(name.replace("/", "-").lower())
                draw.text((x + 4, y + 2), f"{name} {t}", fill="#ffff00")
                if not frames:
                    missing.append(name)
                    continue
                with Image.open(frames[min(frames, key=lambda f: abs(f - t))]) as im:
                    sheet.paste(im.convert("RGB"), (x + 4, y + 16))
            sheet.save(OUT / f"{scene}_{n // 10 + 1:02d}.png")
    print(f"{len(list(OUT.glob('*.png')))} sheets in {OUT.relative_to(REPO).as_posix()}; no screenshot of: {sorted(set(missing)) or 'none'}")
    return 1 if missing else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=["order", "sheets"])
    ap.add_argument("scenes", nargs="*")
    ap.add_argument("--from", dest="folder", type=Path, default=SHOTS)
    a = ap.parse_args()
    return order() if a.what == "order" else sheets(a.scenes, a.folder)


if __name__ == "__main__":
    sys.exit(main())

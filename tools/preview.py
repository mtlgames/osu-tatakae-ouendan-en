"""Working views for the lettering (gfx/letters/*.tsv, tools/letter.py).

  python -X utf8 tools/preview.py show SCENE|ID.. [--left]   the pictures of a scene (column `scene` of script/text.tsv)
        enlarged with rulers, Japanese left, English right as soon as it is lettered -> work/preview/<scene>/show_NN.png
        and list.tsv: every picture with its English, its place on the screen and, for sprites, its cells.
        --left: only what is not lettered yet
  python -X utf8 tools/preview.py game SCENE [SHOT..]   builds a ROM with only this scene's letters and plays its shots:
        original and English side by side -> work/preview/<scene>/game_NN.png
  python -X utf8 tools/preview.py warp SCENE PLACE..   the same for screens that are no movie: the places of
        tools/debug/scenes.tsv, e.g. `warp menu options records` -> work/preview/<scene>/warp_<place>.png
  python -X utf8 tools/preview.py check SCENE..   what is not lettered yet, differs from the script or does not fit
  python -X utf8 tools/preview.py pairs           every different lettered picture, one PNG each -> work/qa/pictures/pairs/
        (for the reviewers: tools/review.py pictures)

Needs work/qa/view_jp: view.py --all --hold 0 --every 20 --rom <the original> --out work/qa/view_jp.
"""
import argparse
import concurrent.futures
import functools
import hashlib
import io
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE / "debug"))
import build  # noqa: E402
import gfx  # noqa: E402
import insert  # noqa: E402
import letter  # noqa: E402
import movies  # noqa: E402
import omv  # noqa: E402
import story  # noqa: E402
import view  # noqa: E402
from skill import SKILL  # noqa: E402

REPO = HERE.parent
OUT = REPO / "work/preview"
PAIRS = REPO / "work/qa/pictures/pairs"
PAPER = "#7080a0"
BOOTS = 4  # emulators at once in `game`


def pick(names):
    """[(row, first picture)] of scenes and ids, in story order."""
    rows = [r for r in story.rows() if r["scene"] in names or r["id"] in names]
    lost = set(names) - {r["scene"] for r in rows} - {r["id"] for r in rows}
    if lost:
        sys.exit(f"no such scene or id: {' '.join(sorted(lost))}")
    letter.ONLY = {r["scene"] for r in rows}
    first = {}
    for p in gfx.pictures():
        first.setdefault(p.id, p)
    return [(r, first[r["id"]]) for r in rows]


def rgba(pic, px):
    colours = gfx.decode(pic)[1]
    return Image.fromarray(colours[px], "RGBA")


def lettered(pic, new):
    """The picture letter() made, without what the game doesn't show: the old sprites of rebuilt cells, and what lies
    under another sprite of the same cell (an English plate over the Japanese)."""
    if pic.kind != "cells":
        return rgba(pic, new)
    rebuilt = new.boxes if isinstance(new, insert.Boxes) else []
    whole = np.array(rgba(pic, new.px if rebuilt else new))
    out = np.zeros_like(whole)
    cells = gfx.read_cells(gfx.read(pic.map))
    spots = insert._spots(cells)[0]
    for c, cell in enumerate(cells):
        # (x, y from the cell's centre, w, h, place in the picture), front first
        parts = [b[1:7] for b in rebuilt if b[0] == c] or [(*o.box, *spots[c, k]) for k, o in enumerate(cell) if (c, k) in spots]
        over = np.zeros((1024, 1024), bool)
        for ox, oy, w, h, x, y in parts:
            above = over[oy + 512:oy + 512 + h, ox + 512:ox + 512 + w]
            shows = (whole[y:y + h, x:x + w, 3] > 0) & ~above
            out[y:y + h, x:x + w][shows] = whole[y:y + h, x:x + w][shows]
            above |= shows
    return Image.fromarray(out, "RGBA")


def ruled(im, box, zoom):
    """The part `box` of a picture enlarged, with coordinates of the whole picture along the top and left."""
    x0, y0, x1, y1 = box
    out = Image.new("RGB", ((x1 - x0) * zoom + 26, (y1 - y0) * zoom + 14), "#202020")
    paper = Image.new("RGBA", (x1 - x0, y1 - y0), PAPER)
    paper.alpha_composite(im.crop(box))
    out.paste(paper.convert("RGB").resize((paper.width * zoom, paper.height * zoom), Image.NEAREST), (26, 14))
    d = ImageDraw.Draw(out)
    for x in range(-(-x0 // 8) * 8, x1, 8):
        at = 26 + (x - x0) * zoom
        d.line((at, 9 if x % 16 else 11, at, 14), fill="#ffff00")
        if x % 16 == 0 and at + 18 < out.width:
            d.text((at - 6, 0), str(x), fill="#ffff00")
    for y in range(-(-y0 // 8) * 8, y1, 8):
        at = 14 + (y - y0) * zoom
        d.line((21, at, 26, at), fill="#ffff00")
        if y % 16 == 0:
            d.text((0, at - 5), str(y), fill="#ffff00")
    return out


all_shots = functools.cache(functools.partial(omv.shots, english=True))


def cells_on_screen(pic):
    """Per cell: its box around the sprite's centre, where the PNG shows it, and where the shots put it."""
    cells = gfx.read_cells(gfx.read(pic.map))
    spots = insert._spots(cells)[0]
    where = {}
    name = tuple(n.lower() for n in (pic.map, pic.tiles))
    out = []
    for s in all_shots().values():
        for p in s.sprites:
            if (f"2d/{p.cells}.ncer_".lower(), f"2d/{p.tiles}.ncgr_".lower()) != name:
                continue
            on = p.tracks[1] or [(0, 1)]
            frame = next((k[0] for k in on if k[1] & 1 and k[0] < s.length), None)
            if frame is None:
                continue
            n = omv.at(p.tracks[0], frame)[1] & 0xFF if p.tracks[0] else 0
            x, y = (v >> 12 for v in omv.at(p.tracks[2], s.length)[1:3]) if p.tracks[2] else (0, 0)
            screen = "top" if p.head == 2 else "bottom"
            if p.type:
                out.append(f"moving sprite {n} (its cells: the .NANR file): {s.name} from frame {frame}, {screen} screen, centre {x},{y}")
            else:
                where.setdefault(n, []).append((s.name, frame, screen, x, y))
    out = out[:6]
    for i, cell in enumerate(cells):
        at = [spots[i, k] for k in range(len(cell)) if (i, k) in spots]
        if not at:
            continue
        b = [o.box for o in cell]
        x, y = min(v[0] for v in b), min(v[1] for v in b)
        w, h = max(v[0] + v[2] for v in b) - x, max(v[1] + v[3] for v in b) - y
        text = f"cell {i}: box {x},{y},{w},{h}, in the PNG at {min(a[0] for a in at)},{min(a[1] for a in at)}"
        for shot, frame, screen, cx, cy in where.get(i, [])[:2]:
            text += f"; {shot} frame {frame}: {screen} screen, centre {cx},{cy} = corner {cx + x},{cy + y}"
        out.append(text)
    return out


def side_by_side(r, old, new):
    """Original left, English right (when there is one), with rulers, under the picture's id and English."""
    ink = [b for b in (im.getbbox() for im in (old, new) if im) if b] or [(0, 0, 8, 8)]
    size = [max(old.width, new.width if new else 0), max(old.height, new.height if new else 0)]
    box = (max(min(b[0] for b in ink) - 4, 0), max(min(b[1] for b in ink) - 4, 0),
           min(max(b[2] for b in ink) + 4, size[0]), min(max(b[3] for b in ink) + 4, size[1]))
    zoom = 3 if box[2] - box[0] <= 140 else 2
    parts = [ruled(im, box, zoom) for im in (old, new) if im]
    tile = Image.new("RGB", (max(sum(p.width + 4 for p in parts), 260), parts[0].height + 26), "#404040")
    x = 0
    for p in parts:
        tile.paste(p, (x, 26))
        x += p.width + 4
    d = ImageDraw.Draw(tile)
    d.text((2, 0), r["id"], fill="#ffffff")
    d.text((2, 12), r["en"][:tile.width // 6], fill="#80ff80")
    return tile


def pairs():
    """One PNG per different lettered picture, for the picture review (tools/review.py pictures)."""
    PAIRS.mkdir(parents=True, exist_ok=True)
    text = {r["id"]: r for r in story.rows()}
    done, bad = letter.edits()
    jobs = [(pic, new, text[pic.id]) for pic in gfx.pictures()
            if (new := done.get((pic.kind, pic.map, pic.tiles))) is not None]
    seen, names = set(), set()
    for (pic, _, _), (same, png) in zip(jobs, gfx.for_all(_pair, jobs)):
        if same in seen:
            continue
        seen.add(same)
        name = Path(pic.png).with_suffix("").as_posix().replace("/", "-").replace("~", "_v") + ".png"  # vqa.py: no ~ in ids
        names.add(name)
        (PAIRS / name).write_bytes(png)
    for p in PAIRS.glob("*.png"):
        if p.name not in names:
            p.unlink()
    print("\n".join([*bad, f"{len(names)} different pictures -> {PAIRS.relative_to(REPO).as_posix()}"]))
    return 1 if bad else 0


def _pair(job):
    """(what tells two pictures apart, the PNG): runs in a worker."""
    pic, new, row = job
    old, new = lettered(pic, gfx.decode(pic)[0]), lettered(pic, new)
    out = io.BytesIO()
    tile = side_by_side(row, old, new)
    page = Image.new("RGB", (max(tile.width, 900), tile.height), "#404040")  # vqa.py enlarges narrower ones, one at a time
    page.paste(tile)
    page.save(out, "PNG")
    return hashlib.sha1(f"{old.size}".encode() + old.tobytes() + new.tobytes()).digest(), out.getvalue()


def show(names, left):
    items = pick(names)
    kept = {line.split(" ")[0] for line in (REPO / "script/keep_jp.txt").read_text(encoding="utf-8").splitlines()}
    ops = letter.operations()
    items = [(r, p) for r, p in items if r["id"] not in kept and not (left and r["id"] in ops)]
    folder = OUT / (names[0] if "/" not in names[0] else f"{pick(names)[0][0]['scene']}_ids")
    folder.mkdir(parents=True, exist_ok=True)
    for p in folder.glob("show_*.png"):
        p.unlink()
    boxes = {}
    for line in (REPO / "docs/boxes.tsv").read_text(encoding="utf-8").splitlines()[1:]:
        cols = line.split("\t")
        boxes[cols[0]] = cols[4]
    tiles, listing = [], []
    for r, pic in items:
        old = rgba(pic, gfx.decode(pic)[0])
        new, err = None, ""
        if r["id"] in ops:
            try:
                new = lettered(pic, letter.letter(pic, ops[r["id"]]))
            except gfx.DoesNotFit as e:
                err = f"  !! {e}"
        tiles.append(side_by_side(r, old, new))
        listing.append("\t".join((r["id"], pic.kind, r["en"], boxes.get(r["id"], "") + err)))
        if pic.kind == "cells":
            listing += [f"\t{c}" for c in cells_on_screen(pic)]
    sheets, x, y, high = [[]], 0, 0, 0
    for t in tiles:
        if x and x + t.width > 1560:
            x, y, high = 0, y + high + 6, 0
        if y and y + t.height > 1400:
            sheets.append([])
            x = y = high = 0
        sheets[-1].append((t, x, y))
        x += t.width + 6
        high = max(high, t.height)
    for n, sheet in enumerate(sheets, 1):
        if sheet:
            im = Image.new("RGB", (max(x + t.width for t, x, _ in sheet), max(y + t.height for t, _, y in sheet)), "#000000")
            for t, x, y in sheet:
                im.paste(t, (x, y))
            im.save(folder / f"show_{n:02d}.png")
    (folder / "list.tsv").write_text("\n".join(listing) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(items)} pictures on {len(sheets)} sheets, {(folder / 'list.tsv').relative_to(REPO).as_posix()}")


def game(scene, only):
    ids = {r["id"] for r, _ in pick([scene])}
    done, bad = letter.edits(ids)
    files, unfit = insert.insert(done)
    bad += [f"{k[1]}: {why}" for k, why in unfit]
    print("\n".join(bad))
    folder = OUT / scene
    folder.mkdir(parents=True, exist_ok=True)
    rom = folder / "preview.nds"
    rom.write_bytes(build.build(build.ROM.read_bytes(), {"data/" + n: d for n, d in (files | omv.moved()).items()}))
    lengths = movies.shots()
    want = [(n, t) for n, t, _ in story.moments(None, [scene]).get(scene, []) if not only or n.split("/")[-1] in only]
    names = [n for n in lengths if n in {w[0] for w in want}]
    if not names:
        sys.exit("no movie shots here: menus are looked at by warping (tools/debug/warp.lua)")
    shutil.rmtree(folder / "run", ignore_errors=True)
    holds = {n: min(max(t for m, t in want if m == n) + 21, lengths[n]) for n in names}
    lost = {}
    with concurrent.futures.ThreadPoolExecutor(BOOTS) as pool:  # boots of about the same length
        blocks = [names[i::BOOTS] for i in range(BOOTS) if names[i::BOOTS]]
        for job in [pool.submit(view.view, rom, b, lengths, folder / "run" / str(i), holds, 20) for i, b in enumerate(blocks)]:
            lost.update(job.result())
    rom.unlink()
    print(lost or f"{len(names)} shots played")
    old, new = story.screenshots(story.SHOTS), story.screenshots(folder / "run")
    for p in folder.glob("game_*.png"):
        p.unlink()
    for n in range(0, len(want), 6):
        sheet = Image.new("RGB", (3 * 524, 2 * 404), "#404040")
        d = ImageDraw.Draw(sheet)
        for k, (name, t) in enumerate(want[n:n + 6]):
            x, y = k % 3 * 524, k // 3 * 404
            d.text((x + 4, y + 2), f"{name} {t}", fill="#ffff00")
            for i, shots in enumerate((old, new)):
                frames = shots.get(name.replace("/", "-").lower())
                if frames:
                    with Image.open(frames[min(frames, key=lambda f: abs(f - t))]) as im:
                        sheet.paste(im.convert("RGB"), (x + 2 + i * 260, y + 16))
        sheet.save(folder / f"game_{n // 6 + 1:02d}.png")
    return 1 if bad or lost else 0


def warp(scene, places):
    """The places of tools/debug/scenes.tsv, original beside English: every 50 frames where something changed."""
    ids = {r["id"] for r, _ in pick([scene])}
    done, bad = letter.edits(ids)
    files, unfit = insert.insert(done)
    bad += [f"{k[1]}: {why}" for k, why in unfit]
    print("\n".join(bad))
    folder = OUT / scene
    folder.mkdir(parents=True, exist_ok=True)
    rom = folder / "warp.nds"
    rom.write_bytes(build.build(build.ROM.read_bytes(), {"data/" + n: d for n, d in files.items()}))
    frames = {line.split("\t")[0]: int(line.split("\t")[2])
              for line in (HERE / "debug/scenes.tsv").read_text(encoding="utf-8").splitlines() if line.count("\t") == 2 and line[0] != "#"}
    for p in places:
        shots = []
        for name, r in (("jp", build.ROM), ("en", rom)):
            out = folder / "warp" / p / name
            shutil.rmtree(out, ignore_errors=True)
            run = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/emu.py"), str(r), "--out", str(out), "--script",
                                  str(HERE / "debug/warp.lua"), "--var", f"SCENE='{p}'", "--frames", str(frames[p] + 300),
                                  "--shot-every", "50"], capture_output=True, text=True, encoding="utf-8")
            if run.returncode:
                sys.exit(f"{p}: {run.stdout}{run.stderr}")
            shots.append({f.stem: f for f in sorted(out.glob("f0*.png"))})
        pairs, last = [], None
        for f in sorted(shots[0].keys() & shots[1].keys()):
            pair = [Image.open(s[f]).convert("RGB") for s in shots]
            seen = np.array(pair[1]).astype(int)
            if seen.max() and (last is None or (np.abs(seen - last).max(-1) > 40).mean() > 0.02):
                pairs.append((f, pair))
            last = seen
        pairs = pairs[-9:]
        sheet = Image.new("RGB", (3 * 524, max(-(-len(pairs) // 3), 1) * 404), "#404040")
        for k, (f, pair) in enumerate(pairs):
            x, y = k % 3 * 524, k // 3 * 404
            ImageDraw.Draw(sheet).text((x + 4, y + 2), f"{p} {f}", fill="#ffff00")
            for i, im in enumerate(pair):
                sheet.paste(im, (x + 2 + i * 260, y + 16))
        sheet.save(folder / f"warp_{p}.png")
    rom.unlink()
    print(f"{len(places)} places, {folder.relative_to(REPO).as_posix()}/warp_*.png")
    return 1 if bad else 0


def check(scenes):
    ids = {r["id"] for r, _ in pick(scenes)}
    done, bad = letter.edits(ids)
    bad += [f"{k[1]}: {why}" for k, why in insert.insert(done)[1]]
    bad += letter.unlettered(scenes)
    print("\n".join(bad) or "all lettered, everything fits")
    return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=["show", "game", "warp", "check", "pairs"])
    ap.add_argument("names", nargs="*")
    ap.add_argument("--left", action="store_true")
    a = ap.parse_args()
    if a.what == "pairs":
        return pairs()
    if not a.names:
        ap.error("which scene or id?")
    if a.what == "show":
        return show(a.names, a.left)
    if a.what == "warp":
        return warp(a.names[0], a.names[1:])
    return game(a.names[0], a.names[1:]) if a.what == "game" else check(a.names)


if __name__ == "__main__":
    sys.exit(main())

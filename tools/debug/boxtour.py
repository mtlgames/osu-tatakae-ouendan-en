"""Where is every picture of the script seen in the game? Tours the marker build (tools/marker.py) and measures each box.

  python -X utf8 tools/debug/boxtour.py shots [--again]    play the movie shots that show the pictures (--again: only for the
                                                           pictures not read yet, other shots, whole length)
  python -X utf8 tools/debug/boxtour.py scenes             warp to all scenes, a picture every 20 frames (menus, sprites)
  python -X utf8 tools/debug/boxtour.py more               a song played by itself, extra difficulty, longer waits
  python -X utf8 tools/debug/boxtour.py swaps            backdrops that need a second console, shown in the options screen
  python -X utf8 tools/debug/boxtour.py table            read all screenshots, write docs/boxes.tsv, list what was never
                                                           read
  python -X utf8 tools/debug/boxtour.py check              the width gate (phase 5): fails on a picture without box or shot

Pictures marked `no` under `used` in script/graphics.tsv are never loaded or never shown and have no box.
Screenshots: work/qa/boxtour/; the best one of each picture: work/qa/boxes/<number>.png.
docs/boxes.tsv is what the skill's boxes.py checks: one line per picture (group = its id, @2 = second copy). Its note says
where the box sits: `shows x,y WxH` = the part of the picture on screen, `at x,y` = where that part is on the 256x384 double
screen, `N frames` = the longest time a movie script keeps it up (60 a second), `room N` = tiles its file may hold.
Boxes that turn, shrink or are smaller than 16x8 can't be read by script: script/boxes_seen.tsv lists the ones looked at
by eye (id, shot, what it shows); add to it, never invent a line.
"""
import argparse
import collections
import concurrent.futures
import os
import pathlib
import shutil
import subprocess
import sys

import numpy as np
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import gfx  # noqa: E402
import insert  # noqa: E402
import marker  # noqa: E402
import movies  # noqa: E402
import omv  # noqa: E402
import view  # noqa: E402
from skill import SKILL  # noqa: E402

ROOT = HERE.parent.parent
OUT = ROOT / "work/qa/boxtour"
BEST = ROOT / "work/qa/boxes"
TABLE, SEEN = ROOT / "docs/boxes.tsv", ROOT / "script/boxes_seen.tsv"
ROM = ROOT / "build/marker.nds"
JOBS = 8


def occurrences():
    """{picture number: [(shot, first frame, last frame)]} from the movie scripts."""
    _, first = marker.numbered()
    low = {(m.lower(), t.lower()): n for (m, t), n in first.items()}
    out = collections.defaultdict(list)
    for s in omv.shots().values():
        for y in s.layers:
            tracks = [y.maps, y.tiles, y.numbers[0]]
            times = sorted({k[0] for tr in tracks for k in tr if k[0] < s.length} | {0})
            run = None
            for a, b in zip(times, times[1:] + [s.length]):
                m, t, on = (omv.at(k, a)[1] if k else "" for k in tracks)
                n = low.get((f"2d/{m}.nscr_".lower(), f"2d/{t}.ncgr_".lower())) if m and t and on & 1 else None
                if run and run[0] == n:
                    run[2] = b
                else:
                    run = [n, a, b]
                    if n:
                        out[n].append((s.name, run))
        for p in s.sprites:
            n = low.get((f"2d/{p.cells}.ncer_".lower(), f"2d/{p.tiles}.ncgr_".lower()))
            on = p.tracks[1] or [(0, 1)]
            for (a, v), (b, _) in zip(on, on[1:] + [(s.length, 0)]):
                if n and v & 1 and min(b, s.length) > a:
                    out[n].append((s.name, [n, a, min(b, s.length)]))
    return {n: [(name, a, b) for name, (_, a, b) in o] for n, o in out.items()}


def play(holds, tag, every):
    lengths = movies.shots()
    names = sorted(holds)
    blocks, size = [[]], 0
    for n in names:  # blocks of about equal playing time
        if size > 2200:
            blocks.append([])
            size = 0
        blocks[-1].append(n)
        size += holds[n] + 30
    bad = {}

    def boot(i, names):
        out = OUT / f"{tag}{i:03d}"
        stamp = f"{ROM.stat().st_mtime} {[(n, holds[n]) for n in names]}"  # an interrupted tour goes on where it stopped
        if (out / "done").exists() and (out / "done").read_text() == stamp:
            return {}
        r = view.view(ROM, names, lengths, out, holds, every)
        if not r:
            (out / "done").write_text(stamp)
        return r
    with concurrent.futures.ThreadPoolExecutor(JOBS) as pool:
        jobs = [pool.submit(boot, i, b) for i, b in enumerate(blocks)]
        for j in concurrent.futures.as_completed(jobs):
            bad.update(j.result())
    print(f"{len(names)} shots, {sum(holds.values())} frames in {len(blocks)} boots; not shown: {bad or 'none'}")
    return 1 if bad else 0


def shots(again):
    occ = occurrences()
    if again:
        got = found()
        occ = {n: o for n, o in occ.items() if n not in got}
        holds = {}
        for n, o in occ.items():
            for name, a, b in sorted(o, key=lambda r: a_long(r))[:3]:
                holds[name] = max(holds.get(name, 0), b)
        return play(holds, "again", 5)
    holds = collections.defaultdict(int)
    for n, o in sorted(occ.items(), key=lambda i: len(i[1])):  # the pictures with the least choice first
        def cost(r):
            name, a, b = r
            return max(holds[name], look(a, b)) - holds[name] + (30 if not holds[name] else 0) + (200 if b - a < 30 else 0)
        name, a, b = min(o, key=cost)
        holds[name] = max(holds[name], look(a, b))
    return play(holds, "shot", 15)


def look(a, b):
    """The frame to look at a picture that is up from a to b: in the middle, but not long after it came."""
    return min((a + b) // 2, a + 50) + 1


def a_long(r):
    return r[1] - r[2]


def scenes():
    warp = (HERE / "warp.lua").as_posix()
    return subprocess.run([sys.executable, "-X", "utf8", str(pathlib.Path(SKILL) / "scripts/scene_states.py"), "regen",
                           str(HERE / "scenes.tsv"), "--rom", str(ROM), "--warp", str(HERE / "memlog.lua"), "--var", f"WARP='{warp}'",
                           "--var", "STILLS=20", "--out", str(OUT / "scenes"), "--jobs", str(JOBS), "--resume"], cwd=ROOT).returncode


# Backdrops of wireless play, download play and save errors: one console alone never gets there. Each is loaded in place of
# the options screen's backdrop, so size and place on the layer are the game's, the screen around it isn't.
SWAPPED = ("budeverr cfg_bg1l datadl_bg1 datadl_bg2 datadl_bg3 format2 guide m_stgsel_bc "
           "stgsel_bg_bc stgsel_bg_cc titleDL_02").split()


# Pictures that only a played song, a difficulty or a long wait brings up: folder: (scene, frames, warp.lua options)
MORE = {
    "mode": ("link_mode", 800, {}),
    "song": ("link_pick", 700, {}),
    "hard": ("difficulty_all", 560, {"DIFF": 2}),
    "map_extra": ("map_extra", 460, {}),
    "attract": ("attract", 560, {"STILLS": 10}),
    "spin": ("play_s03", 2500, {"STILLS": 10, "GOD": 1, "HIT": 0, "SPIN": 1}),
    "versus": ("link_start", 2500, {"STILLS": 10, "GOD": 1, "HIT": 0}),
}


def boot(rom, out, scene, frames, options):
    """Runs one scene; returns its log, or None if the run failed or the scene wasn't reached."""
    args = [f"--var={k}={v!r}" for k, v in {"SCENE": scene, "STILLS": 20, **options}.items()]
    r = subprocess.run([sys.executable, "-X", "utf8", str(pathlib.Path(SKILL) / "scripts/emu.py"), str(rom), "--out", str(out), "--script",
                        str(HERE / "warp.lua"), *args, "--frames", str(frames), "--timeout", "110"], cwd=ROOT, capture_output=True, text=True)
    log = out / "log.txt"
    text = log.read_text(encoding="utf-8", errors="replace") if log.exists() else ""
    return text if r.returncode == 0 and f"WARP {scene} " in text else None


def swaps():
    pics = {p.id: p for p in marker.numbered()[0].values()}

    def swap(name):
        p = pics[f"2d/bg/{name}.screen"]
        pairs = " ".join(f"bg/opt_bg1.{e}={f.removeprefix('2d/').removesuffix('_')}"
                         for e, f in (("NSCR", p.map), ("NCGR", p.tiles), ("NCLR", p.palette)))
        return (boot(ROM, OUT / "swap" / name.replace("/", "-"), "options", 360, {"STILLS": 40, "SWAP": pairs}) or "").count("SWAP ") >= 3
    return pooled(swap, SWAPPED)


def more():
    return pooled(lambda name: boot(ROM, OUT / "more" / name, *MORE[name]), list(MORE))


def pooled(run, names):
    with concurrent.futures.ThreadPoolExecutor(5) as pool:
        bad = [name for name, good in zip(names, pool.map(run, names)) if not good]
    print(f"{len(names)} runs; failed: {bad or 'none'}")
    return 1 if bad else 0


def read(path):
    """{picture number: (blocks seen, x, y, w, h on screen, dx, dy or None)}; screen = picture + (dx, dy)."""
    try:
        rgb = np.array(Image.open(path).convert("RGB"))
    except OSError:
        return {}
    out = {}
    assert rgb.shape[0] == 384, path  # the two screens
    for half in range(0, rgb.shape[0], 192):
        blocks = marker.read_blocks(rgb[half:half + 192])
        numbers = collections.Counter(v for _, _, tag, v in blocks if tag == 0)
        for n, c in numbers.items():
            mine = [(x, y) for x, y, tag, v in blocks if tag == 0 and v == n]
            x0, y0 = min(p[0] for p in mine), min(p[1] for p in mine)
            x1, y1 = max(p[0] for p in mine) + 16, max(p[1] for p in mine) + 8
            # block numbers beside this picture's own blocks tell where the picture lies
            near = [(x, y, v) for x, y, tag, v in blocks if tag == 1 and
                    any((abs(x - a), abs(y - b)) in ((16, 0), (0, 8)) for a, b in mine)]
            if n not in out or c > out[n][0]:
                out[n] = c, x0, y0 + half, x1 - x0, y1 - y0, near
    return out


def _read_all(paths):
    return [(str(p), read(p)) for p in paths]


def found():
    """{picture number: [(blocks, shot path, x, y, w, h, near)], best first}, cached per folder."""
    paths = [p for p in sorted(OUT.rglob("*.png")) if p.name[:2] in ("v_", "s_")]
    # a tilted or covered block can read as another valid number: believe it only in a shot whose script shows it
    by_script = {n: {name.replace("/", "-") for name, _, _ in o} for n, o in occurrences().items()}
    chunks = [paths[i:i + 60] for i in range(0, len(paths), 60)]
    out = collections.defaultdict(list)
    with concurrent.futures.ProcessPoolExecutor(max(1, (os.cpu_count() or 2) // 2)) as pool:
        for part in pool.map(_read_all, chunks):
            for p, r in part:
                name = pathlib.Path(p).stem
                for n, (c, *rest) in r.items():
                    if name[0] == "s" and c >= (3 if n in by_script else 1) or name[2:].rsplit("_", 1)[0] in by_script.get(n, ()):
                        out[n].append((c, p, *rest))
    pics, _ = marker.numbered()
    out = {n: v for n, v in out.items() if n in pics}
    return {n: sorted(v, key=lambda r: -r[0])[:5] for n, v in out.items()}


def text_lines():
    """The script as boxes.py reads it: every picture is a group of its own."""
    rows = {r[0]: r for r in gfx.table(gfx.ROWS)}
    names = [(p.png.removesuffix(".png"), rows[p.id][4]) for p in marker.numbered()[0].values() if rows[p.id][3] != "no"]
    return "".join(f"{n}\t{n}\t{jp}\t\n" for n, jp in names)


def table():
    pics, _ = marker.numbered()
    got, occ = found(), occurrences()
    rows = {r[0]: r for r in gfx.table(gfx.ROWS)}
    room = {(u.map, u.tiles): u.room for u in insert.users()}
    seen = {r[0]: r for r in gfx.table(SEEN)} if SEEN.exists() else {}
    BEST.mkdir(parents=True, exist_ok=True)
    lines, missing, unused = [], [], 0
    for n, p in pics.items():
        if rows[p.id][3] == "no":  # never loaded or never shown (graphics.tsv says why): it must not turn up either
            assert n not in got, f"{p.id} is marked unused, but seen in {got[n][0][1]}"
            unused += 1
            continue
        name = p.png.removesuffix(".png")
        jp = rows[p.id][4]
        times = [b - a for _, a, b in occ.get(n, [])]
        extra = (f", {max(times)} frames" if times else "") + (f", room {room[p.map, p.tiles]}" if p.kind != "tex" else "")
        if n in got:
            c, path, x, y, w, h, near = got[n][0]
            shot = BEST / f"{n:04d}.png"
            shutil.copyfile(path, shot)
            where = ""
            if p.kind == "screen" and near:
                pw = gfx.read_screen(gfx.read(p.map)).w
                votes = collections.Counter((bx - v % (pw // 16) * 16, by - v // (pw // 16) * 8) for bx, by, v in near)
                (dx, dy), _ = votes.most_common(1)[0]
                where = f"shows {x - dx},{y % 192 - dy} {w}x{h} "
            if (OUT / "swap") in pathlib.Path(path).parents:
                extra += ", swapped into the options screen"
            lines.append(f"{name}\tpx\t{w}\t{shot.relative_to(ROOT).as_posix()}\t{where}at {x},{y} {w}x{h}{extra}")
        elif name in seen:
            lines.append(f"{name}\tpx\t{seen[name][2]}\t{seen[name][1]}\tby eye: {seen[name][3]}{extra}")
        else:
            missing.append((n, name, rows[p.id][1], len(times), jp[:30]))
    TABLE.write_text("# group\twrap\tline_max\tshot\tnote\n" + "\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    (OUT / "missing.tsv").write_text("".join("\t".join(map(str, m)) + "\n" for m in missing), encoding="utf-8", newline="\n")
    print(f"{len(lines)} of {len(pics) - unused} boxes measured ({unused} unused pictures left out); "
          f"{len(missing)} missing: work/qa/boxtour/missing.tsv")
    return 1 if missing else 0


def check():
    """The skill's width gate: every picture the game uses has a measured box, and its shot exists."""
    text = ROOT / "work/text.tsv"
    text.write_text(text_lines(), encoding="utf-8", newline="\n")
    return subprocess.run([sys.executable, "-X", "utf8", str(pathlib.Path(SKILL) / "scripts/boxes.py"), str(text), str(TABLE),
                           "--root", str(ROOT)]).returncode


def main():
    ap =argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("shots", "scenes", "more", "swaps", "table", "check"))
    ap.add_argument("--again", action="store_true")
    a = ap.parse_args()
    return shots(a.again) if a.cmd == "shots" else {"scenes": scenes, "more": more, "swaps": swaps, "table": table, "check": check}[a.cmd]()


if __name__ == "__main__":
    sys.exit(main())

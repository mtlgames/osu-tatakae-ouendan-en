"""The QA tour (phase 8): the build and the original in the same places, as contact sheets for the reviewers.

  python -X utf8 tools/tour.py run [PART..]    warp both ROMs through RUNS below (menus, wireless, stage flow, swapped backdrops,
                                               edited saves, whole songs); a run is skipped while the script and the
                                               files of the ROM that it loads stay the same (tools/fresh.py)
  python -X utf8 tools/tour.py sheets          contact sheets work/qa/tour/<group>/<name>.png and, same names, the original's in
                                               work/qa/tour_jp/; also the coverage logs in work/qa/cover/
  python -X utf8 tools/tour.py cover           textcover.py: every picture with text was on one of the sheets' scenes, or is
                                               waived in docs/text_unshown.tsv
  python -X utf8 tools/tour.py boxes           are the words of the buttons in script/centred.tsv centred?
  python -X utf8 tools/tour.py review [--passes 2] [--jobs 6] [PART..]    manifest, verdicts by the review agent
                                               (docs/visual-qa-brief.md); prints the issues
  python -X utf8 tools/tour.py check           phase 8's check: smoke, verdicts, coverage, buttons

PART: only runs or sheets with this in the name. The movie sheets come from the screenshots of tools/shotcheck.py (command at
its top; take them first): for every shot the fewest frames that show each of its texts at its best. `sheets` needs them.
Sheets: two moments side by side at double size (songs and shots without lettering: more, at the game's size).
"""
import argparse
import collections
import hashlib
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

REPO = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(REPO / "tools"), str(REPO / "tools/debug")]
import boxtour  # noqa: E402
import fresh  # noqa: E402
import gfx  # noqa: E402
import letter  # noqa: E402
import marker  # noqa: E402
import movies  # noqa: E402
import save  # noqa: E402
import shotcheck  # noqa: E402
import story  # noqa: E402
import view  # noqa: E402
from skill import SCRIPTS  # noqa: E402

sys.path.append(SCRIPTS)
import pool  # noqa: E402

QA = REPO / "work/qa"
RAW, OUT, COVER, SAVES = QA / "tour_run", {"en": QA / "tour", "jp": QA / "tour_jp"}, QA / "cover", REPO / "work/saves"
ROMS = {"en": view.ROM, "jp": next((REPO / "rom").glob("*.nds"))}
AGENT = "claude:claude-opus-5-6:high"
WAIVED, CENTRED = REPO / "docs/text_unshown.tsv", REPO / "script/centred.tsv"
SONG = 17000  # frames that the longest song with its result screen stays under


def scene_rows():
    lines = (REPO / "tools/debug/scenes.tsv").read_text(encoding="utf-8").splitlines()
    for line in lines:
        if line and line[0] != "#":
            name, flag, frames = line.split("\t")
            at, value = flag.split("=")
            yield name, {"SCENE_FLAG": int(at, 16), "SCENE_VAL": int(value, 16)}, int(frames)


def runs():
    """{group/name: (scene, frames, options of warp.lua and tourlog.lua, save or None, moments to pick)}"""
    out = {}
    for name, flag, frames in scene_rows():
        group = "wireless" if name.startswith(("link", "dl_", "ram")) else "flow" if re.search(r"_s\d\d$|over|lose", name) else "menus"
        out[f"{group}/{name}"] = name, frames + 300, {**flag, "SETTLE": 400, "STILLS": 20}, None, 4
    for name, (scene, frames, options) in boxtour.MORE.items():
        out[f"more/{name}"] = scene, frames, {"STILLS": 20, **options}, None, 6
    pics = {p.id: p for p in gfx.pictures()}
    for name in boxtour.SWAPPED:
        p = pics[f"2d/bg/{name}.screen"]
        pairs = " ".join(f"bg/opt_bg1.{e}={f.removeprefix('2d/').removesuffix('_')}"
                         for e, f in (("NSCR", p.map), ("NCGR", p.tiles), ("NCLR", p.palette)))
        out[f"swapped/{name}"] = "options", 360, {"STILLS": 40, "SWAP": pairs}, None, 1
    for case in save.CASES:
        for scene in ("records", "rank", "difficulty", "map_0", "map_extra"):
            out[f"saves/{case.removeprefix('stress_')}_{scene}"] = scene, 900, {"STILLS": 40}, case, 2
    for scene in ("link_host_coop", "link_host_vs", "link_join_coop", "link_join_vs", "link_result_coop", "link_result_vs"):
        out[f"names/{scene}"] = scene, 1200, {"STILLS": 40, "NAMECHAR": ord("W")}, None, 2
    # Songs that play themselves to the result screen, for what is laid over them (score, combo, marks, spinners) and the way out.
    # A sample: the interface is the same in all, and the story in every song is on the movie sheets, shot by shot.
    # good = 300s on normal; bad = 50s with little life on hard, so the sad scenes come; extra = the cheerleaders
    end = {"UNTIL": 0x105, "STAY": 500, "STILLS": 60}
    for s in (1, 8, 15):
        out[f"songs/s{s:02d}_good"] = f"play_s{s:02d}", SONG, {**end, "HIT": 0, "SPIN": 1}, None, 12
    for s in (5, 11):
        out[f"songs/s{s:02d}_bad"] = f"play_s{s:02d}", SONG, {**end, "HIT": 2, "LIFE": 12, "DIFF": 2}, None, 12
    out["songs/s03_extra"] = "play_s03", SONG, {**end, "HIT": 1, "SPIN": 1, "DIFF": 3}, None, 12
    out["songs/tutorial"] = "tutorial", 6000, {"HIT": 0, "SPIN": 1, "STILLS": 60}, None, 12
    for s in (0, 3):
        out[f"songs/versus_{s + 1}"] = "link_start", SONG, {"UNTIL": 0x89, "STAY": 500, "STILLS": 60, "HIT": 0, "GOD": 1, "STAGE": s}, None, 12
    out["songs/coop"] = "link_play_coop", SONG, {"UNTIL": 0x89, "STAY": 500, "STILLS": 60, "HIT": 0, "GOD": 1}, None, 12
    return out


def wanted(names, parts):
    return [n for n in names if not parts or any(p in n for p in parts)]


def run(parts):
    save.write_cases(SAVES)
    todo, sums = runs(), {k: hashlib.sha1(r.read_bytes()).hexdigest() for k, r in ROMS.items()}
    lua = b"".join((REPO / "tools/debug" / f).read_bytes() for f in ("warp.lua", "tourlog.lua"))
    warp = (REPO / "tools/debug/warp.lua").as_posix()

    def folder(n):
        return RAW / n

    def start(n):
        lang, name = n.split("/", 1)
        scene, frames, options, sav, _ = todo[name]
        shutil.rmtree(folder(n), ignore_errors=True)
        folder(n).mkdir(parents=True)
        given = [f"--var={k}={v!r}" for k, v in {"WARP": warp, "SCENE": scene, **options}.items()]
        # emu.py's own limit starts when it gets one of the machine's emulator slots; the outer one also covers the wait
        code = pool.run_cmd([sys.executable, "-X", "utf8", f"{SCRIPTS}/emu.py", str(ROMS[lang]), "--out", str(folder(n)), "--frames",
                             str(frames), "--script", str(REPO / "tools/debug/tourlog.lua"), *given, "--timeout", "400",
                             *(["--sav", str(SAVES / f"{sav}.dsv")] if sav else [])], str(folder(n)) + ".log", 3600)
        log = text(folder(n) / "log.txt")
        if code or f"WARP {scene} " not in log and scene != "title":
            return code or 5
        return 6 if "SCENE_FLAG" in options and "SCENE_OK" not in log or "UNTIL" in options and "UNTIL_OK" not in log else 0

    def key(n, rom):
        return hashlib.sha1(lua + (rom + repr(todo[n.split("/", 1)[1]])).encode()).hexdigest()

    now = {lang: fresh.parts(str(r)) for lang, r in ROMS.items()}  # also remembers this build for the next one

    def current(n):
        """Made by the same script on this ROM, or on an earlier build whose files it loaded are still the same."""
        mark = text(folder(n) / "done").strip()
        if mark == key(n, sums[n[:2]]):
            return True
        for old in fresh.FOLDER.glob("*.json"):
            if mark == key(n, old.stem):
                return not fresh.stale_run(text(folder(n) / "log.txt"), fresh.known(old.stem), now[n[:2]])
        return False

    names = [f"{lang}/{n}" for n in wanted(todo, parts) for lang in ROMS]
    due = [n for n in names if not current(n)]
    got = pool.run_pool(due, start, workers=9, cost=lambda n: todo[n.split("/", 1)[1]][1], marker=lambda n: folder(n) / "done",
                        key=lambda n: key(n, sums[n[:2]]))
    bad = {n: r for n, r in got.items() if r.startswith("FAIL")}
    print(f"{len(names)} runs, {len(names) - len(due)} of them still current; failed: {bad or 'none'}")
    return 1 if bad else 0


def text(path):
    return path.read_text(encoding="utf-8", errors="replace") if path.exists() else ""


def stills(folder):
    return {int(p.stem[2:]): p for p in folder.glob("s_*.png")}


def pick(paths, n, even):
    """n frames of {frame: path}, the last one always: spread evenly, or those that differ most from each other."""
    small = {}
    for f, p in sorted(paths.items()):
        with Image.open(p) as im:
            a = np.asarray(im.convert("L").resize((64, 96), Image.Resampling.BOX), dtype=np.int16)
        if a.std() > 6:  # not a fade
            small[f] = a
    frames = sorted(small)
    if not frames:
        return [max(paths)] if paths else []
    if even:
        return [frames[round(i * (len(frames) - 1) / (n - 1))] for i in range(n)] if len(frames) > n else frames
    got = [frames[-1]]
    while len(got) < n:
        far = {f: min(np.abs(small[f] - small[g]).mean() for g in got) for f in frames}
        f = max(far, key=far.get)
        if far[f] < 2.5:
            break
        got.append(f)
    return sorted(got)


def nearest(paths, f):
    return paths[min(paths, key=lambda g: abs(g - f))] if paths else None


def draw(target, moments, cols, zoom):
    """moments: [(label, screenshot or None)] onto one sheet"""
    w, h = 256 * zoom + 6, 384 * zoom + 18
    sheet = Image.new("RGB", (cols * w, -(-len(moments) // cols) * h), "#303848")
    d = ImageDraw.Draw(sheet)
    for i, (label, path) in enumerate(moments):
        x, y = i % cols * w, i // cols * h
        d.text((x + 3, y + 2), label[:42 * zoom], fill="#ffff00")
        if path:
            with Image.open(path) as im:
                sheet.paste(im.convert("RGB").resize((256 * zoom, 384 * zoom), Image.Resampling.NEAREST), (x + 3, y + 15))
            d.line((x + 3, y + 15 + 192 * zoom, x + 2 + 256 * zoom, y + 15 + 192 * zoom), fill="#00a0ff")
    target.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(target)


def movie_moments():
    """({shot: [frames that show its texts]}, {picture id: is it on one of them}) from the screenshots of shotcheck.py."""
    _, _, frames, rows = shotcheck.find()
    up = story.shown()
    good = collections.defaultdict(list)
    for i, _, shot, _, best in rows:
        if best:
            good[shot].append((i, set(best[4])))
    lettered, seen = set(letter.operations()), {i for i, _, _, _, best in rows if best}
    for i in sorted(lettered - seen):  # turned, stretched, in multi cells: three moments of its longest time
        for shot, a, b in sorted(up.get(i, ()), key=lambda r: r[1] - r[2])[:1]:
            have = frames.get(shot.replace("/", "-").lower(), {})
            for q in (1, 2, 3):
                near = min(have, key=lambda f: abs(f - (a + (b - a) * q // 4)), default=None)
                if near is not None and a - 10 <= near <= b + 10:
                    good[shot].append((i, {near}))
                    seen.add(i)
    out = {}
    for shot, texts in good.items():
        left, out[shot] = list(texts), []
        while left:
            f = max(sorted(set().union(*(s for _, s in left))), key=lambda f: sum(f in s for _, s in left))
            out[shot].append(f)
            left = [t for t in left if f not in t[1]]
        out[shot].sort()
    return out, seen, frames


def movie_sheets(emit):
    moments, seen, frames = movie_moments()
    old, rank = story.screenshots(story.SHOTS), story.play_order()
    by_scene, plain = collections.defaultdict(list), []
    names = {s.replace("/", "-").lower(): s for s in movies.shots()}
    shown = {s.lower(): f for s, f in moments.items()}
    for key, shot in sorted(names.items(), key=lambda n: (rank.get(n[1].lower(), 9e9), n[1])):
        have = frames.get(key)
        if not have or shot in shotcheck.NOT_DRAWN:
            continue
        if fs := shown.get(shot.lower()):
            by_scene[shot.split("/")[0]] += [(f"{shot} {f}", have[f], nearest(old.get(key), f)) for f in fs]
        else:
            f = min(have, key=lambda f: abs(f - max(have) * 0.6))
            plain.append((f"{shot} {f}", have[f], nearest(old.get(key), f)))
    for scene, m in by_scene.items():
        emit(f"movies/{scene}", m, 2, 2, 1)
    emit("plain/shots", plain, 4, 1, 2)
    return seen


def cover_logs(seen):
    """work/qa/cover/<run>/log.txt with a TEXT line per picture the run loaded, and build/strings.tsv, for textcover.py."""
    pics, _ = marker.numbered()
    rows = {r[0]: r for r in gfx.table(gfx.ROWS)}
    use = {n: p for n, p in pics.items() if rows[p.id][3] != "no"}
    (REPO / "build/strings.tsv").write_text("".join(f"{p.png.removesuffix('.png')}\t{n:x}\n" for n, p in use.items()),
                                            encoding="utf-8", newline="\n")
    shutil.rmtree(COVER, ignore_errors=True)
    kept = {i for i, _ in rows.items()} - set(letter.operations())
    up = story.shown()
    logs = {"movies": [n for n, p in use.items() if p.id in seen or p.id in kept and up.get(p.id)]}
    for name in runs():
        files = {line.split(" ", 1)[1].removeprefix("data/").lower() for line in text(RAW / "en" / name / "log.txt").splitlines()
                 if line.startswith(("FILE ", "TEX "))}
        bare = {Path(f).stem for f in files}
        logs[name] = [n for n, p in use.items() if (p.tiles.lower() in files and p.map.lower() in files if p.kind != "tex"
                                                    else Path(p.tiles).stem.lower() in bare)]
    for name, numbers in logs.items():
        (COVER / name).mkdir(parents=True)
        (COVER / name / "log.txt").write_text("".join(f"TEXT {n:x}\n" for n in numbers), encoding="utf-8", newline="\n")


def sheets():
    made = {lang: set() for lang in OUT}

    def emit(name, moments, cols, zoom, lines):
        size = cols * lines
        for i in range(0, len(moments), size):
            part = moments[i:i + size]
            end = f"_{i // size + 1:03d}" if len(moments) > size else ""
            for lang, k in (("en", 1), ("jp", 2)):
                draw(OUT[lang] / f"{name}{end}.png", [(m[0], m[k]) for m in part], cols, zoom)
                made[lang].add(OUT[lang] / f"{name}{end}.png")
    missing = []
    for name, (*_, n) in runs().items():
        en, jp = stills(RAW / "en" / name), stills(RAW / "jp" / name)
        if not en or not jp:
            missing.append(name)
            continue
        song = name.startswith("songs/")
        moments = [(f"{name} {f}", en[f], jp.get(f) or nearest(jp, f)) for f in pick(en, n, song)]
        emit(name, moments, *((3, 1, 2) if song else (2, 2, 1)))
    if missing:
        print(f"no screenshots (tour.py run): {' '.join(missing)}")
        return 1
    seen = movie_sheets(emit)
    for lang, paths in made.items():  # sheets of an earlier tour that no longer exist
        for p in OUT[lang].rglob("*.png"):
            if p not in paths:
                p.unlink()
    cover_logs(seen)
    count = collections.Counter(p.parent.name for p in made["en"])
    print(f"{len(made['en'])} sheets: {', '.join(f'{k} {v}' for k, v in sorted(count.items()))}")
    return 0


def tool(script, *args):
    return subprocess.run([sys.executable, "-X", "utf8", f"{SCRIPTS}/{script}", *map(str, args)], cwd=REPO).returncode


def cover():
    return tool("textcover.py", COVER, REPO / "build/strings.tsv", "--waive", WAIVED)


def centred():
    """[(run, x,y,w,h inside one button, ink R,G,B, what)] of script/centred.tsv"""
    return [line.split("\t") for line in CENTRED.read_text(encoding="utf-8").splitlines() if line and line[0] != "#"]


def boxes():
    """The skill's inkbox.py on every centred button, in the last screenshot of its run; the original's margins beside it."""
    bad = 0
    for name, rect, ink, what in centred():
        got = {}
        for lang in ROMS:
            shots = stills(RAW / lang / name)
            r = subprocess.run([sys.executable, "-X", "utf8", f"{SCRIPTS}/inkbox.py", str(shots[max(shots)]), rect, "--ink", ink, "--diff", "60"],
                               capture_output=True, text=True)
            got[lang] = r.returncode, (r.stdout.strip().split("): ")[-1] or r.stderr.strip()[-200:])
        bad += got["en"][0] != 0
        print(f"{'BAD' if got['en'][0] else 'ok '} {name} {what}: {got['en'][1]}   (original: {got['jp'][1]})")
    return 1 if bad else 0


def review(parts, passes, jobs):
    manifest, verdicts, chunks = QA / "manifest.tsv", QA / "verdicts", QA / "chunks"
    if tool("qa_gate.py", "init", manifest, OUT["en"], "--glob", "*.png", "--build", view.ROM.relative_to(REPO)):
        return 1
    shutil.rmtree(chunks, ignore_errors=True)
    tool("qa_gate.py", "todo", manifest, verdicts, "--size", 48, "--out-dir", chunks)
    files = []
    for f in sorted(chunks.glob("*.txt")):
        rows = [r for r in f.read_text(encoding="utf-8").splitlines() if not parts or any(p in r.split("\t")[0] for p in parts)]
        if rows:
            f.write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")
            files.append(f)
    if not files:
        print("every sheet has a current verdict")
        return 0
    return tool("vqa.py", AGENT, *files, "--verdicts", verdicts, "--brief", "docs/visual-qa-brief.md", "--glossary", "glossary.md",
                "--jp", OUT["jp"], "--jobs", jobs, "--passes", passes)


def check():
    """Phase 8's check: smoke, a verdict for every sheet of the build as it is now, every picture shown, buttons centred."""
    smoke = tool("emu.py", view.ROM, "--out", QA / "smoke", "--route", REPO / "tools/routes/boot.txt", "--smoke")
    gate = tool("qa_gate.py", "check", QA / "manifest.tsv", QA / "verdicts", "--polish", REPO / "docs/polish.md")
    codes = {"smoke": smoke, "verdicts": gate, "coverage": cover(), "centred buttons": boxes()}
    print("PASS" if not any(codes.values()) else f"FAIL: {', '.join(k for k, c in codes.items() if c)}")
    return 1 if any(codes.values()) else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("run", "sheets", "cover", "boxes", "review", "check"))
    ap.add_argument("parts", nargs="*")
    ap.add_argument("--passes", type=int, default=1)
    ap.add_argument("--jobs", type=int, default=6)
    a = ap.parse_args()
    if a.cmd == "review":
        return review(a.parts, a.passes, a.jobs)
    return run(a.parts) if a.cmd == "run" else {"sheets": sheets, "cover": cover, "boxes": boxes, "check": check}[a.cmd]()


if __name__ == "__main__":
    sys.exit(main())

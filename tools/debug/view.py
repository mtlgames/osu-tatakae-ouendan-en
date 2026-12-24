"""Shot viewer: show any movie shots by name in the game's own player (all the game's text is drawn in these shots).

    python -X utf8 tools/debug/view.py s01/OP_01 "s05/IN_*" [--hold 0] [--every 30] [--out work/qa/view]
    python -X utf8 tools/debug/view.py --all --hold 10

Names and wildcards as in `tools/movies.py --list`. --hold: frames of each shot to play, 0 = the whole shot. Pictures:
OUT/<block>/v_<shot>_<frame of the shot>.png, --every frames apart plus the last; <block>/rom.sha1 = the ROM they show. A
second run into the same OUT needs its own --tag, which goes before the block numbers. After a new build, --stale takes only the
shots again that load a file it changed. Exit 1 lists every shot that did not
open, or whose length in the game is not the length in its file. Needs `tools/nitro.py unpack`.
"""
import argparse
import concurrent.futures
import fnmatch
import hashlib
import pathlib
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.append(str(HERE.parent))
import fresh  # noqa: E402
import movies  # noqa: E402
from skill import SKILL  # noqa: E402

ROOT = HERE.parent.parent
ROM = ROOT / "build/osu-tatakae-ouendan_en.nds"
LOAD = 60                     # frames allowed for loading one shot (about 25 used)
# In no play list, and their picture files are not on the cartridge: loading one crashes the game. --all leaves them out.
BROKEN = {"s02/ct06_1", "test"}


def view(rom, names, lengths, out, hold, every):
    """Show names in one boot; hold = frames of each, or {name: frames}. Returns {name: what went wrong}."""
    for n in names:  # they end up inside a quoted Lua string
        if not re.fullmatch(r"[A-Za-z0-9_/]+", n):
            sys.exit(f"odd shot name: {n!r}")
    holds = hold if isinstance(hold, dict) else {n: hold for n in names}
    frames = 900 + sum(LOAD + min(holds[n] or lengths[n], lengths[n]) for n in names)
    for old in out.glob("v_*.png"):  # another block's pictures, or another build's
        old.unlink()
    out.mkdir(parents=True, exist_ok=True)
    (out / "rom.sha1").write_text(hashlib.sha1(pathlib.Path(rom).read_bytes()).hexdigest() + "\n", encoding="utf-8")
    view_list = " ".join(f"{n}:{holds[n]}" for n in names)
    p = subprocess.run([sys.executable, "-X", "utf8", str(pathlib.Path(SKILL) / "scripts/emu.py"), str(rom), "--out", str(out),
                        "--script", str(HERE / "warp.lua"), "--var", f"VIEW='{view_list}'",
                        "--var", f"EVERY={every}", "--frames", str(frames), "--timeout", str(60 + frames // 20)],
                       cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    log = (out / "log.txt").read_text("utf-8", "replace") if (out / "log.txt").exists() else ""
    shown = {m[1]: int(m[2]) for m in re.finditer(r"^SHOWN (\S+) length (\d+)", log, re.M)}
    bad = {n: f"not shown (emu.py exit {p.returncode}, {out})" for n in names if n not in shown}
    bad.update({n: f"length {t} in the game, {lengths[n]} in the file" for n, t in shown.items() if t != lengths[n]})
    if p.returncode and not bad:
        bad[names[-1]] = f"emu.py exit {p.returncode} ({out})"
    return bad


def stale(folder, rom=ROM):
    """(names of the shots in folder whose pictures no longer show what `rom` would, those pictures)"""
    now, names, gone = fresh.parts(str(rom)), set(), []
    real = {n.replace("/", "-"): n for n in fresh.shot_files()}
    for block in sorted({p.parent for p in folder.glob("*/v_*.png")}):
        mark = block / "rom.sha1"
        old = fresh.known(mark.read_text(encoding="utf-8").strip()) if mark.exists() else {}
        by_shot = {}
        for p in block.glob("v_*.png"):
            by_shot.setdefault(real[p.stem[2:].rsplit("_", 1)[0]], []).append(p)
        for n in fresh.stale_shots(by_shot, old, now):
            names.add(n)
            gone += by_shot[n]
    return sorted(names), gone


def pick(patterns, lengths):
    names = []
    for pat in patterns:
        hit = fnmatch.filter(lengths, pat)
        if not hit:
            sys.exit(f"no shot named {pat} (tools/movies.py --list)")
        names += [n for n in hit if n not in names]
    return names


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("shots", nargs="*")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--hold", type=int, default=60)
    ap.add_argument("--every", type=int, default=30)
    ap.add_argument("--rom", type=pathlib.Path, default=ROM)
    ap.add_argument("--out", type=pathlib.Path, default=ROOT / "work/qa/view")
    ap.add_argument("--jobs", type=int, default=10)
    ap.add_argument("--block", type=int, default=50, help="shots per boot")
    ap.add_argument("--stale", action="store_true", help="only the shots in OUT that a newer build changed: removes and retakes them")
    ap.add_argument("--tag", default="", help="before the block numbers, so that a second run adds to the first")
    a = ap.parse_args()
    lengths = movies.shots()
    if not lengths:
        sys.exit("no shots: run tools/nitro.py unpack")
    if not (a.all or a.shots or a.stale):
        ap.error("give shot names, --all or --stale")
    names = [n for n in lengths if n not in BROKEN] if a.all else pick(a.shots, lengths)
    sha1 = hashlib.sha1(a.rom.read_bytes()).hexdigest()
    fresh.parts(str(a.rom))  # remembers this build, to tell later which pictures still hold
    if a.stale:
        names, gone = stale(a.out, a.rom)
        for p in gone:
            p.unlink()
        a.tag += sha1[:6] + "_"  # folders of their own beside those that stay
        if not names:
            print("every shot is current")
            return 0
    blocks = [names[i:i + a.block] for i in range(0, len(names), a.block)]
    bad = {}
    with concurrent.futures.ThreadPoolExecutor(a.jobs) as pool:
        for r in pool.map(lambda b: view(a.rom.resolve(), b[1], lengths, a.out.resolve() / f"{a.tag}{b[0]:02d}", a.hold, a.every),
                          enumerate(blocks)):
            bad.update(r)
    print(f"{len(names) - len(bad)}/{len(names)} shots shown -> {a.out}")
    if a.all:
        print("left out, their pictures are not on the cartridge:", ", ".join(sorted(BROKEN)))
    for n, why in bad.items():
        print("MISS", n, why)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

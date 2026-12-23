"""Shot viewer: show any movie shots by name in the game's own player (all the game's text is drawn in these shots).

    python -X utf8 tools/debug/view.py s01/OP_01 "s05/IN_*" [--hold 0] [--every 30] [--out work/qa/view]
    python -X utf8 tools/debug/view.py --all --hold 10

Names and wildcards as in `tools/movies.py --list`. --hold: frames of each shot to play, 0 = the whole shot. Pictures:
OUT/<block>/v_<shot>_<frame of the shot>.png, --every frames apart plus the last. Exit 1 lists every shot that did not
open, or whose length in the game is not the length in its file. Needs `tools/nitro.py unpack`.
"""
import argparse
import concurrent.futures
import fnmatch
import pathlib
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.append(str(HERE.parent))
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
    a = ap.parse_args()
    lengths = movies.shots()
    if not lengths:
        sys.exit("no shots: run tools/nitro.py unpack")
    if not (a.all or a.shots):
        ap.error("give shot names or --all")
    names = [n for n in lengths if n not in BROKEN] if a.all else pick(a.shots, lengths)
    blocks = [names[i:i + a.block] for i in range(0, len(names), a.block)]
    bad = {}
    with concurrent.futures.ThreadPoolExecutor(a.jobs) as pool:
        for r in pool.map(lambda b: view(a.rom.resolve(), b[1], lengths, a.out.resolve() / f"{b[0]:02d}", a.hold, a.every),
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

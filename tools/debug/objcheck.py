"""Do sprite pictures that grew run into their neighbours? Several screens load them to fixed places in sprite memory.

    python -X utf8 tools/debug/objcheck.py [SCENE..] [--jobs 4]     scenes of tools/debug/scenes.tsv, default all (about 10 minutes)

Plays each scene in the original and in build/ with objlog.lua and compares the blocks written to sprite memory. Exit 1
lists every pair of blocks that lies apart in the original and overlaps in the build, every block that starts where no
sprite can point to, and every scene whose blocks don't come in the same order. Logs: work/qa/obj/<jp|en>/<scene>/log.txt.
"""
import argparse
import concurrent.futures
import pathlib
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.append(str(HERE.parent))
import build  # noqa: E402
from skill import SKILL  # noqa: E402

ROOT = HERE.parent.parent
OUT = ROOT / "work/qa/obj"
ROMS = {"jp": build.ROM, "en": ROOT / "build/osu-tatakae-ouendan_en.nds"}


def play(lang, scene, frames):
    """The blocks of one scene: [(engine, start, end, frame, shot)]."""
    out = OUT / lang / scene
    p = subprocess.run([sys.executable, "-X", "utf8", str(pathlib.Path(SKILL) / "scripts/emu.py"), str(ROMS[lang]), "--out", str(out),
                        "--script", str(HERE / "objlog.lua"), "--var", f"WARP='{(HERE / 'warp.lua').as_posix()}'",
                        "--var", f"SCENE='{scene}'", "--frames", str(frames + 300), "--timeout", str(60 + frames // 10)],
                       cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode:
        raise RuntimeError(f"{scene} ({lang}): emu.py exit {p.returncode}: {p.stdout[-200:]}{p.stderr[-200:]}")
    log = (out / "log.txt").read_text("utf-8", "replace")
    return [(e, int(at), int(at) + int(size), int(f), shot)
            for e, at, size, f, shot in re.findall(r"OBJ ([AB]) (\d+) (\d+) (\d+) (\S+)", log)]


def apart(a, b):
    return a[0] != b[0] or a[2] <= b[1] or b[2] <= a[1]


def compare(jp, en):
    """What went wrong between two lists of blocks of the same scene."""
    if [b[0] for b in jp] != [b[0] for b in en]:
        return [f"{len(jp)} blocks in the original, {len(en)} in the build, or in another order"]
    def gone(i, j):  # block i is of a screen that has ended: the original writes over it too, by the time j is loaded
        return any(not apart(jp[i], jp[k]) for k in range(i + 1, len(jp)) if jp[k][3] <= jp[j][3] + 30)

    return [f"{b[4]} {b[0]} {b[1]}-{b[2]} (frame {b[3]}) starts between two places a sprite can use" for a, b in zip(jp, en)
            if b[1] % 64 and not a[1] % 64] + [
            f"{en[i][4]} {en[i][0]} {en[i][1]}-{en[i][2]} (was to {jp[i][2]}, frame {en[i][3]}) and {en[j][4]} {en[j][1]}-{en[j][2]} (frame {en[j][3]})"
            for j in range(len(en)) for i in range(j) if apart(jp[i], jp[j]) and not apart(en[i], en[j]) and not gone(i, j)]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("scenes", nargs="*")
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args()
    rows = [line.split("\t") for line in (HERE / "scenes.tsv").read_text(encoding="utf-8").splitlines() if line and line[0] != "#"]
    frames = {r[0]: int(r[2]) for r in rows}
    for s in a.scenes:
        if s not in frames:
            sys.exit(f"no such scene: {s}")
    bad = 0
    with concurrent.futures.ThreadPoolExecutor(a.jobs) as pool:
        jobs = {s: [pool.submit(play, lang, s, frames[s]) for lang in ROMS] for s in a.scenes or frames}
        for s, pair in jobs.items():
            try:
                found = compare(*(j.result() for j in pair))
            except RuntimeError as e:
                found = [str(e)]
            for f in found:
                print(f"{s}: {f}", flush=True)
            bad += bool(found)
    print(f"{len(jobs) - bad} of {len(jobs)} scenes without a clash")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

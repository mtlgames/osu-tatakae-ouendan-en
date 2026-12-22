"""Phase 2's check: the debug tool reaches everything on the current build, from cold boots only.

    python -X utf8 tools/debug/check.py [--rom FILE]

Builds, then at the same time: warps to every scene of scenes.tsv (state and proof shot in work/states/) and boots the
edited saves of save.py up to the records screen; shows all movie shots with view.py (pictures in work/qa/view_all/).
About two minutes with 10 emulators. Exit 0 only when all of it passed.
"""
import argparse
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import save  # noqa: E402
from skill import SKILL  # noqa: E402

ROOT = HERE.parent.parent
PY = [sys.executable, "-X", "utf8"]
# skip the logos, touch the title, options, records; then stage 1's rank on easy is S (a refused save leaves 0xFF there)
SAV_ROUTE = "40 -;6 a;120 -;6 t128,96;160 -;6 t54,164;160 -;6 t192,40;400 -"
SAV_FLAG = "208EF80=00"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rom", default=str(ROOT / "build/osu-tatakae-ouendan_en.nds"))
    a = ap.parse_args()
    subprocess.run([*PY, str(ROOT / "tools/build.py")], cwd=ROOT, check=True)
    if not (ROOT / "work/unpacked/data/mov").is_dir():
        subprocess.run([*PY, str(ROOT / "tools/nitro.py"), "unpack"], cwd=ROOT, check=True)
    save.write_cases(ROOT / "work/saves")
    # five each: more than ten emulators at once is no faster
    jobs = [
        [*PY, str(pathlib.Path(SKILL) / "scripts/scene_states.py"), "regen", str(HERE / "scenes.tsv"), "--rom", a.rom,
         "--warp", str(HERE / "warp.lua"), "--out", str(ROOT / "work/states"), "--jobs", "5",
         "--sav-cases", str(ROOT / "work/saves/stress_*.dsv"), "--sav-route", SAV_ROUTE, "--sav-flag", SAV_FLAG],
        [*PY, str(HERE / "view.py"), "--all", "--hold", "10", "--every", "10", "--rom", a.rom,
         "--out", str(ROOT / "work/qa/view_all"), "--jobs", "5"],
    ]
    codes = [p.wait() for p in [subprocess.Popen(j, cwd=ROOT) for j in jobs]]
    print("PASS" if not any(codes) else f"FAIL: exit codes {codes} (scenes and saves, shots)")
    return 1 if any(codes) else 0


if __name__ == "__main__":
    sys.exit(main())

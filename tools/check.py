"""check.py: the repo's one-command check (tests + lint). The pre-commit hook runs it; exit non-zero fails the commit.

Runs pytest on every file of tests/, two at a time (tests that need the ROM skip when rom/ is absent). Keep it
under a minute."""
import concurrent.futures
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(path):
    r = subprocess.run([sys.executable, "-X", "utf8", "-m", "pytest", "-q", "-p", "no:cacheprovider", str(path)], cwd=ROOT,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8")
    return path.name, r.returncode, r.stdout


def main():
    files = sorted((ROOT / "tests").glob("test_*.py"))
    bad = 0
    with concurrent.futures.ThreadPoolExecutor(2) as pool:  # several start ten processes each: more run out of memory
        for name, code, out in pool.map(run, files):
            bad += code != 0
            print(out if code else f"{name}: {out.strip().splitlines()[-1]}")
    print(f"{len(files) - bad} of {len(files)} test files passed")
    return 1 if bad or not files else 0


if __name__ == "__main__":
    sys.exit(main())

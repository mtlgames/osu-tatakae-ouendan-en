"""Phase 7: every lettered picture, as it is now, was compared with its original by a reviewer and passed: no Japanese left
beside the English, nothing cut off, captions in reading order (tools/review.py pictures)."""
import collections
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import story
from skill import SKILL

FOLDER = ROOT / "work/qa/pictures"


def run(*args):
    r = subprocess.run([sys.executable, "-X", "utf8", *map(str, args)], cwd=ROOT, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stdout


def test_every_kept_part_has_a_reason():
    lines = (ROOT / "script/keep_parts.tsv").read_text(encoding="utf-8").splitlines()[1:]
    reasons = collections.Counter(line.split("\t")[0] for line in lines if line.split("\t")[2])
    kept = collections.Counter({r["id"]: r["en"].split().count("~") for r in story.rows() if "~" in r["en"].split()})
    assert reasons == kept


@pytest.mark.skipif(not (ROOT / "work/unpacked/data/mov").is_dir(), reason="needs tools/nitro.py unpack")
def test_no_text_runs_off_the_screen():
    run("tools/offscreen.py")


@pytest.mark.skipif(not (FOLDER / "verdicts").is_dir(), reason="the reviews are not in the repo (work/)")
def test_every_picture_has_a_current_ok():
    run("tools/preview.py", "pairs")
    gate = Path(SKILL) / "scripts/qa_gate.py"
    run(gate, "init", FOLDER / "manifest.tsv", FOLDER / "pairs", "--glob", "*.png")
    run(gate, "check", FOLDER / "manifest.tsv", FOLDER / "verdicts")

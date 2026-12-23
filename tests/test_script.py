"""Phase 6: the whole script is English, linted, reviewed and drawn into the pictures."""
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import gfx
import insert
import letter
import story
from skill import SKILL

needs_files = pytest.mark.skipif(not (gfx.SRC / "2d").is_dir(), reason="run tools/nitro.py unpack")


def run(*args):
    r = subprocess.run([sys.executable, "-X", "utf8", *map(str, args)], cwd=ROOT, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stdout


def test_lint():
    run("tools/batches.py", "lint")


def test_every_picture_in_use_is_in_the_script():
    used = {r[0] for r in gfx.table(gfx.ROWS) if r[3] != "no"}
    assert used == {r["id"] for r in story.rows()}


def test_every_text_is_lettered_as_written_or_kept():
    assert letter.unlettered() == []


@needs_files
def test_every_lettered_picture_fits():
    done, bad = letter.edits()
    assert bad == []
    assert insert.insert(done)[1] == []


@pytest.mark.skipif(not (ROOT / "work/qa/story").is_dir(), reason="the reviews are not in the repo (work/)")
def test_every_chapter_has_a_current_review():
    run("tools/batches.py", "chapters")
    folder = ROOT / "work/qa/story"
    gate = Path(SKILL) / "scripts/qa_gate.py"
    run(gate, "init", folder / "manifest.tsv", folder / "chapters", "--glob", "*.txt")
    run(gate, "check", folder / "manifest.tsv", folder / "verdicts")

"""Every picture the game uses has a box measured in the game (docs/boxes.tsv, tools/debug/boxtour.py). Phase 5's gate is
`boxtour.py check`, which fails without the shots; these tests skip on a fresh clone, where the shots aren't there yet."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools/debug")]
import boxtour
import gfx
import marker
import omv

pytestmark = pytest.mark.skipif(not (gfx.SRC / "2d").is_dir(), reason="run tools/nitro.py unpack")
needs_shots = pytest.mark.skipif(not boxtour.BEST.is_dir(), reason="fresh clone: the shots are not in git (tools/debug/boxtour.py)")


def box_rows():
    return [line.split("\t") for line in boxtour.TABLE.read_text(encoding="utf-8").splitlines() if line[:1] != "#"]


@needs_shots
def test_every_box_is_measured():
    assert boxtour.check() == 0


def test_the_table_lists_exactly_the_pictures_in_use():
    used = [line.split("\t")[0] for line in boxtour.text_lines().splitlines()]
    assert [r[0] for r in box_rows()] == used


@needs_shots
def test_the_shots_show_their_pictures():
    pics, _ = marker.numbered()
    number = {p.png.removesuffix(".png"): n for n, p in pics.items()}
    rows = [r for r in box_rows() if not r[4].startswith("by eye")]
    seen = gfx.for_all(boxtour.read, [ROOT / r[3] for r in rows])
    assert [r[0] for r, found in zip(rows, seen) if number[r[0]] not in found] == []


def test_boxes_seen_by_eye_are_few_and_described():
    rows = [r for r in box_rows() if r[4].startswith("by eye")]
    assert all(len(r[4]) > 20 for r in rows)
    assert len(rows) <= 15  # 12, and the three textures inside the map's models: turned and scaled, so no marker can be read


def test_every_movie_script_is_read_to_its_last_byte():
    assert len(omv.shots()) == 1519  # parse() raises on bytes left over

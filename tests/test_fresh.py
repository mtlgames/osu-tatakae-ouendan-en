"""tools/fresh.py: a fix makes exactly the screenshots stale that load what it changed."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools/debug")]

import fresh  # noqa: E402

BUILT = ROOT / "build/osu-tatakae-ouendan_en.nds"
pytestmark = pytest.mark.skipif(not (ROOT / "work/unpacked/data/mov").is_dir() or not BUILT.exists(), reason="needs the ROM and a build")
SPRITE = "data/2d/mv/s12/knc_01/obj_s.ncgr_"


@pytest.fixture(scope="module")
def now():
    return fresh.parts(str(BUILT))


def test_only_the_shots_with_the_changed_picture_are_stale(now):
    assert SPRITE in now
    old = {**now, SPRITE: "another"}
    assert fresh.stale_shots(fresh.shot_files(), old, now) == {"s12/KNB_02", "s12/KNB_04", "s12/KNC_01", "s12/KNC_04"}
    assert not fresh.stale_shots(fresh.shot_files(), now, now)


def test_the_players_own_label_is_on_every_shot(now):
    for label in ("data/3d/skip.ntft_", "data/3d/touch_s.ntft_"):
        assert label in now
        old = {**now, label: "another"}
        assert fresh.stale_shots(fresh.shot_files(), old, now) == set(fresh.shot_files())
        assert fresh.stale_run("SHOT s12/KNC_01\n", old, now)
        assert not fresh.stale_run("FILE data/2d/bg/opt_bg1.NCGR_\n", old, now)


def test_changed_code_or_an_unknown_build_makes_all_stale(now):
    everything = set(fresh.shot_files())
    assert fresh.stale_shots(everything, {}, now) == everything
    assert fresh.stale_shots(everything, {**now, "code": "another"}, now) == everything


def test_runs_go_by_the_files_in_their_log(now):
    old = {**now, SPRITE: "another", "data/3d/achieve.tex": "another"}
    assert fresh.stale_run("SHOT s12/KNC_01\n", old, now)
    assert fresh.stale_run("FILE data/2d/mv/s12/KNC_01/obj_s.NCGR_\n", old, now)
    assert not fresh.stale_run("SHOT s01/OP_01\nFILE data/2d/bg/opt_bg1.NCGR_\n", old, now)

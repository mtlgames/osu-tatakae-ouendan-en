"""Phase 2: the debug tool's own files agree. The in-game check is tools/debug/check.py."""
import re
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools/debug")]

import movies  # noqa: E402
import save  # noqa: E402

STAGE_SCENES = ("card", "intro", "play", "clear", "over")


def scene_rows():
    lines = (ROOT / "tools/debug/scenes.tsv").read_text(encoding="utf-8").splitlines()
    return [line.split("\t") for line in lines if line and not line.startswith("#")]


def test_scene_list_is_well_formed_and_complete():
    rows = scene_rows()
    names = [r[0] for r in rows]
    assert len(names) == len(set(names))
    for r in rows:
        assert len(r) == 3 and re.fullmatch(r"[0-9A-Fa-f]+=[0-9A-Fa-f]{2}", r[1]) and int(r[2]) > 0, r
    lua = (ROOT / "tools/debug/warp.lua").read_text(encoding="utf-8")
    table = lua[lua.index("local SCENES = {"):lua.index("\n}\n")]
    made = set(re.findall(r"^  (\w+) = \{ id", table, re.M)) | set(re.findall(r"^SCENES\.(\w+) = ", lua, re.M))
    made |= {f"{k}_s{s:02d}" for k in STAGE_SCENES for s in range(1, 16)} | {f"result_{r}" for r in "sabcd"}
    made |= {f"link_pick_{i}" for i in range(1, 7)}
    made |= {f"rankup_{i:02d}" for i in range(1, 12)} | {f"{k}_{i}" for k in ("map", "block") for i in range(7)}
    assert set(names) == made


def test_fresh_save_matches_the_games_own():
    raw = save.build()
    assert len(raw) == 8314
    assert struct.unpack_from("<H", raw, 0x278)[0] == 0x2A56  # the CRC the game wrote on its first boot
    assert save.read(raw) == ({}, 1)


def test_edited_saves_read_back_and_damage_is_seen():
    for data in save.CASES.values():
        records, _ = save.read(data)
        assert records[0, 0][0] == 0
    records, finished = save.read(save.CASES["stress_everything"])
    assert len(records) == 60 and finished == 3
    bad = bytearray(save.CASES["stress_first"])
    bad[0x20] ^= 1
    with pytest.raises(ValueError):
        save.read(bytes(bad))


def test_every_listed_shot_exists():
    if not (movies.DATA / "mov").is_dir():
        pytest.skip("run tools/nitro.py unpack")
    have = {n.lower() for n in movies.shots()}
    assert not {n for names in movies.lists().values() for n in names if n.lower() not in have}

"""Phase 1: the graphics inventory is well-formed and names real files; the string facts in docs/re/text.md hold."""
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

KINDS = {"bubble", "sfx", "sign", "label", "system", "unclear"}


def rows():
    lines = (ROOT / "script/graphics.tsv").read_text(encoding="utf-8").splitlines()
    assert lines[0].split("\t") == ["id", "kind", "tiles", "used", "jp", "notes"]
    return [line.split("\t") for line in lines[1:]]


@pytest.fixture(scope="module")
def rom():
    dumps = sorted((ROOT / "rom").glob("*.nds"))
    if not dumps:
        pytest.skip("no ROM in rom/")
    import ndspy.rom
    return ndspy.rom.NintendoDSRom.fromFile(str(dumps[0]))


def test_inventory_columns():
    table = rows()
    assert len(table) > 1000
    assert [r for r in table if len(r) != 6 or not all(c.strip() for c in r)] == []
    assert {r[1] for r in table} <= KINDS
    assert {r[3] for r in table} <= {"yes", "no"}
    assert len({r[0] for r in table}) == len(table)


def test_inventory_covers_every_story_stage():
    ids = [r[0] for r in rows()]
    scenes = [f"2d/mv/s{n:02d}/" for n in range(16)] + [f"2d/mv/m{n:02d}/" for n in range(1, 6)]
    scenes += ["2d/mv/cm/", "2d/mv/end/", "2d/mv/preview/", "2d/mv/rnk/", "2d/mv/title/", "2d/bg/", "2d/menu/", "3d/"]
    assert [s for s in scenes if not any(i.startswith(s) for i in ids)] == []


def test_inventory_files_exist(rom):
    from model import real
    from nitro import rom_names
    have = {n.lower() for n in rom_names(rom).values()}
    assert [t for r in rows() for t in r[2].split(" ") if f"data/{real(t)}".lower() not in have] == []


def test_download_play_strings(rom):
    import ndspy.codeCompression
    arm9 = ndspy.codeCompression.decompress(rom.arm9)
    for ptr, start in ((0x52B1C, "おす! たたかえ! おうえんだん"), (0x52B20, "しんにゅうだんいん、だいかんげい!")):
        at = struct.unpack_from("<I", arm9, ptr)[0] - 0x02000000
        assert arm9[at:at + 2 * len(start)].decode("utf-16-le") == start

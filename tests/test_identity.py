"""Unpack, repack, rebuild: no edits give the original's bytes, and an edit changes only what it should."""
import random
import struct
import sys
from pathlib import Path

import ndspy.lz10
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build
import check_rom
import ndsimage

needs_rom = pytest.mark.skipif(not build.ROM.is_file(), reason="no dump in rom/")
SMALL = "data/2d/mv/m01/ED_03_a/bg4_s_c.NSCR_"


@pytest.fixture(scope="module")
def orig():
    return check_rom.check()[0].read_bytes()


def test_lz10_round_trips_on_edge_cases():
    rnd = random.Random(1)
    for data in (b"", b"a", b"ab" * 3, b"\0" * 5000, rnd.randbytes(5000), bytes(rnd.choices(b"abc", k=9000))):
        assert ndspy.lz10.decompress(ndsimage.lz10(data)) == data


def test_arm9_with_a_start_that_does_not_compress():
    rnd = random.Random(1)
    data = bytearray(rnd.randbytes(0x6000) + b"code" * 0x4000)
    stored = ndsimage.compress_arm9(data)
    size = struct.unpack_from("<I", stored, ndsimage.ARM9_END_WORD)[0] - ndsimage.ARM9_RAM
    assert size == len(stored) < len(data)
    data[ndsimage.ARM9_END_WORD:ndsimage.ARM9_END_WORD + 4] = stored[ndsimage.ARM9_END_WORD:ndsimage.ARM9_END_WORD + 4]
    assert stored[:0x5000] == data[:0x5000]  # left plain well past the fixed 0x4000
    assert ndsimage.decompress_arm9(stored) == data


@needs_rom
def test_everything_repacked_is_the_original(orig):
    """Every file and the ARM9 through both directions of their compressors, then the image laid out anew."""
    stored, arm9 = ndsimage.repack_all(orig)
    assert len(stored) == 11378
    assert ndsimage.assemble(orig, stored, arm9) == orig


@needs_rom
def test_a_grown_file_moves_the_rest_and_changes_nothing_else(orig):
    ids, before = ndsimage.file_ids(orig), ndsimage.spans(orig)
    old = ndsimage.unpack_file(SMALL, orig[slice(*before[ids[SMALL]])])
    new = old + random.Random(1).randbytes(3000)
    out = ndsimage.rebuild(orig, {SMALL: new})
    after = ndsimage.spans(out)
    assert len(out) == len(orig)
    assert out[0x15E:0x160] == orig[0x15E:0x160]
    assert ndsimage.unpack_file(SMALL, out[slice(*after[ids[SMALL]])]) == new
    assert all(out[slice(*after[i])] == orig[slice(*before[i])] for i in range(len(before)) if i != ids[SMALL])
    used, was = (struct.unpack_from("<I", x, 0x80)[0] for x in (out, orig))
    assert used > was and out[used:used + 0x88] == orig[was:was + 0x88]


@needs_rom
def test_edits_that_cannot_be_stored_are_refused(orig):
    with pytest.raises(SystemExit, match="not in the ROM"):
        ndsimage.rebuild(orig, {"data/2d/typo.NCGR_": b""})
    with pytest.raises(SystemExit, match="too big"):
        ndsimage.rebuild(orig, {"data/sound_data.sdat": bytes(48 << 20)})

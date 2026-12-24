"""The dump is the supported one, and the build yields a bootable-shaped NDS image that differs from the original only where
it should: the strings' slots in the ARM9 and the banner, the redrawn pictures, the movie files of gfx/places.tsv."""
import re
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build
import check_rom
import gfx
import insert
import model
import ndsimage
import nitro
import omv
import romtext

needs_rom = pytest.mark.skipif(not build.ROM.is_file(), reason="no dump in rom/")
# Header fields the build may change: the stored ARM9's size (0x2C), the places of the parts behind it (0x30, 0x40, 0x48,
# 0x68), the used size (0x80), and the two unused bytes that keep the header's CRC.
HEADER = {i for at, size in ((0x2C, 4), (0x30, 4), (0x40, 4), (0x48, 4), (0x68, 4), (0x80, 4), (0xBE, 2)) for i in range(at, at + size)}
# What a picture is made of: tiles, screen, sprite cells, texture. Never a palette, a song or a beat map.
DRAWN = re.compile(r"data/(2d/.+\.(NCGR|NSCR|NCER)_|3d/.+\.ntft_)", re.I)
MODELS = {"data/3d/map/st_model.nsbmd_", "data/3d/map/st15_model.nsbmd_"}  # hold two redrawn textures: see the last test


def test_listing_names_the_dump_the_build_reads():
    lines = [ln for ln in (ROOT / "rom.sha1").read_text(encoding="utf-8").splitlines() if ln and ln[0] != "#"]
    assert [ROOT / ln.split(None, 1)[1] for ln in lines] == [build.ROM]


def test_wrong_dump_is_refused(tmp_path):
    listing = tmp_path / "rom.sha1"
    listing.write_text("0" * 40 + "  rom.sha1\n", encoding="utf-8")
    with pytest.raises(SystemExit):
        check_rom.check(listing)


@pytest.fixture(scope="module")
def built():
    """(original image, English image, {path in the ROM: new bytes})"""
    check_rom.check()
    if not (gfx.SRC / "2d").is_dir():
        nitro.unpack(gfx.SRC.parent)
    orig, files = build.ROM.read_bytes(), insert.changed_files()
    return orig, build.build(orig, files), files


@needs_rom
def test_build_keeps_the_header(built):
    orig, out, _ = built
    assert out[0x0C:0x10] == b"AOSJ"
    assert len(out) == 0x4000000
    assert {i for i in range(0x160) if out[i] != orig[i]} <= HEADER
    crc = 0xFFFF
    for b in out[:0x15E]:
        crc ^= b
        for _ in range(8):
            crc = crc >> 1 ^ (0xA001 if crc & 1 else 0)
    assert struct.unpack_from("<H", out, 0x15E)[0] == crc


@needs_rom
def test_the_strings_are_in_their_slots(built):
    data = romtext.places(built[1])
    for r in romtext.rows():
        at, size, pointer = romtext.slot(r, english=True)
        assert r["en"] and romtext.decode(data[r["place"]][at:at + size], r["place"]) == r["en"], r["id"]
        if pointer:
            assert struct.unpack_from("<I", data["arm9"], pointer)[0] == ndsimage.ARM9_RAM + at
    banner = data["banner"]
    assert struct.unpack_from("<H", banner, 2)[0] == romtext.crc16(banner[slice(*romtext.BANNER_CRC)])


def test_the_strings_keep_their_control_codes():
    """The same line breaks as the Japanese, and only letters the console's and the game's fonts have."""
    for r in romtext.rows():
        assert re.findall(r"\\[rn]", r["en"]) == re.findall(r"\\[rn]", r["jp"]), r["id"]
        assert re.fullmatch(r"[ -~]+", r["en"]), r["id"]


@needs_rom
def test_nothing_else_changed(built):
    orig, out, files = built
    before, after = romtext.places(orig), romtext.places(out)
    for place in ("arm9", "banner"):
        allowed = set(range(2, 4)) if place == "banner" else set(range(ndsimage.ARM9_END_WORD, ndsimage.ARM9_END_WORD + 4))
        for r in romtext.rows():
            if r["place"].startswith(place):
                for at, size, pointer in (romtext.slot(r, english=False), romtext.slot(r, english=True)):
                    allowed |= set(range(at, at + size)) | (set(range(pointer, pointer + 4)) if pointer else set())
        assert len(before[place]) == len(after[place])
        assert {i for i, (a, b) in enumerate(zip(before[place], after[place])) if a != b} <= allowed, place

    def part(image, field, size):
        at = struct.unpack_from("<I", image, field)[0]
        return image[at:at + struct.unpack_from("<I", image, size)[0]]
    assert part(out, 0x30, 0x3C) == part(orig, 0x30, 0x3C)  # the ARM7
    assert part(out, 0x40, 0x44) == part(orig, 0x40, 0x44)  # the file names

    moved = {"data/" + n for n in omv.moved()}
    assert [n for n in files if not DRAWN.fullmatch(n) and n not in moved | MODELS] == []
    ids, was, now = ndsimage.file_ids(orig), ndsimage.spans(orig), ndsimage.spans(out)
    assert len(was) == len(now)
    touched = {ids[n]: data for n, data in files.items()}
    names = {i: n for n, i in ids.items()}
    for i, (a, b) in enumerate(zip(was, now)):
        if i in touched:
            assert ndsimage.unpack_file(names[i], out[slice(*b)]) == touched[i], names[i]
        else:
            assert out[slice(*b)] == orig[slice(*a)], names.get(i, i)


@needs_rom
def test_only_two_textures_of_the_models_changed(built):
    for name in MODELS:
        old, new, allowed = gfx.read(name.removeprefix("data/")), built[2][name], set()
        for x in model.textures(old):
            if x.name in ("Icon", "KanTex"):
                allowed |= set(range(x.at, x.at + x.size)) | (set(range(x.blocks, x.blocks + x.size // 2)) if x.format == 5 else set())
        assert len(old) == len(new)
        assert {i for i, (a, b) in enumerate(zip(old, new)) if a != b} <= allowed, name

"""Phase 4: every picture and string of the script comes out of the ROM and goes back to the same bytes; none is missed."""
import re
import struct
import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build
import gfx
import model
import ndsimage
import nitro
import romtext

pytestmark = pytest.mark.skipif(not build.ROM.is_file(), reason="no dump in rom/")


@pytest.fixture(scope="module")
def pics():
    if not (gfx.SRC / "2d").is_dir():
        nitro.unpack(gfx.SRC.parent)
    return gfx.pictures()


@pytest.fixture(scope="module")
def places():
    return romtext.places(build.ROM.read_bytes())


# Pictures

def test_every_row_has_its_pictures(pics):
    """One picture at least per row of the inventory, and together they name exactly the tile files it lists."""
    files = {}
    for p in pics:
        files.setdefault(p.id, set()).add(p.tiles)
    assert files == {r[0]: set(r[2].split(" ")) for r in gfx.table(gfx.ROWS)}
    assert len({p.png.lower() for p in pics}) == len(pics)


def test_every_picture_comes_back_byte_for_byte(pics):
    """Through a real PNG, with the tiles it shows, its map and its cells wiped first."""
    errors = gfx.for_all(gfx.round_trip, pics)
    assert [(p.png, e) for p, e in zip(pics, errors) if e] == []


def test_no_ink_is_left_out(pics):
    """Tiles of the listed files that no picture shows are the ones in unshown.tsv, all looked at."""
    assert {r[0]: [int(n) for n in r[1].split(" ")] for r in gfx.table(gfx.UNSHOWN)} == gfx.unshown(pics)


def test_pictures_match_the_survey_renderer(pics):
    """tools/nitro.py draws the same picture with separate code (cell banks: those without overlapping sprites)."""
    done = set()
    for p in pics[::12]:
        if p.kind == "tex" or p.palette == "-":
            continue
        px, rgba = gfx.decode(p)
        tiles, bpp, mapping, _ = nitro.load_ncgr(gfx.SRC / p.tiles)
        pal = nitro.load_nclr(gfx.SRC / p.palette)
        if p.kind == "screen":
            want = nitro.render_nscr(gfx.SRC / p.map, tiles, bpp, pal)
        else:
            if any(len(gfx.layers(c)) > 1 for c in gfx.read_cells(gfx.read(p.map))):
                continue
            cells = [nitro.render_cell(c, tiles, 0xFF if mapping == 0 else mapping >> 20, pal)
                     for c in nitro.read_cells(gfx.SRC / p.map)[0]]
            want = nitro.grid([c for c in cells if c])
        want, got = np.asarray(want), rgba[px]
        ink = want[..., 3] > 0
        assert np.array_equal(ink, got[..., 3] > 0) and np.array_equal(want[ink], got[ink]), p.png
        done.add(p.kind)
    assert done == {"screen", "cells"}


def test_an_edit_lands_in_the_file(pics):
    for kind in ("screen", "cells", "tex"):
        for p in (p for p in pics if p.kind == kind):
            px, _ = gfx.decode(p)
            data = gfx.read(p.tiles)
            y, x = np.argwhere(px % 16)[0]
            px[y, x] ^= 1
            try:
                new = gfx.encode(p, px, data)
            except gfx.DoesNotFit:
                continue  # that tile is used twice
            assert len(new) == len(data) and sum(a != b for a, b in zip(new, data)) == 1, p.png
            break
        else:
            pytest.fail(f"no {kind} picture could be edited")


def test_what_the_tiles_cannot_show_is_refused(pics):
    tiles = gfx.Tiles(np.zeros((2, 8, 8), np.uint8), 4, 0, (0, 0))
    a = np.array
    lay = gfx.Layout(24, 8, a([1, 1]), a([0, 8]), a([0, 0]), a([2, 2]), a([0, 1]), a([0, 0]))
    good = np.zeros((8, 24), np.uint8)
    good[:, :16] = 32
    good[3, 1] = good[3, 14] = 37  # the second place shows the tile mirrored
    assert np.argwhere(gfx.cut(lay, good, tiles)).tolist() == [[1, 3, 1]]
    for (y, x), value, why in (((3, 1), 38, "share a tile"), ((0, 0), 48, "palette row"), ((0, 20), 1, "on no sprite")):
        bad = good.copy()
        bad[y, x] = value
        with pytest.raises(gfx.DoesNotFit, match=why):
            gfx.cut(lay, bad, tiles)
    with pytest.raises(gfx.DoesNotFit, match="must be 24x8"):
        gfx.cut(lay, good[:, :16], tiles)


def test_rgb_png_is_refused(tmp_path):
    Image.new("RGB", (8, 8)).save(tmp_path / "a.png")
    with pytest.raises(gfx.DoesNotFit, match="indexed"):
        gfx.load_png(tmp_path / "a.png")


def test_every_texture_has_a_format(pics):
    have = {p.relative_to(gfx.SRC / "3d").as_posix().removesuffix(".ntft_") for p in (gfx.SRC / "3d").rglob("*.ntft_")}
    inside = {n for n in nitro.textures() if model.INSIDE in n}
    assert set(nitro.textures()) - inside == have
    for name, (fmt, width, pal) in nitro.textures().items():
        pixels = len(gfx.read(f"3d/{name}.ntft_")) * 8 // nitro.TEX_BITS[fmt]
        assert pixels % width == 0 and gfx.read(f"{('3d/' + name).rsplit('/', 1)[0]}/{pal}"), name
        if name in inside:
            x = model.find(gfx.read(model.real(f"3d/{name}")), name.split(model.INSIDE)[1])
            assert (x.format, x.width) == (fmt, width), name


def test_a_texture_goes_back_into_its_model():
    """Two textures of one model at once; everything else in the file stays."""
    m = "3d/map/st15_model.nsbmd_"
    old = gfx.read(m)
    assert len(model.textures(old)) == 11
    files = {f"{m}/{n}.ntft_": bytes(b ^ 1 for b in gfx.read(f"{m}/{n}.ntft_")) for n in ("Icon", "KanTex")}
    new = model.fold(files, gfx.read)
    assert list(new) == [m] and len(new[m]) == len(old)
    allowed = set()
    for name in files:
        x = model.find(old, name.split("/")[-1].split(".")[0])
        allowed |= set(range(x.at, x.at + x.size)) | (set(range(x.blocks, x.blocks + x.size // 2)) if x.format == 5 else set())
    assert {i for i, (a, b) in enumerate(zip(new[m], old)) if a != b} <= allowed
    assert [model.part(new[m], n.split("/")[-1]) for n in files] == list(files.values())


# Strings

def test_strings_come_back_byte_for_byte(places):
    rows = romtext.rows()
    assert len(rows) == 12
    for place, data in places.items():
        texts = {r["id"]: r["jp"] for r in rows if r["place"] == place}
        wiped = bytearray(data)
        for r in rows:
            if r["place"] == place:
                at = int(r["offset"], 16)
                assert romtext.decode(data[at:at + int(r["size"])], place) == r["jp"]
                wiped[at:at + int(r["size"])] = b"\xAA" * int(r["size"])
        assert romtext.write(place, bytes(wiped), texts) == data


def test_string_too_long_is_refused():
    with pytest.raises(ValueError, match="room for 48"):
        romtext.encode("x" * 24, 48)


def test_no_other_kana_in_the_arm9(places):
    """Runs of six or more UTF-16 kana outside the two known slots."""
    arm9 = bytearray(places["arm9"])
    for r in romtext.rows():
        if r["place"] == "arm9":
            at = int(r["offset"], 16)
            assert struct.pack("<I", ndsimage.ARM9_RAM + at) in arm9
            arm9[at:at + int(r["size"])] = bytes(int(r["size"]))
    assert re.findall(rb"(?:[\x41-\xFC]\x30){6}", bytes(arm9)) == []

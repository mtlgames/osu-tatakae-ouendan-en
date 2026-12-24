"""Redrawn pictures go into the game's files: they come out as drawn, and nothing beside them changes."""
import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools/debug")]
import gfx
import insert
import letter
import marker
import omv

pytestmark = pytest.mark.skipif(not (gfx.SRC / "2d").is_dir(), reason="run tools/nitro.py unpack")


def drawn(files, u):
    """The picture of a map and its tiles, from `files` where they changed; transparent pixels are 0."""
    tiles = gfx.read_tiles(files.get(u.tiles) or gfx.read(u.tiles))
    px = gfx.draw(gfx.layout_of(u.kind, files.get(u.map) or gfx.read(u.map), tiles), tiles)
    return np.where(px & 15 == 0, 0, px) if tiles.bpp == 4 else px


@pytest.fixture(scope="module")
def marked():
    pics, _ = marker.numbered()
    wanted = dict(zip(pics, gfx.for_all(marker._mark, [(p, n) for n, p in pics.items()])))
    todo = {(p.kind, p.map, p.tiles): wanted[n] for n, p in pics.items()}
    return todo, *insert.insert(todo)


def test_every_picture_can_change_completely(marked):
    todo, files, bad = marked
    assert len(todo) > 1380
    # numbered blocks make nearly every tile unique, more than any redraw needs: only full sprite files may refuse
    assert len(bad) < 10 and all(k[0] == "cells" for k, _ in bad)


def test_pictures_come_out_as_drawn_and_their_neighbours_stay(marked):
    todo, files, bad = marked
    refused = {k[2] for k, _ in bad}
    wrong = []
    for u in insert.users():
        if u.tiles in refused:
            continue
        want = todo.get((u.kind, u.map, u.tiles))
        if want is None:
            want = drawn({}, u)
        elif gfx.read_tiles(gfx.read(u.tiles)).bpp == 4:
            want = np.where(want & 15 == 0, 0, want)
        got = drawn(files, u)
        if got.shape != want.shape or (got != want).any():
            wrong.append(u.map)
    assert not wrong


def test_files_stay_within_their_room(marked):
    _, files, _ = marked
    for u in insert.users():
        if u.tiles in files:
            before, after = (len(gfx.read_tiles(d).px) for d in (gfx.read(u.tiles), files[u.tiles]))
            assert before <= after <= max(u.room, before), u.tiles


def test_same_pictures_change_nothing():
    pics = [p for p in gfx.pictures() if p.kind != "tex"][::25]
    files, bad = insert.insert({(p.kind, p.map, p.tiles): gfx.decode(p)[0] for p in pics})
    assert not bad
    assert all(files[p.tiles] == gfx.read(p.tiles) and files[p.map] == gfx.read(p.map) for p in pics)


def test_cells_can_be_rebuilt_from_boxes():
    pic = next(p for p in gfx.pictures() if p.id == "2d/mv/s06/OP_01/obj_s.cells")
    old = gfx.read_cells(gfx.read(pic.map))
    row = old[2][0].row * 16
    px = np.zeros((40, 136), np.uint8)
    px[:, ::3] = row + 1
    px[5:9, 20:90] = row + 2
    files, bad = insert.insert({(pic.kind, pic.map, pic.tiles): insert.Boxes(px, [(2, -100, -60, 136, 40, 0, 0)])})
    assert not bad
    tiles, cells = gfx.read_tiles(files[pic.tiles]), gfx.read_cells(files[pic.map])
    assert [len(c) for i, c in enumerate(cells) if i != 2] == [len(c) for i, c in enumerate(old) if i != 2]
    out = np.zeros_like(px)
    for o in cells[2]:
        x, y, w, h = o.box
        t = tiles.px[insert._tiles_of(o, tiles)].reshape(h // 8, w // 8, 8, 8).swapaxes(1, 2).reshape(h, w)
        out[y + 60:y + 60 + h, x + 100:x + 100 + w] |= t + o.row * 16
    assert (np.where(out & 15, out, 0) == np.where(px & 15, px, 0)).all()


def test_sprites_cover_all_ink():
    rng = np.random.default_rng(1)
    for _ in range(50):
        ink = np.kron(rng.random((rng.integers(1, 9), rng.integers(1, 17))) < 0.6, np.ones((8, 8), bool))
        left = ink.copy()
        for x, y, w, h, shape, size in insert.cover(ink):
            assert x + w <= ink.shape[1] and y + h <= ink.shape[0]
            left[y:y + h, x:x + w] = False
        assert not left.any()


def test_marker_blocks_read_back():
    art = np.full((64, 80, 3), 9, np.uint8)
    art[13:21, 6:22] = np.where(marker.block(1234, 0)[..., None], 200, 30)
    art[13:21, 22:38] = np.where(marker.block(77, 1)[..., None], 200, 30)
    assert sorted(marker.read_blocks(art)) == [(6, 13, 0, 1234), (22, 13, 1, 77)]


def test_moved_sprites_change_nothing_else():
    rows = [r.split("\t") for r in omv.PLACES.read_text(encoding="utf-8").splitlines()[1:]]
    places = {(shot, int(n)): tuple(int(v) for v in now.split(",")) for shot, n, _, now in rows}
    moved = omv.moved()
    assert {f"mov/{shot}.omv_" for shot, _ in places} == set(moved)
    for file, data in moved.items():
        name = file[4:].removesuffix(".omv_")
        old = (omv.MOV / f"{name}.omv_").read_bytes()
        a, b = omv.parse(old, name), omv.parse(data, name)
        assert len(old) == len(data) and a._replace(sprites=[]) == b._replace(sprites=[])
        for i, (p, q) in enumerate(zip(a.sprites, b.sprites, strict=True)):
            want = p.tracks[2]
            if (name, i) in places:
                want = [(want[0][0], *(v << 12 for v in places[name, i]))]
            assert q == p._replace(tracks=p.tracks[:2] + [want] + p.tracks[3:])


def test_fonts_have_every_letter():
    from fontTools.ttLib import TTFont
    for style in letter.STYLES.values():
        have = TTFont(ROOT / "fonts" / style.font).getBestCmap()
        assert not [chr(c) for c in range(0x20, 0x7F) if c not in have], style.font


def test_light_rims_have_no_grey_fringe():
    im = Image.new("RGBA", (80, 30), (0, 0, 0, 0))
    letter._text(im, letter.Op("x", "text", (0, 0, 80, 30), "bubble:14:#ff0000:#ffffff::2", "Osu", "x:1"))
    px = np.array(im)
    px = px[px[..., 3] > 0]
    assert len(px) > 100 and (px[:, 0] >= 250).all()  # white and red have full red; mixed with black they hadn't


def test_letters_on_unseen_white_keep_soft_edges():
    def greys(place):
        im = Image.new("RGBA", (80, 30), (0, 0, 0, 0))
        letter._text(im, letter.Op("x", "text", (0, 0, 80, 30), f"bubble:14:#000000::{place}", "Osu", "x:1"))
        px = np.array(im)
        return int(((px[..., 3] >= 128) & (px[..., 0] > 50) & (px[..., 0] < 215)).sum())
    assert greys("") == 0 and greys("w") > 20


def test_a_drawn_word_must_be_there():
    pic = next(p for p in gfx.pictures() if p.kind == "screen")
    where = 8, 8, 24, 5
    word = letter.Op(pic.id, "drawn", where, "#123456", "Osu", "x:2")
    with pytest.raises(gfx.DoesNotFit, match="not there"):
        letter.letter(pic, [word])
    letter.letter(pic, [letter.Op(pic.id, "fill", where, "#123456", "-", "x:1"), word])


def test_letters_fit():
    done, bad = letter.edits()
    assert bad == []
    files, unfit = insert.insert(done)
    assert unfit == []
    for u in insert.users():
        if u.kind == "cells" and u.tiles in files:  # the next file follows at once and must start where sprites can point to
            tiles = gfx.read_tiles(files[u.tiles])
            assert len(tiles.px) * tiles.bpp * 8 % (32 << (tiles.mapping >> 20)) == 0, u.tiles

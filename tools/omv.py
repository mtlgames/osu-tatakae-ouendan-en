"""Movie shots (data/mov/*.omv_): what each layer shows, where and when. Reads every byte of the file.

  python -X utf8 tools/omv.py s01/OP_01     the layers and sprites of one shot

Layout, from the game's own reader (ARM9 0x0202CC84), all little-endian:
  u32 version?, u32 length in frames
  camera: 4 number tracks, 3 of three words; palette name tracks of the main and of the sub screen
  2 x 4 number tracks (one group per screen: fades, guess)
  6 layers: sub screen background 0-3, then main screen background 2-3 (see BACKGROUNDS), each
    name track of screens, name track of tiles, 3 number tracks (shown, two unknown), scroll track (x, y as s16),
    backgrounds 2 and 3 also: turn track, scale track of three words
  u32 count, then per sprite: u32 screen (1 main, 2 sub), u32 type (0 cells, 1 animated cells, 3 multi cells), names (the
    animations of types 1 and 3 first, then cells, tiles, palette), tracks: cell or animation number, shown, position,
    turn, scale, unknown. Position in 1/4096 pixels; the main (bottom) screen begins at y 192 (measured, Sprite.place)
  track: u8 flag, u32 count, then count keys, each beginning with its frame number (u32)
A name that starts with "0" or "~", or is empty, means nothing.
"""
import struct
import sys
from pathlib import Path
from typing import NamedTuple

REPO = Path(__file__).resolve().parent.parent
MOV = REPO / "work/unpacked/data/mov"
# Sprites that stand elsewhere in the English version: shot, number of the sprite in the shot (from 0), its place in the
# original and the new one, x,y. For letters the game places one by one from right to left. Only sprites that never move.
PLACES = REPO / "gfx/places.tsv"

# (screen, background, tiles of 16 colours it has room for). Tile bases measured with tools/debug/bglog.lua.
BACKGROUNDS = (("B", 0, 512), ("B", 1, 1024), ("B", 2, 1024), ("B", 3, 1024), ("A", 2, 512), ("A", 3, 1024))
SPRITE_NAMES = {0: 3, 1: 4, 3: 5}


class Layer(NamedTuple):
    screen: str  # A main, B sub
    bg: int
    room: int
    maps: list  # [(frame, name)]
    tiles: list
    numbers: list  # 3 tracks of (frame, value)
    scroll: list  # [(frame, x, y)]


class Sprite(NamedTuple):
    head: int
    type: int
    names: list
    tracks: list
    place_at: int  # where the first key of the position track begins in the file

    @property
    def cells(self):
        return self.names[-3] if self.names else ""

    @property
    def tiles(self):
        return self.names[-2] if self.names else ""

    def place(self, x, y):
        """Pixels on its own screen for x, y of the position track, where y counts on from the sub (top) screen to the main one."""
        return x >> 12, (y >> 12) - (192 if self.head == 1 else 0)


class Shot(NamedTuple):
    name: str
    length: int
    palettes: dict  # {"A"/"B": [(frame, name)]}
    layers: list
    sprites: list


class _Reader:
    def __init__(self, data):
        self.data, self.at = data, 0

    def take(self, fmt):
        out = struct.unpack_from("<" + fmt, self.data, self.at)
        self.at += struct.calcsize("<" + fmt)
        return out

    def track(self, fmt):
        _, n = self.take("BI")
        return [self.take(fmt) for _ in range(n)]

    def name(self):
        s = self.take("24s")[0].split(b"\0")[0].decode("ascii", "replace")
        return "" if s[:1] in ("0", "~") else s

    def names(self):
        _, n = self.take("BI")
        return [(self.take("I")[0], self.name()) for _ in range(n)]


def parse(data, name=""):
    r = _Reader(data)
    _, length = r.take("II")
    for fmt in ("Ii",) * 4 + ("Iii",) * 3:
        r.track(fmt)
    palettes = {"A": r.names(), "B": r.names()}
    for _ in range(8):
        r.track("Ii")
    layers = []
    for screen, bg, room in BACKGROUNDS:
        maps, tiles = r.names(), r.names()
        numbers = [r.track("Ii") for _ in range(3)]
        layers.append(Layer(screen, bg, room, maps, tiles, numbers, r.track("Ihh")))
        if bg >= 2:
            r.track("Ii")
            r.track("Iii")
    sprites = []
    for _ in range(r.take("I")[0]):
        head, kind = r.take("II")
        names = [r.name() for _ in range(SPRITE_NAMES.get(kind, 0))]
        tracks = [r.track("Ii"), r.track("Ii")]
        place_at = r.at + 5  # after the track's flag and count
        tracks += [r.track(f) for f in ("Iii", "Ii", "Iii", "Ii")]
        sprites.append(Sprite(head, kind, names, tracks, place_at))
    if r.at != len(data):
        raise ValueError(f"{name}: read {r.at} of {len(data)} bytes")
    return Shot(name, length, palettes, layers, sprites)


def moved():
    """{file under data/: bytes} of the shots with sprites that stand elsewhere in English (PLACES). Same size as before."""
    out = {}
    for n, line in enumerate(PLACES.read_text(encoding="utf-8").splitlines()[1:], 2):
        name, number, was, now = line.split("\t")
        was, now = (tuple(int(v) for v in p.split(",")) for p in (was, now))
        file = f"mov/{name}.omv_"
        data = out.get(file) or (MOV / f"{name}.omv_").read_bytes()
        sprite = parse(data, name).sprites[int(number)]
        if [tuple(v >> 12 for v in k[1:]) for k in sprite.tracks[2]] != [was]:
            sys.exit(f"{PLACES.name}:{n}: sprite {number} of {name} doesn't rest at {was}")
        at = sprite.place_at + 4  # after the key's frame number
        out[file] = data[:at] + struct.pack("<ii", *(v << 12 for v in now)) + data[at + 8:]
    return out


def shots(english=False):
    """{name: Shot} of every movie shot but s02/ct06_1: that file is cut short, in no list, and crashes the game.
    english: with the sprites where PLACES puts them."""
    if english:
        names = {f: f.removeprefix("mov/").removesuffix(".omv_") for f in moved()}
        return shots() | {names[f]: parse(d, names[f]) for f, d in moved().items()}
    out = {}
    for p in sorted(MOV.rglob("*.omv_")):
        name = p.relative_to(MOV).as_posix().removesuffix(".omv_")
        if name != "s02/ct06_1":
            out[name] = parse(p.read_bytes(), name)
    return out


def at(keys, t):
    """The key of a track that counts at frame t (the first one before its time)."""
    return ([k for k in keys if k[0] <= t] or keys[:1])[-1]


def main():
    s = parse((MOV / (sys.argv[1] + ".omv_")).read_bytes(), sys.argv[1])
    print(s.name, s.length, "frames, palettes", s.palettes)
    for y in s.layers:
        print(f"{y.screen} bg{y.bg}: maps {y.maps} tiles {y.tiles} shown.. {y.numbers} scroll {y.scroll[:6]}")
    for p in s.sprites:
        print("sprite", p.head, p.type, p.names, p.tracks)


if __name__ == "__main__":
    main()

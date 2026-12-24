"""model.py: the textures inside the 3D models (.nsbmd_), which the first survey of the pictures missed.

  python -X utf8 tools/model.py extract        every texture -> work/gfx/models/<model>/<texture>.png, and a list of them

A model file (BMD0) ends in a TEX0 block: two name lists (textures, palettes) and their data (docs/re/graphics.md).
The other tools see such a texture as two files that don't exist: `3d/map/st_model.nsbmd_/Icon.ntft_` (pixels) and `.ntfp_`
(palette). gfx.read() gets them from here, and insert.insert() puts changed pixels back with fold(). A texture of format 5
(4x4 blocks) gets the four colours most of its blocks have as palette: enough where every block has the same two (KanTex)."""
import struct
import sys
from pathlib import Path
from typing import NamedTuple

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nitro  # noqa: E402

INSIDE = ".nsbmd_/"


class Texture(NamedTuple):
    name: str
    format: int      # as in nitro.TEX_BITS
    width: int
    height: int
    clear: bool      # colour 0 is transparent
    at: int          # place of the pixels in the file
    blocks: int      # format 5: place of the blocks' palette numbers
    palettes: tuple  # [(name, place)]: the one named after the texture first

    @property
    def size(self):
        return self.width * self.height * nitro.TEX_BITS[self.format] // 8


def entries(data, at):
    """[(name, entry's bytes)] of a name list."""
    count, first = data[at + 1], at + struct.unpack_from("<H", data, at + 6)[0]
    unit, names = struct.unpack_from("<HH", data, first)
    return [(data[first + names + 16 * i:][:16].rstrip(b"\0").decode("ascii"), data[first + 4 + unit * i:][:unit]) for i in range(count)]


def textures(data):
    if data[:4] != b"BMD0":
        raise ValueError("not a model")
    places = struct.unpack_from(f"<{struct.unpack_from('<H', data, 14)[0]}I", data, 16)
    t = next((at for at in places if data[at:at + 4] == b"TEX0"), None)
    if t is None:
        return []
    info, pixels = struct.unpack_from("<H", data, t + 0x0E)[0], struct.unpack_from("<I", data, t + 0x14)[0]
    pixels5, blocks5 = struct.unpack_from("<II", data, t + 0x24)
    pal_info, pal_data = struct.unpack_from("<II", data, t + 0x34)
    pals = [(n, t + pal_data + struct.unpack_from("<H", e)[0] * 8) for n, e in entries(data, t + pal_info)]
    out = []
    for name, e in entries(data, t + info):
        p = struct.unpack_from("<I", e)[0]
        fmt, at = p >> 26 & 7, (p & 0xFFFF) * 8
        own = tuple(sorted((x for x in pals if x[0].startswith(name)), key=lambda x: len(x[0]))) or tuple(pals[:1])
        out.append(Texture(name, fmt, 8 << (p >> 20 & 7), 8 << (p >> 23 & 7), bool(p >> 29 & 1),
                           t + at + (pixels5 if fmt == 5 else pixels), t + blocks5 + at // 2, own))
    return out


def find(data, name):
    return next(x for x in textures(data) if x.name == name)


def real(name):
    """The file in the ROM that holds `name`."""
    return name.split(INSIDE)[0] + INSIDE[:-1] if INSIDE in name else name


def _blocks(data, x):
    """Format 5: (each block's mode and palette number, the one most blocks have)"""
    table = np.frombuffer(data[x.blocks:x.blocks + x.size // 2], "<u2")
    return table, int(np.bincount(table).argmax())


def part(data, inner):
    """`Icon.ntft_` or `Icon.ntfp_` out of the model file `data`."""
    name, kind = inner.split(".")
    x = find(data, name)
    if kind == "ntft_":
        return data[x.at:x.at + x.size]
    at = x.palettes[0][1]
    if x.format != 5:
        return data[at:at + (2 << nitro.TEX_BITS[x.format])]
    at += 4 * (_blocks(data, x)[1] & 0x3FFF)
    a, b = nitro.bgr555(data[at:at + 4]).astype(int)  # blocks of mode 3: two colours and two between them
    four = np.array([a, b, (a * 5 + b * 3) // 8, (a * 3 + b * 5) // 8]) * 31 // 255
    return (four[:, 0] | four[:, 1] << 5 | four[:, 2] << 10).astype("<u2").tobytes()


def fold(files, read):
    """{file: bytes} with the pixels of `..nsbmd_/Icon.ntft_` put into their models; read(name) = a file as it was."""
    out = {n: d for n, d in files.items() if INSIDE not in n}
    for name, pixels in files.items():
        if INSIDE in name:
            data = out.get(real(name)) or read(real(name))
            x = find(data, name.split(INSIDE)[1].split(".")[0])
            if len(pixels) != x.size:
                raise ValueError(f"{name}: {len(pixels)} bytes, not {x.size}")
            old, data = data[x.at:x.at + x.size], data[:x.at] + pixels + data[x.at + x.size:]
            if x.format == 5:  # a redrawn block gets the usual two colours: in some blocks of KanTex one of the two is white
                table, usual = _blocks(data, x)
                table = np.where(np.frombuffer(old, "<u4") != np.frombuffer(pixels, "<u4"), usual, table)
                data = data[:x.blocks] + table.astype("<u2").tobytes() + data[x.blocks + x.size // 2:]
            out[real(name)] = data
    return out


def picture(data, x):
    raw, at = data[x.at:x.at + x.size], x.palettes[0][1]
    pal = nitro.bgr555(data[at:at + 2048][:len(data[at:at + 2048]) // 2 * 2]).astype(np.uint8)
    if x.format == 5:
        return nitro.render_4x4(raw, data[x.blocks:x.blocks + x.size // 2], pal, x.width)
    px = nitro.unpack_bits(raw, nitro.TEX_BITS[x.format])
    rgba = nitro.texel_colours(x.format, pal)[px].reshape(x.height, x.width, 4)
    if x.format in (2, 3, 4) and not x.clear:
        rgba[..., 3] = 255
    return Image.fromarray(rgba, "RGBA")


def main():
    if sys.argv[1:] != ["extract"]:
        sys.exit(__doc__)
    src, out = nitro.REPO / "work/unpacked/data", nitro.REPO / "work/gfx/models"
    for path in sorted(src.rglob("*.nsbmd_")):
        data = path.read_bytes()
        for x in textures(data):
            target = out / path.stem / f"{x.name}.png"
            target.parent.mkdir(parents=True, exist_ok=True)
            picture(data, x).save(target)
            print(f"{path.relative_to(src).as_posix()}\t{x.name}\tformat {x.format}\t{x.width}x{x.height}\t{' '.join(p[0] for p in x.palettes)}")


if __name__ == "__main__":
    main()

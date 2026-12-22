"""The game's few real strings (docs/re/text.md) <-> script/strings.tsv.

  python -X utf8 tools/romtext.py extract   fill the jp column of script/strings.tsv from the ROM (keeps en and notes)

script/strings.tsv: id; place (`banner` or `arm9`); offset in it (hex); size of the slot in bytes; jp; en; notes.
Line breaks are written \\n and \\r\\n, as the game stores them. banner_1..6 are the title in the six banner languages.
"""
import argparse
import struct
import sys
from pathlib import Path

import build
import check_rom
import ndsimage

TABLE = Path(__file__).resolve().parent.parent / "script/strings.tsv"
COLUMNS = ["id", "place", "offset", "size", "jp", "en", "notes"]
BANNER = 0x68  # header field: banner offset
BANNER_CRC = 0x20, 0x840  # the part its CRC (at +2) covers


def rows():
    lines = TABLE.read_text(encoding="utf-8").splitlines()
    assert lines[0].split("\t") == COLUMNS
    return [dict(zip(COLUMNS, line.split("\t"), strict=True)) for line in lines[1:]]


def decode(raw):
    text = raw.decode("utf-16-le")
    return text[:text.index("\0")].replace("\r", "\\r").replace("\n", "\\n")


def encode(text, size):
    """UTF-16 with its NUL, the rest of the slot zero-filled."""
    raw = (text.replace("\\r", "\r").replace("\\n", "\n") + "\0").encode("utf-16-le")
    if len(raw) > size:
        raise ValueError(f"{text!r}: {len(raw)} bytes, room for {size}")
    return raw.ljust(size, b"\0")


def crc16(data):
    c = 0xFFFF
    for b in data:
        c ^= b
        for _ in range(8):
            c = c >> 1 ^ (0xA001 if c & 1 else 0)
    return c


def write(place, data, texts):
    """`data` (the banner or the unpacked ARM9) with {id: text} written into its slots."""
    out = bytearray(data)
    for r in rows():
        if r["place"] == place and r["id"] in texts:
            at, size = int(r["offset"], 16), int(r["size"])
            out[at:at + size] = encode(texts[r["id"]], size)
    if place == "banner":
        struct.pack_into("<H", out, 2, crc16(out[slice(*BANNER_CRC)]))
    return bytes(out)


def places(image):
    """{place: bytes} of a ROM image."""
    at = struct.unpack_from("<I", image, BANNER)[0]
    start, size = struct.unpack_from("<I", image, 0x20)[0], struct.unpack_from("<I", image, 0x2C)[0]
    return {"banner": image[at:at + BANNER_CRC[1]], "arm9": bytes(ndsimage.decompress_arm9(image[start:start + size]))}


def extract():
    check_rom.check()
    data = places(build.ROM.read_bytes())
    table = rows()
    for r in table:
        at = int(r["offset"], 16)
        r["jp"] = decode(data[r["place"]][at:at + int(r["size"])])
    with open(TABLE, "w", encoding="utf-8", newline="\n") as f:
        f.write("\t".join(COLUMNS) + "\n")
        f.writelines("\t".join(r[c] for c in COLUMNS) + "\n" for r in table)
    print(f"{len(table)} strings -> script/strings.tsv")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("extract",))
    ap.parse_args()
    sys.exit(extract())

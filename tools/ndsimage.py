"""Rebuild the game image from its parts, with the original's own compressors, so no edits give the same bytes back.

  python -X utf8 tools/ndsimage.py          rebuild with no edits, every file recompressed; exit 0 if identical
  python -X utf8 tools/ndsimage.py --align 4 --out work/packed.nds    the same files closer together (boot test)

In the build: rebuild(orig, {"data/2d/x.NCGR_": new decompressed bytes}, arm9=new decompressed ARM9).
Formats and layout: docs/re/files.md.
"""
import argparse
import concurrent.futures
import os
import struct
import sys
from pathlib import Path

import ndspy.codeCompression
import ndspy.lz10
import ndspy.rom
from ndspy import _common

import nitro

ARM9_RAM = 0x02000000
ARM9_PLAIN = 0x4000        # the start of the ARM9 (secure area) is stored as is
ARM9_END_WORD = 0xB10      # module params: RAM address of the end of the compressed ARM9
FOOTER = 12                # word 0xDEC00621 and two offsets after the ARM9, not counted in its size
SIGNATURE = 0x88           # Download Play signature after the used area


class TooBig(SystemExit):
    """The image doesn't fit the cartridge."""


def _matches(data, start_dist, max_dist, overlap):
    """Greedy LZ tokens as (position, length, distance): the longest match, the nearest one of that length.
    Distance 0 is a literal byte. Without `overlap`, a match may not run into the bytes it writes."""
    rfind, i, n = data.rfind, 0, len(data)
    while i < n:
        lo, limit, size, dist = max(0, i - max_dist), min(18, n - i), 1, 0
        length = 3
        if i >= start_dist:
            while length <= limit:
                at = rfind(data[i:i + length], lo, i - start_dist + length if overlap else i)
                if at < 0:
                    break
                while length < limit and data[at + length] == data[i + length] and (overlap or at + length < i):
                    length += 1
                size, dist = length, i - at
                length += 1
        yield i, size, dist
        i += size


def _encode(data, base_dist, start_dist, max_dist, overlap):
    """(token stream, (its length, the bytes it unpacks to) at the last point where it has saved the most)."""
    out, best, flag_at, bit = bytearray(), (0, 0), 0, 0
    for pos, size, dist in _matches(data, start_dist, max_dist, overlap):
        if not bit:
            flag_at, bit = len(out), 0x80
            out.append(0)
        if dist:
            out[flag_at] |= bit
            out += ((size - 3) << 12 | (dist - base_dist)).to_bytes(2, "big")
        else:
            out.append(data[pos])
        bit >>= 1
        if pos + size - len(out) >= best[1] - best[0]:
            best = len(out), pos + size
    return out, best


def lz10(data):
    """One LZ10 stream, byte for byte as the original's tool wrote it. No match is nearer than 4 bytes."""
    if len(data) >= 1 << 24:
        raise ValueError("LZ10 holds less than 16 MiB")
    return bytes(b"\x10" + len(data).to_bytes(3, "little") + _encode(data, 1, 4, 4096, True)[0])


def compress_arm9(data):
    """The decompressed ARM9 -> its stored form (LZ from the end backwards), byte for byte as the original's tool."""
    packed, (length, unpacked) = _encode(bytes(data[ARM9_PLAIN:])[::-1], 3, 3, 4098, False)
    # It unpacks in place, so past the point of the biggest saving it would overwrite bytes still to be read: from
    # there on the data stays plain. In the original that point is the very end.
    plain = len(data) - unpacked
    pad = -(plain + length) % 4
    size = plain + length + pad + 8
    out = bytearray(data[:plain]) + packed[:length][::-1] + b"\xff" * pad
    out += struct.pack("<II", (pad + 8) << 24 | (size - plain), len(data) - size)
    struct.pack_into("<I", out, ARM9_END_WORD, ARM9_RAM + size)
    return bytes(out)


def decompress_arm9(stored):
    return bytes(ndspy.codeCompression.decompress(stored))


def pack_file(name, data):
    """A file's stored form: names that end in `_` are compressed."""
    return lz10(data) if name.endswith("_") else bytes(data)


def unpack_file(name, stored):
    return bytes(ndspy.lz10.decompress(stored)) if name.endswith("_") else stored


def file_ids(orig):
    """{path in the ROM: file id}"""
    return {name: i for i, name in nitro.rom_names(ndspy.rom.NintendoDSRom(orig)).items()}


def spans(orig):
    """[(start, end)] of every file, by file id."""
    fat, size = struct.unpack_from("<II", orig, 0x48)
    return list(struct.iter_unpack("<II", orig[fat:fat + size]))


def rebuild(orig, files=None, arm9=None, align=512):
    """The image with `files` ({path: decompressed bytes}) and `arm9` (decompressed) in place of the originals.
    Files that aren't named keep their stored bytes. Exits if the result doesn't fit the cartridge."""
    ids = file_ids(orig)
    unknown = sorted(set(files or {}) - set(ids))
    if unknown:
        sys.exit(f"not in the ROM: {', '.join(unknown[:5])}")
    jobs = sorted((files or {}).items(), key=lambda j: -len(j[1]))
    if len(jobs) > 50:
        with concurrent.futures.ProcessPoolExecutor(max(1, (os.cpu_count() or 2) // 2)) as pool:
            packed = list(pool.map(pack_file, *zip(*jobs), chunksize=8))
    else:
        packed = [pack_file(*j) for j in jobs]
    stored = {ids[name]: data for (name, _), data in zip(jobs, packed)}
    return assemble(orig, stored, compress_arm9(arm9) if arm9 is not None else None, align)


def assemble(orig, stored, arm9=None, align=512):
    """Lay the image out again. `stored` ({file id: bytes}) and `arm9` are in their stored form."""
    def u32(at):
        return struct.unpack_from("<I", orig, at)[0]

    def part(field, size):
        return orig[u32(field):u32(field) + size]

    out = bytearray(orig[:u32(0x20)])

    def add(field, data, fill=b"\0"):
        out.extend(fill * (-len(out) % 512))
        struct.pack_into("<I", out, field, len(out))
        out.extend(data)

    a9_size = u32(0x2C)
    if arm9 is None:
        arm9 = part(0x20, a9_size)
    struct.pack_into("<I", out, 0x2C, len(arm9))
    add(0x20, arm9 + orig[u32(0x20) + a9_size:][:FOOTER])
    add(0x30, part(0x30, u32(0x3C)))
    add(0x40, part(0x40, u32(0x44)))
    add(0x48, bytes(u32(0x4C)))  # the file table, filled in below
    add(0x68, part(0x68, 0x840))
    out.extend(b"\xff" * (-len(out) % 512))

    fat, old = struct.unpack_from("<I", out, 0x48)[0], spans(orig)
    for i in sorted(range(len(old)), key=lambda i: old[i]):  # the cartridge's order isn't the id order
        out.extend(b"\xff" * (-len(out) % align))
        start = len(out)
        out.extend(stored[i] if i in stored else orig[old[i][0]:old[i][1]])
        struct.pack_into("<II", out, fat + 8 * i, start, len(out))

    used = u32(0x80)
    struct.pack_into("<I", out, 0x80, len(out))
    out.extend(orig[used:used + SIGNATURE])
    if len(out) > len(orig):
        raise TooBig(f"the image is {len(out) - len(orig)} bytes too big for the cartridge")
    out.extend(b"\xff" * (len(orig) - len(out)))
    if out[:0x15E] != orig[:0x15E]:
        # Flashcart menus and nds-bootstrap know a game by its header CRC, so keep it: two unused bytes make up for
        # the changed fields.
        out[0xBE:0xC0] = _crc_fill(out[:0xBE], out[0xC0:0x15E], struct.unpack_from("<H", orig, 0x15E)[0])
    return bytes(out)


def _crc_fill(head, tail, want):
    """The 2 bytes that make the CRC-16 of head + them + tail equal `want`."""
    def back(crc, bits):
        for _ in range(bits):
            crc = ((crc ^ 0xA001) << 1 | 1) if crc & 0x8000 else crc << 1
        return crc
    for b in reversed(tail):
        want = back(want, 8) ^ b
    return (back(want, 16) ^ _common.crc16(head)).to_bytes(2, "little")


def _repack(job):
    name, stored = job
    return pack_file(name, unpack_file(name, stored))


def repack_all(orig):
    """Every file and the ARM9 unpacked and packed again: ({file id: stored bytes}, stored ARM9)."""
    ids, where = file_ids(orig), spans(orig)
    jobs = sorted(((name, orig[slice(*where[i])]) for name, i in ids.items()), key=lambda j: -len(j[1]))
    with concurrent.futures.ProcessPoolExecutor(max(1, (os.cpu_count() or 2) // 2)) as pool:
        stored = dict(zip((ids[name] for name, _ in jobs), pool.map(_repack, jobs, chunksize=16)))
    at, size = struct.unpack_from("<I", orig, 0x20)[0], struct.unpack_from("<I", orig, 0x2C)[0]
    return stored, compress_arm9(decompress_arm9(orig[at:at + size]))


def main():
    import check_rom
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--align", type=int, default=512, help="file alignment (the original's is 512)")
    ap.add_argument("--out", type=Path, help="write the image here")
    args = ap.parse_args()
    orig = check_rom.check()[0].read_bytes()
    stored, arm9 = repack_all(orig)
    where, names = spans(orig), {i: name for name, i in file_ids(orig).items()}
    bad = [names[i] for i, data in stored.items() if data != orig[slice(*where[i])]]
    out = assemble(orig, stored, arm9, args.align)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_bytes(out)
    print(f"{len(stored)} files repacked, {len(bad)} differ {bad[:5]}; "
          f"used {struct.unpack_from('<I', out, 0x80)[0]:#x} of {len(out):#x}")
    if args.align == 512:
        if out != orig:
            sys.exit(f"not identical: first difference at {next(i for i, (a, b) in enumerate(zip(out, orig)) if a != b):#x}")
        print("identical")


if __name__ == "__main__":
    main()

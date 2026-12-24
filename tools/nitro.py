"""Read-only access to the game's files: unpack the NitroFS and render its Nitro 2D/3D graphics to PNG.

  python -X utf8 tools/nitro.py unpack [--out work/unpacked]
  python -X utf8 tools/nitro.py render [--src work/unpacked] [--out work/gfx/survey]

Files whose extension ends in `_` are LZ10-compressed whole; they are unpacked decompressed under the same name.
arm9.bin is BLZ-compressed ("backwards LZ"); unpack writes the decompressed image as arm9_dec.bin.

`render` writes one PNG per NSCR (screen), per NCER cell bank (all its cells in a grid) and per ntft/ntfi texture,
plus NCGR sheets no screen or bank uses. index.tsv lists: png, kind, source files, size, sha1 of the pixels, the
png it duplicates (empty for the first copy).
"""
import argparse
import collections
import concurrent.futures
import hashlib
import os
import re
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

REPO = Path(__file__).resolve().parent.parent
WORKERS = min(max((os.cpu_count() or 2) // 2, 1), 6)  # processes at once; check.py runs two sets: more ran out of memory (16 GB)

# Stand-in for a file whose palette lives in another folder: index * 17, repeating every 16 colours.
GREY = np.stack([np.arange(4096) % 16 * 17] * 3, 1).astype(np.uint8)

OBJ_SIZES = {
    (0, 0): (8, 8), (0, 1): (16, 16), (0, 2): (32, 32), (0, 3): (64, 64),
    (1, 0): (16, 8), (1, 1): (32, 8), (1, 2): (32, 16), (1, 3): (64, 32),
    (2, 0): (8, 16), (2, 1): (8, 32), (2, 2): (16, 32), (2, 3): (32, 64),
}


def rom_names(rom):
    names = {}

    def walk(folder, prefix):
        for i, name in enumerate(folder.files):
            names[folder.firstID + i] = prefix + name
        for name, sub in folder.folders:
            walk(sub, prefix + name + "/")

    walk(rom.filenames, "")
    return names


def unpack(out):
    import ndspy.codeCompression
    import ndspy.lz10
    import ndspy.rom
    import check_rom
    rom = ndspy.rom.NintendoDSRom.fromFile(str(check_rom.check()[0]))
    out = Path(out).resolve()
    for i, name in rom_names(rom).items():
        data = rom.files[i]
        if name.endswith("_"):
            data = ndspy.lz10.decompress(data)
        path = (out / name).resolve()
        if not path.is_relative_to(out):
            sys.exit(f"file name leaves the output folder: {name!r}")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    (out / "arm9.bin").write_bytes(rom.arm9)
    (out / "arm9_dec.bin").write_bytes(ndspy.codeCompression.decompress(rom.arm9))
    (out / "arm7.bin").write_bytes(rom.arm7)
    print(f"{len(rom.files)} files -> {out}")


def chunks(data):
    """{magic: chunk body} of a Nitro file (little-endian magics, as stored)."""
    head, count = struct.unpack_from("<HH", data, 0x0C)
    res, pos = {}, head
    for _ in range(count):
        magic, size = struct.unpack_from("<4sI", data, pos)
        end = pos + size
        if end < len(data) and not data[end:end + 4].isalpha():  # s02/06b/obj.NCER: size without its header
            end += 8
        res.setdefault(magic, data[pos + 8:end])
        pos = end
    return res


def bgr555(raw):
    c = np.frombuffer(raw[:len(raw) // 2 * 2], "<u2").astype(np.uint32)
    return np.stack([((c >> s) & 31) * 255 // 31 for s in (0, 5, 10)], axis=1).astype(np.uint8)


def load_nclr(path):
    ch = chunks(path.read_bytes())
    body = ch[b"TTLP"]
    size, off = struct.unpack_from("<II", body, 8)
    cols = bgr555(body[off:])
    fmt = struct.unpack_from("<I", body, 0)[0]
    pal = np.zeros((4096, 3), np.uint8)
    if b"PMCP" in ch:  # partial palette: the listed 16-colour (or 256-colour) slots only
        n, _, tab = struct.unpack_from("<HHI", ch[b"PMCP"], 0)
        slots = struct.unpack_from(f"<{n}H", ch[b"PMCP"], tab)
        step = 16 if fmt == 3 else 256
        for i, s in enumerate(slots):
            part = cols[i * step:(i + 1) * step]
            pal[s * step:s * step + len(part)] = part
    else:
        pal[:len(cols)] = cols[:4096]
    return pal


def load_ncgr(path):
    body = chunks(path.read_bytes())[b"RAHC"]
    h, w, fmt, mapping, linear, size, off = struct.unpack_from("<HHIIIII", body, 0)
    raw = np.frombuffer(body[off:off + size], np.uint8)
    if fmt == 3:
        raw = np.stack([raw & 15, raw >> 4], axis=1).reshape(-1)
    n = len(raw) // 64
    return raw[:n * 64].reshape(n, 8, 8), 4 if fmt == 3 else 8, mapping, w


def put(canvas, mask, tile, x, y, base):
    h, w = canvas.shape[:2]
    if x <= -8 or y <= -8 or x >= w or y >= h:
        return
    y0, x0, y1, x1 = max(y, 0), max(x, 0), min(y + 8, h), min(x + 8, w)
    t = tile[y0 - y:y1 - y, x0 - x:x1 - x]
    on = t != 0
    canvas[y0:y1, x0:x1][on] = t[on].astype(np.uint16) + base
    mask[y0:y1, x0:x1][on] = True


def render_nscr(path, tiles, bpp, pal):
    body = chunks(path.read_bytes())[b"NRCS"]
    w, h, kind, size = struct.unpack_from("<HHII", body, 0)
    cv, mask = np.zeros((h, w), np.uint16), np.zeros((h, w), bool)
    affine8 = (kind >> 16) == 1
    ents = np.frombuffer(body[12:12 + size], np.uint8 if affine8 else "<u2")
    block_w = min(w, 256)
    for i, e in enumerate(ents.tolist()):
        block, k = divmod(i, (block_w // 8) * (min(h, 256) // 8))
        x = k % (block_w // 8) * 8 + block % max(w // 256, 1) * 256
        y = k // (block_w // 8) * 8 + block // max(w // 256, 1) * 256
        t = e if affine8 else e & 0x3FF
        if t >= len(tiles):
            continue
        tile = tiles[t]
        base = 0
        if not affine8:
            if e & 0x400:
                tile = tile[:, ::-1]
            if e & 0x800:
                tile = tile[::-1]
            base = (e >> 12) * (16 if bpp == 4 else (256 if kind & 0xFFFF else 0))
        put(cv, mask, tile, x, y, base)
    return to_image(cv, mask, pal)


def read_cells(path):
    body = chunks(path.read_bytes())[b"KBEC"]
    n, attr, off, mapping = struct.unpack_from("<HHII", body, 0)
    step = 16 if attr & 1 else 8
    oams = off + n * step
    cells = []
    for i in range(n):
        cnt, _, start = struct.unpack_from("<HHI", body, off + i * step)
        cells.append([struct.unpack_from("<HHH", body, oams + start + 6 * j) for j in range(cnt)])
    return cells, mapping


def cell_objs(cell):
    for a0, a1, a2 in cell:
        if (a0 >> 8) & 3 == 2:  # disabled
            continue
        w, h = OBJ_SIZES.get((a0 >> 14, a1 >> 14), (8, 8))
        y = (a0 & 0xFF) - (256 if a0 & 0x80 else 0)
        x = (a1 & 0x1FF) - (512 if a1 & 0x100 else 0)
        affine = bool(a0 & 0x100)
        if affine and a0 & 0x200:  # double-size box: the picture sits in its middle
            x, y = x + w // 2, y + h // 2
        yield x, y, w, h, a2 & 0x3FF, a2 >> 12, bool(a0 & 0x2000), \
            (not affine and bool(a1 & 0x1000)), (not affine and bool(a1 & 0x2000))


def render_cell(cell, tiles, mapping, pal):
    objs = list(cell_objs(cell))
    if not objs:
        return None
    x0, y0 = min(o[0] for o in objs), min(o[1] for o in objs)
    x1, y1 = max(o[0] + o[2] for o in objs), max(o[1] + o[3] for o in objs)
    cv, mask = np.zeros((y1 - y0, x1 - x0), np.uint16), np.zeros((y1 - y0, x1 - x0), bool)
    shift = {0: 0, 1: 1, 2: 2, 3: 3}.get(mapping & 0xFF, 0)
    for x, y, w, h, t, p, eight, hf, vf in reversed(objs):
        tw, th = w // 8, h // 8
        if mapping == 0xFF:  # 2D mapping: a 32-column (4bpp) or 16-column (8bpp) sheet
            first, stride = (t // 2 if eight else t), (16 if eight else 32)
        else:
            first, stride = (t << shift) // (2 if eight else 1), tw
        for r in range(th):
            for c in range(tw):
                idx = first + r * stride + c
                if idx >= len(tiles):
                    continue
                tile = tiles[idx]
                if hf:
                    tile = tile[:, ::-1]
                if vf:
                    tile = tile[::-1]
                put(cv, mask, tile, x - x0 + (tw - 1 - c if hf else c) * 8,
                    y - y0 + (th - 1 - r if vf else r) * 8, 0 if eight else p * 16)
    return to_image(cv, mask, pal)


def to_image(cv, mask, pal):
    rgba = np.zeros(cv.shape + (4,), np.uint8)
    rgba[..., :3] = pal[np.minimum(cv, len(pal) - 1)]
    rgba[..., 3] = mask * 255
    return Image.fromarray(rgba, "RGBA")


def grid_spots(sizes, width=512, gap=4):
    """Places for boxes of these (w, h) in rows, and the size of the whole grid: [(x, y)], w, h."""
    x = y = row = 0
    spots = []
    for w, h in sizes:
        if x and x + w > width:
            x, y, row = 0, y + row + gap, 0
        spots.append((x, y))
        x, row = x + w + gap, max(row, h)
    return spots, max(s[0] + w for s, (w, _) in zip(spots, sizes)), y + row


def grid(images):
    spots, w, h = grid_spots([im.size for im in images])
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for s, im in zip(spots, images):
        out.paste(im, s)
    return out


def best(cands, stem):
    """The candidate whose stem shares the longest prefix with `stem` (exact match first)."""
    def score(p):
        s = p.name.split(".")[0]
        n = 0
        while n < min(len(s), len(stem)) and s[n] == stem[n]:
            n += 1
        return (s == stem, n, -len(s))
    cands = sorted(cands)
    return max(cands, key=score) if cands else None


def pal_for(stem, pals):
    """Palette file of a tile/screen/cell file: `bg1_s` uses `bg_s`; else the same or the closest name."""
    m = re.match(r"([a-z]+?)\d*_([ms])$", stem)
    if m:
        for p in pals:
            if p.name.split(".")[0] == f"{m[1]}_{m[2]}":
                return p
    return best(pals, stem)


def textures():
    """{name under data/3d: (DS texture format, width, palette file)}: script/textures.tsv. The files carry neither, so
    the table holds what the game passes to its loader (tools/debug/texlog.lua); see its `source` column."""
    lines = (REPO / "script/textures.tsv").read_text(encoding="utf-8").splitlines()[1:]
    return {n: (int(f), int(w), pal) for n, f, w, pal, _ in (line.split("\t") for line in lines)}


# Bits per pixel by DS texture format: 1 A3I5, 2 4 colours, 3 16 colours, 4 256 colours, 5 4x4 blocks, 6 A5I3.
TEX_BITS = {1: 8, 2: 2, 3: 4, 4: 8, 5: 2, 6: 8}


def unpack_bits(raw, bits):
    """Pixel values, lowest bits first, as the DS stores 2- and 4-bit pixels."""
    raw = np.frombuffer(raw, np.uint8)
    return np.stack([(raw >> s) & ((1 << bits) - 1) for s in range(0, 8, bits)], 1).reshape(-1)


def pack_bits(px, bits):
    px = np.asarray(px, np.uint8).reshape(-1, 8 // bits)
    return np.bitwise_or.reduce(px << np.arange(0, 8, bits, dtype=np.uint8), axis=1).astype(np.uint8).tobytes()


def texel_colours(fmt, pal):
    """RGBA of each of the 256 values a pixel of a format 1, 2, 3, 4 or 6 texture can have."""
    v = np.arange(256)
    if fmt == 1:
        index, alpha = v & 31, (v >> 5) * 36
    elif fmt == 6:
        index, alpha = v & 7, (v >> 3) * 8
    else:
        index, alpha = v, np.where(v == 0, 0, 255)
    return np.column_stack([pal[np.minimum(index, len(pal) - 1)], alpha]).astype(np.uint8)


def render_4x4(raw, info, pal, w):
    """Format 5 (4x4 blocks, 2 bits a pixel); info = one u16 per block: palette offset / 2, mode in bits 14-15."""
    blocks = np.frombuffer(raw, "<u4")
    info = np.frombuffer(info, "<u2")
    h = len(blocks) * 16 // w
    out = np.zeros((h, w, 4), np.uint8)
    pal = np.vstack([pal, np.zeros((8, 3), np.uint8)]).astype(np.uint16)
    for i, (b, e) in enumerate(zip(blocks.tolist(), info.tolist())):
        at, mode = min((e & 0x3FFF) * 2, len(pal) - 4), e >> 14
        c = np.zeros((4, 4), np.uint16)
        c[:, 3] = 255
        c[:4, :3] = pal[at:at + 4]
        if mode in (1, 3):
            c0, c1 = pal[at], pal[at + 1]
            c[2, :3] = (c0 + c1) // 2 if mode == 1 else (c0 * 5 + c1 * 3) // 8
            c[3, :3] = 0 if mode == 1 else (c0 * 3 + c1 * 5) // 8
        if mode in (0, 1):
            c[3, 3] = 0
        idx = np.array([(b >> (2 * k)) & 3 for k in range(16)]).reshape(4, 4)
        x, y = i % (w // 4) * 4, i // (w // 4) * 4
        out[y:y + 4, x:x + 4] = c[idx]
    return Image.fromarray(out, "RGBA")


def render_texture(path, fmt, w, pal_path):
    raw, pal = path.read_bytes(), bgr555(pal_path.read_bytes())
    if fmt == 5:
        return render_4x4(raw, path.with_name(path.name.replace(".ntft", ".ntfi")).read_bytes(), pal, w)
    return Image.fromarray(texel_colours(fmt, pal)[unpack_bits(raw, TEX_BITS[fmt])].reshape(-1, w, 4), "RGBA")


NAME = re.compile(rb"mv/[A-Za-z0-9_/]+")


def omv_tracks(data):
    """Keyframe lists of file names in a movie script (.omv): [(offset, [(time, name), ..]), ..].

    A list is a u32 count, then per key a u32 time and a 24-byte NUL-padded name (junk after the NUL).
    """
    tracks, end = [], 0
    for m in NAME.finditer(data):
        a = m.start()
        if a < end or a < 8:
            continue
        n = struct.unpack_from("<I", data, a - 8)[0]
        if not 1 <= n <= 500 or a - 4 + n * 28 > len(data):
            continue
        keys = [(struct.unpack_from("<I", data, a - 4 + 28 * i)[0],
                 data[a + 28 * i:a + 28 * i + 24].split(b"\0")[0].decode("ascii", "replace")) for i in range(n)]
        tracks.append((a, keys))
        end = a - 4 + n * 28
    return tracks


def at_time(keys, t):
    return ([k[1] for k in keys if k[0] <= t] or [keys[0][1]])[-1]


def script_pairs(src):
    """What the movie scripts draw: {(screen, tiles, palette)}, {(cells, tiles, palette)}; names without extension."""
    mv = src / "data/2d"
    screens, cells = set(), set()
    for f in sorted((src / "data/mov").rglob("*.omv*")):
        data = f.read_bytes()
        names = {m.start(): m.group().decode() for m in NAME.finditer(data)}
        # Sprites: three 24-byte names in a row (cells, tiles, palette), no key times.
        cells.update((n, names[a + 24], names[a + 48]) for a, n in names.items()
                     if a + 24 in names and a + 48 in names and (mv / (n + ".NCER_")).exists())
        tracks = omv_tracks(data)
        pals = {}
        for i, (a, keys) in enumerate(tracks):
            name = keys[0][1]
            if (mv / (name + ".NSCR_")).exists() and i + 1 < len(tracks) and \
                    tracks[i + 1][0] == a + len(keys) * 28 + 5:
                tiles = tracks[i + 1][1]
                pal = pals.get(bool(re.search(r"_m[a-z]?$", name))) or pals.get(False) or pals.get(True)
                for t in sorted({k[0] for k in keys} | {k[0] for k in tiles}):
                    screens.add((at_time(keys, t), at_time(tiles, t), at_time(pal, t) if pal else ""))
            elif (mv / (name + ".NCLR_")).exists() and not pals:
                # The main screen's palette list, then the sub screen's right behind it. The main one can be a
                # placeholder from another scene, or empty (not in `tracks`): then the lone one tells by its name.
                sub = tracks[i + 1] if i + 1 < len(tracks) else (0, [])
                if sub[0] == a + len(keys) * 28 + 5 and (mv / (sub[1][0][1] + ".NCLR_")).exists():
                    pals = {True: keys, False: sub[1]}
                else:
                    pals = {bool(re.search(r"_m[a-z]?$", name)): keys}
    return screens, cells


def save_png(out, im, rel, kind, files):
    if im is None or not np.asarray(im)[..., 3].any():
        return (rel, kind, files, "0x0", "", "(empty)")
    sha = hashlib.sha1(np.asarray(im).tobytes() + repr(im.size).encode()).hexdigest()[:16]
    p = out / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    im.save(p)
    return (rel, kind, files, f"{im.width}x{im.height}", sha, "")


def render_scripted(job):
    """Render a chunk of script_pairs() entries: (src, out, [(kind, first, tiles, palette, png)])."""
    src, out, items = job
    rows, errors = [], []
    for kind, first, tiles_name, pal_name, rel in items:
        base = src / "data/2d"
        ext = ".NSCR_" if kind == "screen" else ".NCER_"
        try:
            tiles, bpp, cg_map, _ = load_ncgr(base / (tiles_name + ".NCGR_"))
            pal_path = base / (pal_name + ".NCLR_")
            pal = load_nclr(pal_path) if pal_name and pal_path.exists() else GREY
            if kind == "screen":
                im = render_nscr(base / (first + ext), tiles, bpp, pal)
            else:
                ims = [render_cell(c, tiles, 0xFF if cg_map == 0 else cg_map >> 20, pal)
                       for c in read_cells(base / (first + ext))[0]]
                ims = [i for i in ims if i]
                im = grid(ims) if ims else None
            rows.append(save_png(out, im, rel, kind, f"{first}{ext} {tiles_name}.NCGR_ {pal_name}.NCLR_"))
        except Exception as e:  # survey tool: list the file and go on
            errors.append(f"{first}{ext} + {tiles_name}: {type(e).__name__}: {e}")
    return rows, errors


def render_all(src, out):
    """Movie graphics as the scripts pair them, everything else by name; one process per core."""
    out.mkdir(parents=True, exist_ok=True)
    items = []
    for kind, pairs in zip(("screen", "cells"), script_pairs(src)):
        seen_first = collections.Counter()
        for first, tiles, pal in sorted(pairs):
            if not (src / "data/2d" / (tiles + ".NCGR_")).exists():
                continue
            seen_first[first] += 1
            n = "" if seen_first[first] == 1 else f"~{seen_first[first]}"
            items.append((kind, first, tiles, pal, f"2d/{first}{n}.{kind}.png"))
    folders = [p for p in sorted((src / "data").rglob("*")) if p.is_dir() and
               "2d/mv" not in p.relative_to(src).as_posix() and p.name != "seq"]
    rows, errors = [], []
    with concurrent.futures.ProcessPoolExecutor(WORKERS) as pool:
        jobs = [pool.submit(render_scripted, (src, out, items[i::WORKERS * 4])) for i in range(WORKERS * 4)]
        jobs += [pool.submit(render_folder, (src, out, f)) for f in folders]
        for j in jobs:
            r, e = j.result()
            rows += r
            errors += e
    first_of, final = {}, []
    for r in sorted(rows):
        dup = r[5] or (first_of.get(r[4], "") if r[4] else "")
        if r[4] and not dup:
            first_of[r[4]] = r[0]
        elif r[4]:
            (out / r[0]).unlink()
        final.append(r[:5] + (dup,))
    with open(out / "index.tsv", "w", encoding="utf-8", newline="\n") as f:
        f.write("png\tkind\tfiles\tsize\tsha\tdup_of\n")
        f.writelines("\t".join(r) + "\n" for r in final)
    (out / "errors.txt").write_text("\n".join(errors) + "\n", encoding="utf-8")
    drawn = {n.lower() for i in items for n in i[1:4]}  # scripts write In_02_a for the file IN_02_a
    left = sorted(p.relative_to(src / "data/2d").as_posix() for p in (src / "data/2d/mv").rglob("*.N[SC]*_")
                  if p.relative_to(src / "data/2d").as_posix().split(".")[0].lower() not in drawn)
    (out / "unreferenced.txt").write_text("\n".join(left) + "\n", encoding="utf-8")
    print(f"{len(left)} movie graphics files no script draws: unreferenced.txt")
    print(f"{len(final)} renders, {sum(not r[5] for r in final)} unique, {len(errors)} errors -> {out}")
    return 0


def render_folder(job):
    """Pair a non-movie folder's files by name (the ARM9 loads them by path, one stem per set)."""
    import model  # it uses this module
    src, out, folder = job
    rows, errors = [], []
    tex_table = textures()

    def save(im, rel, kind, files):
        rows.append(save_png(out, im, rel, kind, files))

    folders = {folder: collections.defaultdict(list)}
    for p in sorted(folder.iterdir()):
        if p.is_file():
            folders[folder][p.suffix.rstrip("_")].append(p)
    for folder, kinds in folders.items():
        rel = folder.relative_to(src / "data").as_posix()
        used = set()
        for kind, ext in (("screen", ".NSCR"), ("cells", ".NCER")):
            for p in kinds[ext]:
                stem = p.name.split(".")[0]
                cg = best(kinds[".NCGR"], stem)
                cl = pal_for(stem, kinds[".NCLR"])
                if not cg:  # its tiles live in another folder; the .omv script names both
                    errors.append(f"{rel}/{p.name}: no tiles beside it")
                    continue
                used.add(cg)
                try:
                    tiles, bpp, _, _ = load_ncgr(cg)
                    pal = load_nclr(cl) if cl else GREY
                    if kind == "screen":
                        im = render_nscr(p, tiles, bpp, pal)
                    else:
                        cells, _ = read_cells(p)
                        # The NCER's own mapping field is often junk (0x12FDE4); the NCGR's is right:
                        # 0 = 2D, 0x10 / 0x100010 / 0x200010 = 1D with a 32 / 64 / 128 KiB range.
                        cg_map = load_ncgr(cg)[2]
                        ims = [render_cell(c, tiles, 0xFF if cg_map == 0 else cg_map >> 20, pal) for c in cells]
                        ims = [i for i in ims if i]
                        im = grid(ims) if ims else None
                    save(im, f"{rel}/{stem}.{kind}.png", kind, f"{p.name} {cg.name} {cl.name if cl else '-'}")
                except Exception as e:  # survey tool: list the file and go on
                    errors.append(f"{rel}/{p.name}: {type(e).__name__}: {e}")
        for p in kinds[".NCGR"]:
            if p in used:
                continue
            stem = p.name.split(".")[0]
            cl = pal_for(stem, kinds[".NCLR"])
            try:
                tiles, bpp, _, w = load_ncgr(p)
                pal = load_nclr(cl) if cl else GREY
                cols = w if 0 < w <= 64 else 32
                ims = np.zeros((-(-len(tiles) // cols) * 8, cols * 8), np.uint16)
                mask = np.zeros(ims.shape, bool)
                for i, t in enumerate(tiles):
                    put(ims, mask, t, i % cols * 8, i // cols * 8, 0)
                save(to_image(ims, mask, pal), f"{rel}/{stem}.sheet.png", "sheet",
                     f"{p.name} {cl.name if cl else '-'}")
            except Exception as e:
                errors.append(f"{rel}/{p.name}: {type(e).__name__}: {e}")
        for p in kinds[".ntft"]:
            stem = p.name.split(".")[0]
            try:
                fmt, w, pal = tex_table[f"{rel}/{stem}".removeprefix("3d/")]
                save(render_texture(p, fmt, w, p.with_name(pal)), f"{rel}/{stem}.tex.png", "tex", f"{p.name} {pal}")
            except Exception as e:
                errors.append(f"{rel}/{p.name}: {type(e).__name__}: {e}")
        for p in kinds[".nsbmd"]:
            data = p.read_bytes()
            for x in model.textures(data):
                save(model.picture(data, x), f"{rel}/{p.name}/{x.name}.tex.png", "tex", f"{x.name}.ntft_ {x.name}.ntfp_")
    return rows, errors


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("unpack")
    p.add_argument("--out", type=Path, default=REPO / "work/unpacked")
    p = sub.add_parser("render")
    p.add_argument("--src", type=Path, default=REPO / "work/unpacked")
    p.add_argument("--out", type=Path, default=REPO / "work/gfx/survey")
    a = ap.parse_args()
    if a.cmd == "unpack":
        return unpack(a.out)
    return render_all(a.src, a.out)


if __name__ == "__main__":
    sys.exit(main())

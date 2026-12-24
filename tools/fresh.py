"""Which screenshots still show the game as the build is now? A one-word fix changes a few files of the ROM; a picture of a place
that loads none of them stays valid, so only the others are taken again (tools/debug/view.py --stale, tools/tour.py run).

A ROM is known by its parts: {path in lower case: hash of the stored file} and "code" (ARM9, ARM7, banner). Kept in
work/parts/<sha1 of the ROM>.json, written whenever screenshots are taken, so a later build can be compared with it.
What moves inside the image does not count: the game finds its files by name (tests/test_identity.py, docs/re/files.md).
"""
import functools
import hashlib
import json
import struct
from pathlib import Path

import ndsimage
import omv

REPO = Path(__file__).resolve().parent.parent
FOLDER = REPO / "work/parts"
PLAYER = {"3d/skip", "3d/touch_s"}  # what the movie player draws over every shot by itself; no movie script names it


def _sha(data):
    return hashlib.sha1(data).hexdigest()


@functools.cache
def parts(rom):
    """The parts of a ROM file; remembered for the next build."""
    data = Path(rom).read_bytes()
    place = FOLDER / f"{_sha(data)}.json"
    if not place.exists():
        spans = ndsimage.spans(data)
        out = {name.lower(): _sha(data[slice(*spans[i])]) for name, i in ndsimage.file_ids(data).items()}
        code = b""
        for offset, size in ((0x20, 0x2C), (0x30, 0x3C)):  # ARM9 and ARM7: where they begin, how long they are
            a, n = struct.unpack_from("<I", data, offset)[0], struct.unpack_from("<I", data, size)[0]
            code += data[a:a + n]
        a = struct.unpack_from("<I", data, 0x68)[0]
        out["code"] = _sha(code + data[a:a + 0x840])
        FOLDER.mkdir(parents=True, exist_ok=True)
        place.write_text(json.dumps(out), encoding="utf-8")
    return json.loads(place.read_text(encoding="utf-8"))


def known(sha1):
    """The parts of an earlier build, or {} when it was never written down."""
    place = FOLDER / f"{sha1}.json"
    return json.loads(place.read_text(encoding="utf-8")) if place.exists() else {}


def changed(old, new):
    """Paths that differ; everything when `old` is unknown or the code differs."""
    return {p for p in old.keys() | new.keys() if old.get(p) != new.get(p)}


@functools.cache
def shot_files():
    """{shot: names of its files without folder data/ and ending, in lower case} from the movie scripts"""
    out = {}
    for name, s in omv.shots().items():
        used = {n for tr in s.palettes.values() for _, n in tr}
        used |= {n for y in s.layers for tr in (y.maps, y.tiles) for _, n in tr} | {n for p in s.sprites for n in p.names}
        out[name] = {f"2d/{n}".lower() for n in used if n} | {f"mov/{name}".lower()} | PLAYER
    return out


def _bare(path):
    return path.removeprefix("data/").rsplit(".", 1)[0]


def stale_shots(names, old, new):
    """Those of the movie shots that look different, or may, in a ROM with the parts `new` than in one with `old`."""
    diff = changed(old, new)
    if not old or "code" in diff:
        return set(names)
    diff = {_bare(p) for p in diff}
    return {n for n in names if shot_files()[n] & diff}


def stale_run(log, old, new):
    """Would a run of the debug warp with this log (tools/debug/tourlog.lua) look different, or may it?"""
    diff = changed(old, new)
    if not old or "code" in diff:
        return True
    used, low = {line.split(" ", 1)[1].strip().lower() for line in log.splitlines() if line.startswith(("FILE ", "TEX ", "SHOT "))}, set()
    by_name = {n.lower(): f for n, f in shot_files().items()}
    for u in used:
        low |= by_name.get(u, set()) | {_bare(u), Path(_bare(u)).name if u.startswith("3d") or "/" not in u else _bare(u)}
    return any(_bare(p) in low or p.startswith("data/3d") and Path(_bare(p)).name in {Path(x).name for x in low} for p in diff)

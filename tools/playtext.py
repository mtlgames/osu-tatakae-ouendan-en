"""Human QA: names the pictures the game loaded before a report (humanqa.py --text-convert tools/playtext.py:convert).

Turns the FILE and TEX lines of tools/debug/playlog.lua into TEXT lines with the picture numbers of build/strings.tsv
(written by `tools/tour.py cover`'s sheets step; same numbering as tools/marker.py). humanqa.py may hand over one line at a
time, so a picture counts as soon as its map is read (textures: the texture itself), without waiting for its tiles.
"""
import collections
from pathlib import Path

import marker
import model


def lookup():
    """{file as the game names it, in small letters: [picture numbers]}, the same for textures by bare name"""
    files, textures = collections.defaultdict(list), collections.defaultdict(list)
    for n, p in marker.numbered()[0].items():
        if p.kind == "tex":
            textures[Path(model.real(p.tiles)).stem.lower()].append(n)
        else:
            files[p.map.lower().removesuffix("_")].append(n)  # the game leaves out the last letter of compressed files
    return files, textures


def convert(in_dir, out_dir):
    files, textures = lookup()
    for i, log in enumerate(sorted(Path(in_dir).rglob("log.txt"))):
        numbers = {}
        for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
            kind, _, name = line.partition(" ")
            if kind not in ("FILE", "TEX"):
                continue
            name = name.strip().removeprefix("data/").lower().removesuffix("_")
            found = files.get(name, []) if kind == "FILE" else []
            for n in found or textures.get(Path(name).stem, []):
                numbers[n] = None
        out = Path(out_dir) / log.parent.relative_to(in_dir)
        out.mkdir(parents=True, exist_ok=True)
        (out / "log.txt").write_text("".join(f"TEXT {n:x}\n" for n in numbers), encoding="utf-8", newline="\n")

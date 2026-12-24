"""leftover.py: is Japanese left in the built ROM? The text is drawn, so the skill's jp_left.py can't see it; this can.

  python -X utf8 tools/leftover.py [ROM]        default: build/osu-tatakae-ouendan_en.nds; exit 1 with a list

Reads the finished image, not the sources: fails on a picture with Japanese that is in use, is not kept on purpose
(script/keep_jp.txt; every part `~` in script/text.tsv) and still has the original's tiles, and on every string of script/strings.tsv that is not the English one.
It can't tell whether a changed picture is changed well: that is tools/review.py and tools/tour.py."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402
import gfx  # noqa: E402
import model  # noqa: E402
import ndsimage  # noqa: E402
import romtext  # noqa: E402
import story  # noqa: E402

KEPT = build.ROOT / "script/keep_jp.txt"


def left(orig, image):
    """([message], pictures looked at)"""
    ids, was, now = ndsimage.file_ids(orig), ndsimage.spans(orig), ndsimage.spans(image)
    low = {name.lower(): i for name, i in ids.items()}
    kept = {line.split(" ")[0] for line in KEPT.read_text(encoding="utf-8").splitlines()}
    skip = kept | {r[0] for r in gfx.table(gfx.ROWS) if r[3] == "no"}
    skip |= {r["id"] for r in story.rows() if set(r["en"]) <= set("~ |/")}  # each part has its reason in keep_parts.tsv
    bad, seen = [], 0
    for p in gfx.pictures():
        if p.id in skip:
            continue
        seen += 1
        same = True
        for f in (p.map, p.tiles):
            if f != "-":
                name = model.real(f)
                i = low[f"data/{name}".lower()]
                a, b = (ndsimage.unpack_file(name, rom[slice(*at[i])]) for rom, at in ((orig, was), (image, now)))
                inner = f.split(model.INSIDE)[1] if model.INSIDE in f else None
                same &= model.part(a, inner) == model.part(b, inner) if inner else a == b
        if same:
            bad.append(f"{p.png}: still the original's picture")
    data = romtext.places(image)
    for r in romtext.rows():
        at, size, _ = romtext.slot(r, english=True)
        text = romtext.decode(data[r["place"]][at:at + size], r["place"])
        if text != r["en"]:
            bad.append(f"{r['id']}: {text!r}")
    return bad, seen


def main():
    rom = Path(sys.argv[1]) if len(sys.argv) > 1 else build.OUT
    bad, seen = left(build.ROM.read_bytes(), rom.read_bytes())
    print("\n".join(bad))
    print(f"{rom.name}: {seen} pictures and {len(romtext.rows())} strings, {len(bad)} still Japanese")
    return 1 if bad or not seen else 0


if __name__ == "__main__":
    sys.exit(main())

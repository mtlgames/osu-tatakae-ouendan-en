"""Merge the graphics-survey transcriptions into the committed inventory script/graphics.tsv.

  python -X utf8 tools/survey_merge.py [--force]

Reads work/gfx/survey_text/*.tsv (number, kind, text, notes), the sheet listings that give each number its picture,
and the index of the final render (work/gfx/survey2). Writes one row per picture that shows Japanese:

  id      the render's name without extension; `~2` = the same screen with other tiles or another palette
  kind    bubble, sfx, sign, label, system, unclear
  tiles   every tile or texture file that holds these pixels (identical copies included): all need the redraw
  used    yes, or `no` when no script and no ARM9 path loads the file
  jp      the text as drawn: `/` line break, ` | ` between separate texts
  notes   what a redraw needs to know
Refuses to overwrite the inventory without --force: it is edited by hand after the survey.
"""
import argparse
import collections
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
GFX = REPO / "work/gfx"
OUT = REPO / "script/graphics.tsv"

# Files beside the movies whose path is neither in the ARM9 nor in data/misc/stsel*, so nothing can load them.
LEFTOVER = {"2d/btn", "2d/logo", "2d/title", "2d/bg/d_g_bg", "2d/menu/rank_lv_m", "2d/menu/wireless", "3d/bar_yellow",
            "3d/btn", "3d/icon_roll_arrow", "3d/pen", "3d/red_a_s", "3d/roll_mater", "3d/start_s"}
LEFTOVER |= {"3d/menu/" + n for n in ("dlbtn", "face", "face_m", "m_name", "m_s_0", "m_s_1", "m_s_2", "m_s_3",
                                      "message1", "message2", "moji", "msg_board", "triangle")}

# Listed by reviewers, but nothing to translate: the company logos (Latin, seen at boot) and the nickname font.
DROP = {"2d/bg/inis.screen", "2d/bg/nintendo.screen", "2d/font10x11.screen", "3d/menu/font10x11.tex"}


def table(path):
    return [line.split("\t") for line in path.read_text(encoding="utf-8").splitlines() if line]


def tile_files(row):
    """Tile or texture file paths of one index row, relative to data/."""
    png, kind, files = row[0], row[1], row[2].split(" ")
    if kind == "tex" or kind == "sheet":
        return [png.rsplit("/", 1)[0] + "/" + files[0]]
    tiles = files[1]
    return ["2d/" + tiles if tiles.startswith("mv/") else png.rsplit("/", 1)[0] + "/" + tiles]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    if OUT.exists() and not a.force:
        print(f"{OUT} exists: --force overwrites it")
        return 1
    old = {r[0]: r for r in table(GFX / "survey/index.tsv")[1:]}
    new = {r[0]: r for r in table(GFX / "survey2/index.tsv")[1:]}
    by_sha = collections.defaultdict(list)
    for r in new.values():
        if r[4]:
            by_sha[r[4]].append(r)
    png = {r[1]: (r[2], old) for r in table(GFX / "sheets/sheets.tsv")[1:]}
    png.update({r[1]: (r[2], new) for r in table(GFX / "sheets2/sheets.tsv")[1:]})
    rows, bad, stale = {}, [], 0
    # Later chunks saw the corrected palettes, so they win over earlier rows for the same picture.
    for f in sorted((GFX / "survey_text").glob("c*.tsv")):
        for r in table(f):
            if len(r) != 4 or r[0] not in png:
                bad.append(f"{f.name}: {r}")
                continue
            name, index = png[r[0]]
            src = index[name]
            copies = by_sha.get(src[4], [])
            if not copies:  # its palette was wrong in the first set: find the same tiles in the final render
                stale += 1
                copies = [n for n in new.values() if n[1] == src[1] and tile_files(n) == tile_files(src)
                          and n[2].split(" ")[0] == src[2].split(" ")[0]]
            tiles = sorted({t for c in copies or [src] for t in tile_files(c)})
            key = min((c[0] for c in copies), default=name).rsplit(".", 2)[0]
            used = "no" if all(t.split(".")[0] in LEFTOVER for t in tiles) else "yes"
            if key + "." + src[1] in DROP:
                continue
            rows[key + "." + src[1]] = (key + "." + src[1], r[1], " ".join(tiles), used, r[2], r[3])
    OUT.parent.mkdir(exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as out:
        out.write("id\tkind\ttiles\tused\tjp\tnotes\n")
        out.writelines("\t".join(rows[k]) + "\n" for k in sorted(rows))
    kinds = collections.Counter(r[1] for r in rows.values())
    files = {t for r in rows.values() if r[3] == "yes" for t in r[2].split(" ")}
    print(f"{len(rows)} pictures {dict(kinds)}; {len(files)} files to redraw; {stale} matched by tiles")
    print("\n".join(bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

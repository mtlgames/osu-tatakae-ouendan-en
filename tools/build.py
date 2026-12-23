"""build.py: rom/<dump> -> build/osu-tatakae-ouendan_en.nds. Refuses any dump not listed in rom.sha1.

Inserts the English pictures (gfx/letters/, gfx/en/: tools/insert.py). Files are packed at 4 bytes instead of the
original's 512 when the result would not fit otherwise (docs/re/files.md)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_rom
import gfx
import insert
import ndsimage
import nitro

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "rom" / "Osu! Tatakae! Ouendan! (J)(ProjectG).nds"
OUT = ROOT / "build" / "osu-tatakae-ouendan_en.nds"


def build(orig, files):
    """The patched image for the original image `orig`; files = {path in the ROM: decompressed bytes}."""
    try:
        return ndsimage.rebuild(orig, files)
    except ndsimage.TooBig:
        return ndsimage.rebuild(orig, files, align=4)


def main():
    check_rom.check()
    if not (gfx.SRC / "2d").is_dir():
        nitro.unpack(gfx.SRC.parent)
    files = insert.changed_files()
    out = build(ROM.read_bytes(), files)
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_bytes(out)
    print(f"built {OUT.relative_to(ROOT).as_posix()} ({len(out)} bytes, {len(files)} files changed)")


if __name__ == "__main__":
    main()

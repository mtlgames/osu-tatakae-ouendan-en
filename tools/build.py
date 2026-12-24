"""build.py: rom/<dump> -> build/osu-tatakae-ouendan_en.nds. Refuses any dump not listed in rom.sha1.

Inserts the English pictures (gfx/letters/, gfx/en/: tools/insert.py). Files are packed at 4 bytes instead of the
original's 512 when the result would not fit otherwise (docs/re/files.md)."""
import struct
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
    """The patched image for the original image `orig`; files = {path in the ROM: decompressed bytes}.
    The strings of script/strings.tsv always go in."""
    import romtext  # it imports this module

    texts, data = romtext.english(), romtext.places(orig)
    arm9 = romtext.write("arm9_tiles", romtext.write("arm9", data["arm9"], texts, english=True), texts)
    at = struct.unpack_from("<I", orig, romtext.BANNER)[0]
    banner = romtext.write("banner", data["banner"], texts)
    orig = orig[:at] + banner + orig[at + len(banner):]
    try:
        return ndsimage.rebuild(orig, files, arm9)
    except ndsimage.TooBig:
        return ndsimage.rebuild(orig, files, arm9, align=4)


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

"""build.py: rom/<dump> -> build/osu-tatakae-ouendan_en.nds. Refuses any dump not listed in rom.sha1.

No edits are inserted yet, so the output equals the original. Later phases fill `files` and `arm9` in build()."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_rom
import ndsimage

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "rom" / "Osu! Tatakae! Ouendan! (J)(ProjectG).nds"
OUT = ROOT / "build" / "osu-tatakae-ouendan_en.nds"


def build(orig):
    """The patched image for the original image `orig` (bytes in, bytes out)."""
    files = {}   # {path in the ROM: decompressed bytes}
    arm9 = None  # decompressed
    return ndsimage.rebuild(orig, files, arm9)


def main():
    check_rom.check()
    out = build(ROM.read_bytes())
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_bytes(out)
    print(f"built {OUT.relative_to(ROOT).as_posix()} ({len(out)} bytes)")


if __name__ == "__main__":
    main()

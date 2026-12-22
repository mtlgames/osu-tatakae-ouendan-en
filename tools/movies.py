"""The game's movie shots (data/mov/**/*.omv_) and the lists that play them (*.oml_, data/seq/*.oml*).

    python -X utf8 tools/movies.py            counts, total length, names that don't resolve
    python -X utf8 tools/movies.py --list     every shot: name, length in frames, lists that play it

Needs `tools/nitro.py unpack`. Layouts: docs/re/screens.md.
"""
import argparse
import pathlib
import struct

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "work/unpacked/data"


def shots(data=DATA):
    """{name: length in frames}; the name is what a list holds, e.g. s01/OP_01."""
    mov = data / "mov"
    return {p.relative_to(mov).as_posix()[:-len(".omv_")]: struct.unpack_from("<I", p.read_bytes(), 4)[0]
            for p in sorted(mov.rglob("*.omv_"))}


def list_names(raw):
    """Shot names in one movie list, a trailing '!' expanded to the four difficulty letters."""
    n = struct.unpack_from("<I", raw, 12)[0]
    out = []
    for i in range(n):
        name = raw[16 + i * 32:48 + i * 32].split(b"\0")[0].decode("ascii")
        out += [name[:-1] + c for c in "enhx"] if name.endswith("!") else [name]
    return out


def lists(data=DATA):
    """{list file: [shot names]}"""
    files = sorted((data / "mov").rglob("*.oml_")) + sorted((data / "seq").glob("*.oml*"))
    return {p.relative_to(data).as_posix(): list_names(p.read_bytes()) for p in files}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args()
    length, by_list = shots(), lists()
    real = {n.lower(): n for n in length}  # the cartridge's file lookup ignores case: lists say s02/14BD_1 for 14bd_1
    users = {}
    for f, names in by_list.items():
        for n in names:
            users.setdefault(real.get(n.lower(), n), []).append(f)
    if args.list:
        for n, t in length.items():
            print(f"{n}\t{t}\t{' '.join(users.get(n, []))}")
        return
    print(f"{len(length)} shots, {sum(length.values())} frames, longest {max(length.values())}")
    print(f"{len(by_list)} lists play {len(set(users) & set(length))} of them")
    print("in a list but no such file:", " ".join(sorted(set(users) - set(length))) or "none")
    print("in no list:", " ".join(sorted(set(length) - set(users))))


if __name__ == "__main__":
    main()

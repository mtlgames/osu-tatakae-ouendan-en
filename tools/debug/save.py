"""Make or read the game's save file (DeSmuME .dsv; layout: docs/re/screens.md).

    python -X utf8 tools/debug/save.py work/saves/x.dsv --clear 0=15 --clear 1=5 [--rank S] [--score 1234567] [--finished 2]
    python -X utf8 tools/debug/save.py --show work/saves/x.dsv
    python -X utf8 tools/debug/save.py --cases work/saves     the edited saves the phase check boots

--clear D=N: the first N stages (0-15) cleared at difficulty D (0 easy, 1 normal, 2 hard, 3 extra).
Load one with emu.py --sav FILE (also with --script tools/debug/warp.lua: a scene keeps what the save holds).
"""
import argparse
import pathlib
import struct
import sys

MAGIC = b"--BKUPDEV HDR--\0"
STATE = 0x268                 # bytes of the save struct, then its CRC-16
MIRROR = 0x1D96               # second copy of struct + CRC, up to the end of the chip
SIZE = 0x2000
FOOTER = (b"|<--Snip above here to create a raw sav by excluding this DeSmuME savedata footer:"
          + struct.pack("<6I", 0x2000, 0x2000, 2, 2, 0x2000, 0) + b"|-DESMUME SAVE-|")
STAGES, DIFFS = 15, 5         # the fifth difficulty is the tutorial's
UNPLAYED = (0x7FFFFFFF, -1)
RANKS = "SABCD"


def crc16(data):
    crc = 0
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = crc >> 1 ^ (0xA001 if crc & 1 else 0)
    return crc


def build(records=None, finished=1):
    """records: {(stage 0-14, difficulty): (rank 0-4, score)}"""
    records = records or {}
    state = struct.pack("<iiiHH", 0, finished, 0, 0, 1)
    for s in range(STAGES):
        for d in range(DIFFS):
            state += struct.pack("<ii", *records.get((s, d), UNPLAYED))
    assert len(state) == STATE
    state += struct.pack("<H", crc16(state))
    raw = (MAGIC + state).ljust(MIRROR, b"\xff") + state
    assert len(raw) == SIZE
    return raw + FOOTER


def read(data):
    """(records, finished); ValueError when the magic, a CRC or the second copy is wrong."""
    state = data[0x10:0x10 + STATE + 2]
    if data[:0x10] != MAGIC:
        raise ValueError("not this game's save")
    if crc16(state[:STATE]) != struct.unpack_from("<H", state, STATE)[0]:
        raise ValueError("bad CRC")
    if data[MIRROR:SIZE] != state:
        raise ValueError("the second copy differs")
    records = {}
    for s in range(STAGES):
        for d in range(DIFFS):
            r = struct.unpack_from("<ii", state, 0x10 + (s * DIFFS + d) * 8)
            if r != UNPLAYED:
                records[s, d] = r
    return records, struct.unpack_from("<i", state, 4)[0]


def cleared(counts, rank=None, score=1234567):
    """counts {difficulty: stages cleared}; rank None = S to D in turn"""
    return {(s, d): ((s + d) % 5 if rank is None else rank, score) for d, n in counts.items() for s in range(n)}


# Stage 1 on easy is cleared with an S in every case, so one RAM byte tells an accepted save from a fresh one.
CASES = {
    "stress_first": build(cleared({0: 1}, 0, 1)),
    "stress_half": build(cleared({0: 8, 1: 5})),
    "stress_finale": build(cleared({0: 14, 1: 14})),
    "stress_hard": build(cleared({0: 15, 1: 15, 2: 7}), 2),
    "stress_everything": build(cleared({0: 15, 1: 15, 2: 15, 3: 15}, 0, 9999999), 3),
}


def write_cases(folder):
    folder = pathlib.Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for name, data in CASES.items():
        (folder / f"{name}.dsv").write_bytes(data)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out", nargs="?")
    ap.add_argument("--show")
    ap.add_argument("--cases")
    ap.add_argument("--clear", action="append", default=[], metavar="D=N")
    ap.add_argument("--rank", choices=RANKS)
    ap.add_argument("--score", type=int, default=1234567)
    ap.add_argument("--finished", type=int, default=1, choices=(1, 2, 3))
    a = ap.parse_args()
    if a.show:
        records, finished = read(pathlib.Path(a.show).read_bytes())
        print(f"finished {finished}, total {sum(score for _, score in records.values())}")
        for (s, d), (rank, score) in sorted(records.items()):
            print(f"stage {s + 1} difficulty {d}: {RANKS[rank]} {score}")
    elif a.cases:
        write_cases(a.cases)
    elif a.out:
        counts = {}
        for c in a.clear:
            d, n = map(int, c.split("="))
            if not (0 <= d <= 3 and 0 <= n <= STAGES):
                sys.exit(f"--clear {c}: difficulty 0-3, stages 0-{STAGES}")
            counts[d] = n
        rank = RANKS.index(a.rank) if a.rank else None
        out = pathlib.Path(a.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(build(cleared(counts, rank, a.score), a.finished))
    else:
        ap.error("give an output file, --show or --cases")


if __name__ == "__main__":
    main()

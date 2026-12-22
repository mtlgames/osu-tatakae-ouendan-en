# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon, not started. Phase 0 (setup) passed 2026-12-23: `python -X utf8 tools/setup_check.py` exits 0.
- **Done:** repo wired (build, check, pre-commit hook, guard), DeSmuME QA fork qa-5 and xdelta3 in `tools/`, emulator
  self-check passes on the original dump, boot route reaches the tutorial. `tools/build.py` still writes the original
  image unchanged: it copies, it does not unpack and repack (that is phase 3).
- **Next:** phase 1 (`docs/re/`: files, compression, text encoding, pointers, graphics-text survey). Known so far:
  - Header: title `OENDAN`, code `AOSJ`, version 0, 64 MiB, used size 0x3FF4410. Header and logo CRCs match and an RSA
    signature block (`ac`) follows the used data. ARM9 at 0x4000 (0x52E64 bytes, RAM 0x02000000), ARM7 at 0x57000.
    The secure area is stored decrypted, so its stored CRC doesn't match the raw bytes.
  - The dump's hash was not confirmed against No-Intro (one web search found no listing).
  - `ndsrom.py` rebuild without edits differs from the dump in 6 blocks (`docs/skill-gotchas.md`): work for phase 3.
  - The story bubbles, tutorial cards (団員六箇条 其の一), title prompt and the スキップ button look drawn or styled: expect a
    lot of graphics text (guess, from screenshots only).
  - The sequel (Ouendan 2) and Elite Beat Agents are separate games; look for an earlier fan patch of this one (D2).
- **Open bugs:** none.
- **Waiting on the user:** nothing blocks. Not tried by hand: keyboard input in the emulator window (scripted input
  works, and the window opens and runs the game). To check: open `tools/desmume/desmume-qa/DeSmuME.exe`, load the ROM,
  touch the title with the mouse, press keys in a menu.

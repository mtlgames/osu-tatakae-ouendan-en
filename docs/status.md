# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 5. Engine spike and marker build, not started. Phase 4 (extract) passed 2026-12-23: `python -X utf8 -m pytest -q tests/test_extract.py` exits 0.
- **Done:**
  - Phase 0: repo, build, check, emulator.
  - Phase 1: `docs/re/` (files, text, graphics). The game has no script and no text engine: apart from the banner and two
    Download Play strings, all text is drawn. `script/graphics.tsv` lists every picture with Japanese, transcribed, with
    the files that hold it. `tools/nitro.py` unpacks the ROM and draws every picture.
  - Phase 2: `tools/debug/`: `warp.lua` + `scenes.tsv` (148 scenes: every menu, stage card, intro, play, clear, game over,
    result, rank-up, ending, staff roll and wireless screen), `view.py` (any movie shot: 1518 of 1520, the
    other two are unused and broken on the cartridge itself), `save.py` (edited
    saves), `check.py` (all of it). Findings: `docs/re/screens.md`.
  - Phase 3: `tools/ndsimage.py` rebuilds the image. All 11,333 compressed files and the ARM9 recompress to the original's
    bytes. `tools/build.py` goes through it: fill `files` / `arm9` in `build()` to insert edits. An image with everything
    moved and files packed closer (2.9 MB more room, `align=4`) passed the whole debug check (`docs/re/files.md`).
  - Phase 4: `tools/gfx.py` turns all 1,606 pictures of the 1,397 rows into indexed PNGs and back to the same bytes
    (`script/pictures.tsv` = their files); `tools/romtext.py` does the 8 strings (`script/strings.tsv`). Real texture
    formats and widths: `script/textures.tsv`, logged from the game's loader. Details: `docs/re/graphics.md`.
- **Next:** phase 5.
  - Writer for changed pictures: `gfx.encode()` keeps the original map, tile count and palette rows, and refuses what they
    can't show. Lettering needs one that makes new tiles (shared tiles split, at most 1,024 per map), picks palette rows,
    and adds or moves sprites. Prove it in the game first: find out how much video memory each layer has.
  - Marker build: put each row's id into its picture, insert through `files` in `tools/build.py`, tour with `view.py` and
    the warps. Japanese that stays, or ids that never show, are survey mistakes.
  - Width gate: there is no text engine, so it is the size of each bubble and sprite. Bubbles are mostly vertical Japanese,
    so English needs horizontal lettering in tall shapes.
- **Later phases, already known:**
  - `warp.lua` hooks fixed ARM9 addresses. A build that moves code must keep them or update the constants at its top.
  - Phase 6: rule once on the tiny 応援 star crests and costume emblems (translate or leave) before any redraw. The song
    titles are written two ways in the original (狙い撃ち / 狙いうち, 太陽は / 太陽が燃えている): the glossary needs one each.
    About 80 movie shots are in no play list (`docs/re/screens.md`): redraw pictures only they use last, if at all.
  - Phase 8: `view.py --all --hold 0` plays every shot in full (1 h 42 min of game time); warps cover what is laid over
    the movies (score, buttons, results). The skip button (スキップ, `t246,184`) skips the tutorial's current part only.
- **Open bugs:** none.
- **Waiting on the user:** nothing blocks. Not tried by hand: keyboard input in the emulator window (scripted input
  works, and the window opens and runs the game). To check: open `tools/desmume/desmume-qa/DeSmuME.exe`, load the ROM,
  touch the title with the mouse, press keys in a menu.

# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 4. Extract, not started. Phase 3 (identity build) passed 2026-12-23: `python -X utf8 -m pytest -q tests/test_identity.py` exits 0.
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
- **Next:** phase 4. The text is pictures, so the round trip to prove is the graphics one: tiles, screens, sprite cells,
  palettes and textures of every row in `script/graphics.tsv` decoded to a PNG and encoded back to the same bytes, plus
  the banner and the two Download Play strings. Coverage: every row's files are extracted. `tools/nitro.py` only decodes
  today, and its texture sizes are guesses (the real ones are in the ARM9).
- **Later phases, already known:**
  - `warp.lua` hooks fixed ARM9 addresses. A build that moves code must keep them or update the constants at its top.
  - Phase 5: there is no engine to extend for text. The width gate is the size of each bubble and sprite; bubbles are
    mostly vertical Japanese, so English needs horizontal lettering in tall shapes.
  - Phase 6: rule once on the tiny 応援 star crests and costume emblems (translate or leave) before any redraw. The song
    titles are written two ways in the original (狙い撃ち / 狙いうち, 太陽は / 太陽が燃えている): the glossary needs one each.
    About 80 movie shots are in no play list (`docs/re/screens.md`): redraw pictures only they use last, if at all.
  - Phase 8: `view.py --all --hold 0` plays every shot in full (1 h 42 min of game time); warps cover what is laid over
    the movies (score, buttons, results). The skip button (スキップ, `t246,184`) skips the tutorial's current part only.
- **Open bugs:** none.
- **Waiting on the user:** nothing blocks. Not tried by hand: keyboard input in the emulator window (scripted input
  works, and the window opens and runs the game). To check: open `tools/desmume/desmume-qa/DeSmuME.exe`, load the ROM,
  touch the title with the mouse, press keys in a menu.

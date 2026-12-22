# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool, not started. Phase 1 (research and recon) passed 2026-12-23: `python -X utf8 -m pytest -q tests/test_recon.py` exits 0.
- **Done:**
  - Phase 0: repo, build, check, emulator. `tools/build.py` still writes the original image unchanged (it copies).
  - Phase 1: `docs/re/` (files, text, graphics). The game has no script and no text engine: apart from the banner and two
    Download Play strings, all text is drawn. `script/graphics.tsv` lists every picture with Japanese, transcribed, with
    the files that hold it. `tools/nitro.py` unpacks the ROM and draws every picture.
- **Next:** phase 2, a warp to any stage, scene and menu (`tools/debug/warp.lua`, `tools/debug/scenes.tsv`). Leads:
  - `data/misc/stsel` (stage map) and the path strings in the decompressed ARM9: `intro/%s_%c`, `clr/%s_%c`, `govr/%s_%c`,
    `block/%1d_%c`, `preview/%s`, `rnk/LV_%02d`, `misc/end`, `misc/endroll0/1`. The code that fills in `%s` holds the stage
    number, `%c` the difficulty (`e n h x`).
  - `.oml` lists name the `.omv` shots in play order; a hook that swaps the list name before it is opened could show any
    scene from one savestate.
  - The skip button (スキップ, bottom right, `t246,184`) skips the tutorial's current part, not all of it.
- **Later phases, already known:**
  - Phase 3: untouched files must be copied, not recompressed (`docs/re/files.md`). `ndsrom.py` differs from the dump in
    6 blocks (`docs/skill-gotchas.md`).
  - Phase 5: there is no engine to extend for text. The width gate is the size of each bubble and sprite; bubbles are
    mostly vertical Japanese, so English needs horizontal lettering in tall shapes.
  - Phase 6: rule once on the tiny 応援 star crests and costume emblems (translate or leave) before any redraw. The song
    titles are written two ways in the original (狙い撃ち / 狙いうち, 太陽は / 太陽が燃えている): the glossary needs one each.
- **Open bugs:** none.
- **Waiting on the user:** nothing blocks. Not tried by hand: keyboard input in the emulator window (scripted input
  works, and the window opens and runs the game). To check: open `tools/desmume/desmume-qa/DeSmuME.exe`, load the ROM,
  touch the title with the mouse, press keys in a menu.

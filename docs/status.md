# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 6. Translate, not started. Phase 5 (engine spike and marker build) passed 2026-12-23: `python -X utf8 tools/debug/boxtour.py check` exits 0.
- **Done:**
  - Phase 0: repo, build, check, emulator.
  - Phase 1: `docs/re/` (files, text, graphics). The game has no script and no text engine: apart from the banner and two
    Download Play strings, all text is drawn. `script/graphics.tsv` lists every picture with Japanese, transcribed, with
    the files that hold it. `tools/nitro.py` unpacks the ROM and draws every picture.
  - Phase 2: `tools/debug/`: `warp.lua` + `scenes.tsv` (151 scenes: every menu, stage card, intro, play, clear, game over,
    result, rank-up, ending, staff roll and wireless screen), `view.py` (any movie shot: 1518 of 1520, the
    other two are unused and broken on the cartridge itself), `save.py` (edited
    saves), `check.py` (all of it). Findings: `docs/re/screens.md`.
  - Phase 3: `tools/ndsimage.py` rebuilds the image. All 11,333 compressed files and the ARM9 recompress to the original's
    bytes. `tools/build.py` goes through it: fill `files` / `arm9` in `build()` to insert edits. An image with everything
    moved and files packed closer (2.9 MB more room, `align=4`) passed the whole debug check (`docs/re/files.md`).
  - Phase 4: `tools/gfx.py` turns all 1,606 pictures of the 1,397 rows into indexed PNGs and back to the same bytes
    (`script/pictures.tsv` = their files); `tools/romtext.py` does the 12 strings (`script/strings.tsv`). Real texture
    formats and widths: `script/textures.tsv`, logged from the game's loader. Details: `docs/re/graphics.md`.
  - Phase 5: the build inserts redrawn pictures (`tools/insert.py`: new tiles, palette rows, moved and added sprites; room
    per layer and per stage measured). `tools/letter.py` letters pictures from the lines in `gfx/letters/`; five pilot
    pictures (bubble, caption, sprites, effect, menu button) are in the build and were looked at in the game. Fonts:
    `docs/fonts.md`. Marker ROM boots through every scene and shot; `docs/boxes.tsv` has the measured box of all 1,366
    different pictures in use; 21 are never loaded or never shown (`used` = `no` in `script/graphics.tsv`).
    It also brought up four strings the survey had missed ("connection lost", `docs/re/text.md`).
- **Next:** phase 6. The build doesn't write `script/strings.tsv` yet: hand `romtext.write()` for `arm9` and `arm9_tiles` to
  `ndsimage.rebuild(arm9=..)`, and place the banner (tried for `arm9_tiles`, works). The text is lettered into the pictures, so a batch = rows of `script/graphics.tsv` with their box from
  `docs/boxes.tsv` (width, height, frames on screen). Set up `tools/batches.py` and the briefs for that, rule on the points
  below, translate, then letter through `gfx/letters/`. Pictures of one shot belong together (lines of one bubble can be
  separate layers).
- **Later phases, already known:**
  - `warp.lua` hooks fixed ARM9 addresses. A build that moves code must keep them or update the constants at its top.
  - Phase 6: rule once on the tiny 応援 star crests and costume emblems (translate or leave) before any redraw. The song
    titles are written two ways in the original (狙い撃ち / 狙いうち, 太陽は / 太陽が燃えている): the glossary needs one each.
    About 80 movie shots are in no play list (`docs/re/screens.md`): redraw pictures only they use last, if at all.
  - `letter.py` can't write format 5 textures. Only `3d/map/FieldTex` (town map) has Japanese in one: shop signs 7 pixels
    high, 花田金物店 among them. Decide in phase 6: leave them, or add that format.
  - Phase 8: `warp.lua` GOD, HIT and SPIN play any song to its result screen by itself. `view.py --all --hold 0` plays every shot in full (1 h 42 min of game time); warps cover what is laid over
    the movies (score, buttons, results). The skip button (スキップ, `t246,184`) skips the tutorial's current part only.
- **Open bugs:** none.
- **Waiting on the user:** nothing blocks. Not tried by hand: keyboard input in the emulator window (scripted input
  works, and the window opens and runs the game). To check: open `tools/desmume/desmume-qa/DeSmuME.exe`, load the ROM,
  touch the title with the mouse, press keys in a menu.

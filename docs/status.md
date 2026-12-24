# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 8. QA in the emulator, in progress. `tools/tour.py` (commands at its top) plays the build and the original in the same
  places and makes paired sheets; the review agent judges them (`docs/visual-qa-brief.md`, verdicts in `work/qa/verdicts/`). First
  round 2026-12-24: menus, wireless, saves and s09 reviewed (issues: `work/qa/issues1.txt`), the rest under review
  (`work/qa/review2.log`). Lettering of the issues is being redone in `gfx/letters/`. Then: build, `view.py --stale` and `shotcheck.py`,
  `review.py pictures`, `tour.py run`, `sheets`, `review` until `tour.py check` exits 0.
- **Done:**
  - Phase 0: repo, build, check, emulator.
  - Phase 1: `docs/re/` (files, text, graphics). The game has no script and no text engine: apart from the banner and two
    Download Play strings, all text is drawn. `script/graphics.tsv` lists every picture with Japanese, transcribed, with
    the files that hold it. `tools/nitro.py` unpacks the ROM and draws every picture.
  - Phase 2: `tools/debug/`: `warp.lua` + `scenes.tsv` (158 scenes: every menu, stage card, intro, play, clear, game over,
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
  - Phase 6: the whole script is in English (`script/text.tsv`, 12 strings in `script/strings.tsv`) and drawn into the pictures
    (`gfx/letters/`, 1,171 pictures); 205 stay as drawn, each with its reason (`script/keep_jp.txt`: emblems, unreadable
    signs); the 21 pictures the game never shows are left alone. Two independent reviews of all 22 chapters; the second has no open Critical or Important
    point. The build writes everything, strings and banner too. `tools/debug/objcheck.py` compares sprite memory with the
    original's: it found that a sprite file must end on a full step, or every sprite loaded after it is torn (fixed).
  - Phase 6, after the harness review found Japanese left beside the English and sentences in the wrong order: every lettered
    picture was compared with its original by the review agent (`tools/review.py pictures`, 8 rounds) and repaired. All
    1,171 have a current verdict; three are accepted with cosmetic faults (`docs/polish.md`). Every readable KEEP DRY
    sign is English, split sentences read from left to right, every part marked `~` has its reason
    (`script/keep_parts.tsv`). `tools/offscreen.py` works out from the movie scripts which words run off the screen (found
    and fixed: a dozen cut or wrapped words, the stage 5 game-over poem printed over itself). `tests/test_pictures.py`
    checks all three and is part of phase 7's check; phase 6's own check is unchanged, as the rules ask.
  - Phase 6, second harness review (2026-12-24): its three Important points are fixed and were looked at in the game. Stage 4: the
    father's head no longer covers his lines; the stammered bubble spells "G... Guys..." from left to right, with its sprites
    moved in the movie files (`gfx/places.tsv`, applied by `tools/omv.py`). Cheer Together: `multi_bg_t` had the wrong palette
    in `script/pictures.tsv`. Its minor points are in `docs/polish.md`.
  - Phase 7: `docs/polish.md` is fully ticked: each point redone, or settled with its reason. `tests/test_build.py` proves that the build
    changes nothing but the picture files, the moved sprite scripts, the strings and the banner (every other file is byte for byte the
    original's) and that the strings keep their control codes. New: `tools/shotcheck.py` compares the ink of every text with
    screenshots of all movie shots; 65 texts that something hides, as in the original, are in `script/hidden_ok.tsv`. The wireless,
    Download Play, versus preview and sleep screens were looked at beside the original (warps `link_*`, `link_pick_1` to `_6`,
    `dl_*`, `sleep`). All pictures and all 22 chapters have a current `ok` verdict.
- **Next:** phase 8, QA in the emulator (SKILL.md; its `check` in `status.json` needs `work/qa/manifest.tsv` and verdicts). The screenshots of
  all movie shots of the build are in `work/qa/view_en` (not in git; the command is at the top of `tools/shotcheck.py`, 2 to 25 minutes
  depending on how many other emulators run). Not covered by any check yet: text over a playing song (score, spinners, combo), real play
  with touches, a save made by the English build, a long run. After a change of lettering: build, `preview.py check`, `offscreen.py`,
  the shots again and `shotcheck.py`, `objcheck.py` for sprites, `review.py pictures`; after a change of words also `review.py story`
  and `qa_gate.py verdict` (`work/qa/` is not in git: a fresh clone skips those tests).
- **Later phases, already known:**
  - `warp.lua` hooks fixed ARM9 addresses. A build that moves code must keep them or update the constants at its top.
  - About 80 movie shots are in no play list (`docs/re/screens.md`).
  - Phase 8: `warp.lua` GOD, HIT and SPIN play any song to its result screen by itself. `view.py --all --hold 0` plays every shot in full (1 h 42 min of game time); warps cover what is laid over
    the movies (score, buttons, results). The skip button (スキップ, `t246,184`) skips the tutorial's current part only.
- **Open bugs:** none.
- **Waiting on the user:** nothing blocks. Rulings made without you, to overrule if you like: D10-D13 in
  `docs/decisions.md` (emblems and the title logo stay Japanese, spelling of staff names, shortened lines). Not tried by hand: keyboard input in the emulator window (scripted input
  works, and the window opens and runs the game). To check: open `tools/desmume/desmume-qa/DeSmuME.exe`, load the ROM,
  touch the title with the mouse, press keys in a menu.

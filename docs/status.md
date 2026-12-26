# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** all done. 1.0 was published on 2026-12-26 (repo public, GitHub release v1.0, build `1562fdda`) after a human QA session without reports.
- **Done:**
  - Phase 0: repo, build, check, emulator.
  - Phase 1: `docs/re/` (files, text, graphics). The game has no script and no text engine: apart from the banner and two
    Download Play strings, all text is drawn. `script/graphics.tsv` lists every picture with Japanese, transcribed, with
    the files that hold it. `tools/nitro.py` unpacks the ROM and draws every picture.
  - Phase 2: `tools/debug/`: `warp.lua` + `scenes.tsv` (160 scenes: every menu, stage card, intro, play, clear, game over,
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
  - Phase 8: `tools/tour.py` plays the build and the original in the same places (436 runs: story flow, menus, songs, wireless, Download
    Play, five kinds of saves, all movie shots) and pairs them on about 1,000 sheets; the review agent judged every sheet, round after round until
    only settled points were left.
    `tour.py check` puts it all together: smoke, a verdict for every sheet, 1,366 of 1,366 texts seen on the screen (`cover`), centred
    buttons (`boxes`). Findings were redrawn, or answered with a reason: decisions D20 on in `docs/decisions.md`, the cases reviewers keep
    asking about in `docs/visual-qa-brief.md`. In the last round the reviewer still flagged 27 sheets; the working agent looked at them and
    overruled the finding, each with its reason (`work/qa/verdicts/ruling_8.tsv`, D25). On the same build: `shotcheck.py` 0 hard to read,
    `offscreen.py` 0 cut words, `objcheck.py` 158 of 158 scenes clean, all pictures and all 22 chapters with a current `ok`. `tools/fresh.py` knows which shots a change touches, so only those are taken again.
  - Phase 9: six agent playtesters played all 15 stages, the ending with the staff roll, the tutorial, the options and the menus on build
    `c02c81a8`. No crash, no blocker; 36 report lines, each fixed or ruled with its reason in `docs/bugs.md`. The largest find: two
    pictures inside the map's 3D models (押忍, 完), which the survey could not see (`tools/model.py`, `docs/re/graphics.md`); now OSU and
    DONE. `tools/leftover.py` finds no picture that still looks like the original without a ruling. Saves: stage 1 played from a cold
    boot on both ROMs gives the same save file byte for byte, and each opens the other's. What was touched was built, toured and reviewed
    again on build `1562fdda`. `tools/release.py --version 1.0` makes `release/Osu_Tatakae_Ouendan_EN_v1.0.zip` (patch and README).
- **Next:** player reports (GitHub issues). `tools/clean.py` was run after publishing: see "Fresh clone" in `AGENTS.md` for the tools.
  Not covered by any check: a real DS or flash card, wireless play between two consoles, songs played by hand with the pen (the
  playtesters used the debug tool's cheat for them; the tutorial was tapped for real). After a change of lettering: build, `view.py --stale`, `shotcheck.py`,
  `offscreen.py`, `objcheck.py`, `review.py pictures`, `tour.py run`, `sheets`, `review`, `check`, in that order; after a change of
  words also `qa_gate.py verdict` for the chapter (`work/qa/` is not in git: a fresh clone skips those tests).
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

# Osu! Tatakae! Ouendan (Nintendo DS) English translation

Skill: translate-retro-game (Claude Code: plugin, enabled in .claude/settings.json; other agents: `python tools/skill.py` prints its folder). Read its SKILL.md before ROM, text or QA work. `"$(python tools/skill.py)"` works in bash and PowerShell; never paste a `plugins/cache/<hash>` path.

## Commands (run from repo root)
- Fresh clone: `git config core.hooksPath tools/hooks`; `python -X utf8 "$(python tools/skill.py)/scripts/fetch_emu.py" desmume` (same for `xdelta3`)
- Build:    `python -X utf8 tools/build.py`        -> build/osu-tatakae-ouendan_en.nds (checks the dump against `rom.sha1` first)
- Check:    `python -X utf8 tools/check.py`  (tests + lint; the pre-commit hook runs this)
- Smoke:    `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/osu-tatakae-ouendan_en.nds --out work/qa/smoke --route tools/routes/boot.txt --smoke`
- Setup:    `python -X utf8 tools/setup_check.py`  (build + skill doctor + guard + smoke)
- Warp:     `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/osu-tatakae-ouendan_en.nds --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='intro_s05'" --frames 1500 --shot-every 100` (160 scenes in `tools/debug/scenes.tsv`; options at the top of `warp.lua`, e.g. `GOD HIT SPIN` play a song by itself; never ask the user to play to a scene; add a missing scene there)
- Shots:    `python -X utf8 tools/debug/view.py "s05/OP_*" --hold 0` shows any movie shot in the game (names: `tools/movies.py --list`). Saves: `tools/debug/save.py`. All of the debug tool: `python -X utf8 tools/debug/check.py`
- Lettering: lines in `gfx/letters/*.tsv` (format at the top of `tools/letter.py`); `python -X utf8 tools/letter.py [ID..]` previews them in `work/gfx/en/`; the build inserts them (`tools/insert.py`: room and memory limits)
- Script:   `script/text.tsv` (story order, one line per picture; format at the top of `tools/story.py`), `python -X utf8 tools/batches.py lint`. Letters and script must say the same: change both, then `python -X utf8 tools/preview.py check SCENE`; `preview.py show|game|warp` puts original and English side by side. Reviews: `tools/review.py story [CHAPTER..]`; after any change of a picture `tools/review.py pictures --jobs 14` (each changed picture beside its original; `tests/test_pictures.py` fails until all are `ok`), `tools/offscreen.py [SCENE..]` (words cut by the screen edge) and `tools/shotcheck.py --sheets` (words hidden in the game; takes the shots again first: command at its top; meant so: `script/hidden_ok.tsv`). Kept Japanese: `script/keep_jp.txt`, parts of a picture (`~` in the script): `script/keep_parts.tsv`. Brief for lettering: `docs/graphics-brief.md`
- Sprites:  `python -X utf8 tools/debug/objcheck.py [SCENE..]` after redrawing sprites: does a bigger file damage its neighbours in video memory? (all scenes: 20 minutes)
- Marker:   `python -X utf8 tools/marker.py build`, then `marker.py read SHOT.png`: which picture is where on a screenshot. Measured box of every picture: `docs/boxes.tsv` (from `tools/debug/boxtour.py`)
- QA tour:  `python -X utf8 tools/tour.py run|sheets|cover|boxes|review|check` (the build beside the original in every screen, and the reviewers' verdicts; order and parts at its top). After a fix: build, `view.py --stale` (command at the top of `tools/shotcheck.py`), then `tour.py run`, `sheets`, `review`: only what the fix touches is taken and judged again (`tools/fresh.py`)
- Playtest: `docs/playtester-brief.md` (agents, `play.py`); reports and rulings: `docs/bugs.md`. A route from a cold boot through stage 1: `tools/routes/stage1.txt`. The user plays: skill's `humanqa.py serve --orca` with `--play-arg=--strings=build/strings.tsv --play-arg=--hook=tools/debug/playlog.lua --play-arg=--text-convert=tools/playtext.py:convert`
- Leftovers: `python -X utf8 tools/leftover.py build/osu-tatakae-ouendan_en.nds`: pictures still as in the original. Textures inside 3D models have paths like `3d/map/st_model.nsbmd_/Icon.tex` (`tools/model.py`)
- Release:  `python -X utf8 tools/release.py --version X.Y` (`--force` to make the same version again; every gate, patch, re-apply, zip into `release/`; the zip's README is `docs/patch/README.md`; never publish without the user)
- Clean:    `python -X utf8 tools/clean.py` (published projects: lists rebuildable/downloadable files; `--yes` deletes)

## Paths
- Original ROM: `rom/Osu! Tatakae! Ouendan! (J)(ProjectG).nds` (gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`). In bash, single-quote the name (`!`). Emulator: this repo's own copy in `tools/desmume/` (DeSmuME QA fork, latest release, installed one in `tools/desmume/SOURCE.txt`, https://github.com/mtlgames/desmume/releases; gitignored; default settings work). Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: all drawn as graphics; `script/graphics.tsv` lists every picture with Japanese. `python -X utf8 tools/nitro.py unpack`, then `render` (needed once per clone) writes the files to `work/unpacked/` and the pictures to `work/gfx/survey/`. `tools/gfx.py extract [ID..]` writes editable PNGs to `work/gfx/jp/`, `gfx.py check` proves they go back to the same bytes. The few real strings: `script/strings.tsv`, `tools/romtext.py`. Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) shipped by the plugin as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose: their short tool list cuts each agent's start-up context from ~43k to ~9k tokens.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- The title screen takes touch only (`t128,96`); Start and A do nothing there. The loading gap after it is black for ~240 frames, so run `emu.py --selfcheck` with `--mash-key t128,96 --frames 200`.

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.

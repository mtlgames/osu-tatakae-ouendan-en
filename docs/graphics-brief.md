# Lettering brief: Osu! Tatakae! Ouendan (Nintendo DS)

You replace the drawn Japanese of whole scenes with English, for a fan patch. The English is final text in
`script/text.tsv` (columns `id scene shot jp en`); you decide where and how it is drawn, and write one line per step in
`gfx/letters/<scene>.tsv`. `tools/letter.py` draws the lines. Do the work yourself; no subagents.

## Read first
1. The top of `tools/letter.py` (lines 1-45): the operations and styles. That is the whole language.
2. `gfx/letters/s06.tsv`: the pilot, with a plate, bubbles, captions, small and huge effects.
3. `docs/fonts.md` only if you need a fourth font (you don't).

## Files
Write only `gfx/letters/<scene>.tsv` of your scenes (header `id	op	where	style	text`, 5 tab-separated columns, `-` for an
unused style or text) and `work/preview/`. Other agents are writing other scenes at the same moment: don't touch their
files, `tools/`, `script/` or `docs/`, and don't commit. Keep lines that are there already unless they look wrong.
Write the file with the Write/Edit tool or append rows with `printf`; heredocs holding backslashes and `sed -i` are blocked.
If a file is longer than ~4 KB, Read returns only a stub: read it with offset and limit (200 lines at a time works).

## Per scene
1. `python -X utf8 tools/preview.py show SCENE` writes `work/preview/SCENE/show_NN.png` (Japanese with coordinate rulers)
   and `list.tsv` (id, kind, English, how much of the picture is visible in the game; for sprites each cell's box, its
   place in the PNG, and where the shots put it). Look at every sheet. **Coordinates: read them off the yellow rulers**,
   not off the sheet's own pixels; a tick is 8 pixels, a number every 16.
2. Write the lines, then `show` again (Japanese and English side by side) and fix. `show SCENE --left` = only pictures
   without lines. `show ID ID` works too (output in `work/preview/<scene>_ids/`).
3. `python -X utf8 tools/preview.py game SCENE` plays the scene's shots in the emulator (about a minute; run at most one
   at a time) and writes `game_NN.png`, original | English per moment. Look at all of them: text cut off at the screen
   edge, hidden behind another picture, shown before its bubble, or colliding with a sprite is only visible here.
4. `python -X utf8 tools/preview.py check SCENE` must end with "all lettered, everything fits". It compares your text with
   the script word by word (line breaks and the order of the parts are free).

## How it should look
- Horizontal English, everywhere. A comic lettered by a professional: nothing of the Japanese left, art untouched.
- **Bubbles:** `clear` the Japanese column(s) (or `fill` with the bubble's white), then `text` in the largest box that
  stays inside the outline; style `bubble` with `o` for round bubbles. Prefer 12-14 px; 11 is the floor, `narrow` 14+ for
  thin bubbles. Text may break anywhere between words, never inside one; `\n` forces a break.
- **A thin vertical caption or sign** can't hold English: heal it away and put the caption as a wider plate (`fill
  #ffffff/#000000`, or the colours of the original plate) or outlined text over a quiet part of the same panel, on
  neither a face nor another text. Keep the same place on a sheet that is assembled from pieces.
- **Sound effects:** `sfx` with the colours, gradient, outline and tilt of the original, about as large as the original;
  effects under 18 px use `bubble` with an outline. Cover the healed area where you can: a big effect hides its own repair.
- **Healing:** colours first (`heal … #000000/#ffffff+1`), `*` only on small or plain areas, `@tb`/`@lr` along the art's
  stripes, `@x,y` along speed lines that meet at that point, `copy` for patterns, `fill` for flat colour, `poly` to redraw
  an outline or a slanted area. Look at the result: no smears, no black blocks.
- **Sprites (`.cells`):** each cell is a separate picture that the game places and shows on its own, often one line of a
  bubble at a time. Keep every part of the English on the cell of its Japanese part, so that it appears at the right
  moment. The ` | ` parts of `jp` and `en` match one to one. A cell too narrow for its English: `cell` gives it a new,
  larger box (see letter.py; the line in `s06.tsv` for `OP_01/obj_s` is an example; boxes from `list.tsv`).
  Letters that appear one by one from right to left: move the sprites in `gfx/places.tsv` (columns: `tools/omv.py`).
  When one bubble's lines are spread over cells of the same moment, spread the English over them.
- ` | ` separates texts apart in the picture; `~` as a part means that part stays as drawn.
- The same picture often exists twice (`bg1_s`, `bg1_sb`, a grey or flashing copy): letter them identically.
- Text partly outside the visible box of `list.tsv` ("shows") is cut off in the game.

## When it doesn't work
- The English is too long even at the smallest size with a moved or widened box: draw the shortest wording that keeps the
  meaning and report it as `SHORTER	id	the new full en column`. Never drop a part, never abbreviate names.
- The Japanese is so small (under ~6 px) that English there would be a smear: leave it, report `KEEP	id	reason`. If only one
  part is that small: `SHORTER` with `~` for that part.
- The Japanese in the picture says something else than `jp`: report `TEXT	id	what you see`.
- A tool fails on you: report it, don't change it.

## Repairs after a picture review
Your prompt names a findings file: `id  issue  what and where` (coordinates `x,y` in the picture, from a reviewer who compared
original and English). The words are final; only their lettering changes.
1. Per picture: look at `work/qa/pictures/pairs/<id with - for />.png` (original left, English right, rulers), then fix its lines.
   Look past the finding: the same fault often sits elsewhere in the picture or in its sister pictures (`bg1_sb`, `~2`).
2. Japanese left over: the wiped box was too small or in the wrong place. Wipe ALL of the old lettering: its first and last
   strokes, rim, voicing marks, dots. Measure on the original, then put the English where the Japanese stood when it fits.
   A sound effect replaces the old one in its place, as large; it is not added below it.
3. Repeated signs (stage 14's 水濡厳禁 / 100V = KEEP DRY / 100V): every one whose kanji can be read at the game's size gets English
   that covers its whole plate, also when an arm hides half of it. The script names the text once; `check` accepts repeats.
4. Reading order: English reads left to right, top to bottom. Let the two texts change places when they belong to one speaker or
   one sentence and are shown at the same moment. Leave them when each bubble's tail points to another speaker, or when they
   are sprites that appear one after the other in the right order.
5. Damage: keep plates inside the bubble or caption they belong to; prefer `heal` along the art to a flat block; never over a face.
6. `python -X utf8 tools/preview.py show ID ID..` after each round of edits, and LOOK at the result; repeat until a strict reviewer
   would find nothing. Then `preview.py check SCENE`. Don't run `preview.py pairs|game|warp`, `tools/review.py` or the build.
7. A finding that is wrong (kept on purpose, no fault in the picture): leave it, report `NOTFIXED	id	reason`.

## Report (your final message, under 40 lines)
Per scene: the last line of `check` (or what is left, which should be only the SHORTER/KEEP rows), then the SHORTER, KEEP
and TEXT lines, tab separated, exactly in those forms.
- **Words set pixel by pixel** with `fill` lines need a `drawn` line (place, colour, word) in the end, so that the checks know
  them. Never write a word somewhere else and wipe it: that is a false entry.
- **Dark letters on transparent pixels** that are white in the game (bubbles on another layer): place `w`, or their edges come
  out jagged.

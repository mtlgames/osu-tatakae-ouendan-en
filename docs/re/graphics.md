# Graphics and the graphics-text survey

Nearly all of the game's text is here. Tools: `tools/nitro.py unpack`, then `tools/nitro.py render` (about 30 s) draws
every picture to `work/gfx/survey/` with an `index.tsv`.

## Inventory: `script/graphics.tsv`
One row per picture that shows Japanese: id, kind, every tile file that holds the same pixels, whether the game can load
it, the Japanese as drawn, notes for the redraw. This is the script of this project.

How it was made (2026-12-23): all unique pictures were drawn, packed at 1:1 on numbered sheets
(`tools/survey_sheets.py`) and read by nine reviewers per `docs/graphics-survey-brief.md`; `tools/survey_merge.py` joined
their tables with the file index.

What it does not guarantee:
- Tiny or partly hidden signs may be missed or misread; uncertain readings have a `?` or say so in the notes.
- Reviewers differed on the tiny 応援 star crest (armbands, headbands, skirts) and the small emblems on costumes: some
  listed them, some left them out. They are costume marks, not sentences: rule on them once before redrawing.
- `unclear` rows are marks that might be lettering. Look at them in motion in phase 8.

## How a picture is put together
- **Screens** (verified: whole scenes render correctly): `NSCR` (map) + `NCGR` (8x8 tiles, 4 or 8 bpp) + `NCLR`. Maps are
  256x256, 512x256 or 256x512, in blocks of 256x256. A few have affine 8-bit entries.
- **Sprites** (verified the same way): `NCER` cells + `NCGR` + `NCLR`. Take the tile mapping from the **NCGR** (0 = 2D,
  0x10 / 0x100010 = 1D 32K / 64K). The mapping field in many NCERs is junk (0x12FDE4).
- An `NCLR` with a `PMCP` chunk holds only some palette slots; the chunk lists which.
- **Textures** (`data/3d`): raw pixels with no header. Format and width are in `script/textures.tsv`; its `source` column
  says how each is known: `loader` = logged from the game's loader at 0x02065D04 over all 148 scenes with
  `tools/debug/texlog.lua` (verified), `code` = read from the call in the ARM9, `sibling` = same as a logged one of the
  same family, `guess` = never loaded there, from the colour count and the look. The loader is told 128x32 for
  `hk/kiai_graph` and 128x256 for `menu/fukidashi`, but the files hold only the upper half.
  Of the survey's guesses 12 were wrong; seen again at the right size, none hid Japanese the survey had missed.
- **Which files go together** is not always a matter of names. For movies the `.omv` script says it.

## Out of the ROM and back: `tools/gfx.py`
Verified by `tests/test_extract.py`: all 1,606 pictures of the 1,397 rows go through a PNG and back to the same bytes, with
the tiles they show wiped first; maps, sprite attributes and palettes too.
- `script/pictures.tsv` gives the files of every copy of a row's picture (109 rows have 2 to 10 copies). The PNG holds the
  game's colour numbers; the format is described at the top of `gfx.py`.
- `gfx.encode()` keeps the map and the tile count. It refuses (`DoesNotFit`) a picture where two places that share a tile
  now differ, where a tile uses another palette row, or with ink where there is no sprite. New lettering will often need new
  tiles, palette rows or sprites: that writer is still to do. `write_screen` and `write_cells` already store changed
  entries of the same count.
- 126 of the 323 cell banks have overlapping sprites (up to 5 layers). Lettering is nearly always a sprite of its own.
- Limits: a map entry has 10 bits for the tile number (1,024 tiles); some files hold more, reached only by sprites or never.
- 56 of the files have a few tiles with ink that no picture shows: filler and scraps of scenery, no text
  (`script/unshown.tsv`, looked at).

## Movie scripts (`.omv`)
Verified for the file names: rendering by these pairs unscrambled every picture that pairing by name had garbled. The rest
of the format is not decoded. About a dozen pictures still come out in wrong colours (for example
`s01/PLD_01_GK/bg0_s`, `s02/01/bg16`, `s13/IN_01/bg0_sb`, `s15/IN_01_a/bg0_s`, `title/bg2_sa`, `title/bg3_sa`), so a palette can also be chosen in a way not understood yet. No lettering but
costume crests was seen in them.
- Names are 24-byte NUL-padded fields with junk after the NUL (often `9bd/`): read up to the NUL only.
- A keyframe list is `u32 count`, then `{u32 time, char name[24]}` per key. The time unit is a guess: 1/60 s frames.
- A layer has a list of screens (`.NSCR`), then one byte and a list of tiles (`.NCGR`) for the same times.
- Before the layers come the palette lists: main screen first, then sub screen. A scene that uses one screen keeps a
  placeholder from another scene in the other list (`mv/s02/19bd/bg1`, `mv/s01/IN_03/bg_s`).
- Sprites: three names in a row: cells, tiles, palette.
- Suffix `_m` = main engine, `_s` = sub engine.
- Lines of a bubble often appear one after another as separate layers, and the text can be a sprite over an empty bubble.
  Redraw all pieces of a scene together.

## Poison test (verified 2026-12-23)
`2d/mv/s00/ST_01/bg7_s.NCGR_` with its pixels blanked and recompressed by `ndspy.lz10`, in a ROM saved by ndspy: the
tutorial's first shot (貴様か！) turns flat, everything else is as before. So these files are what the game draws, and it
reads files from another LZ10 encoder. Blanking `2d/title.NCGR_` in the same build changed nothing on the title.

## Files the game never loads
Don't redraw these (guess, except `2d/title`: no script and no ARM9 path names them):
- 342 movie graphics files: `work/gfx/survey/unreferenced.txt` after a render.
- `2d/`: `btn`, `logo`, `title`, `bg/d_g_bg`, `menu/rank_lv_m`, `menu/wireless`.
- `3d/`: `bar_yellow`, `btn`, `icon_roll_arrow`, `pen`, `red_a_s`, `start_s`, and in `menu/`: `dlbtn`, `face`, `face_m`,
  `m_name`, `m_s_0`-`m_s_3`, `message1`, `message2`, `moji`, `msg_board`, `triangle`.
- Pictures used only by the shots that no list plays (`screens.md`, Movie player). Do these last, if at all.
The marker tour (phase 5) and QA (phase 8) will show it if one of them is loaded after all.

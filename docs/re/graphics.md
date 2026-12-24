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

What it missed (found by the playtesters of phase 9): **textures inside the 3D models**. `.nsbmd_` files end in a `TEX0` block with
textures of their own, which no render showed: the 押忍 stamp of the stage map (`Icon`, in both map models) and the 完 badge on
the globe (`KanTex`). All 42 textures of the 8 models have been looked at since (`tools/model.py extract`); the others are
faces, clothes with the squad's crest, people on the map, lights and stars. The files left are palettes, animations
(`NANR`, `NMCR`, `NMAR`, `nsbca`, `nsbtp`), movie scripts, sound and the two icons (the crest).

## How a picture is put together
- **Textures in a model** (verified: changed and seen in the game): `BMD0`, block offsets from +16. `TEX0`: +0x0E list of textures,
  +0x14 pixels, +0x24 pixels of format 5, +0x28 its block palettes, +0x34 list of palettes, +0x38 palettes. A list: count at +1,
  entries from +6, then names of 16 bytes. A texture's entry: u32 = place / 8 in bits 0-15, width 20-22, height 23-25 (8 << n),
  format 26-28, colour 0 transparent 29. A palette's: u16 = place / 8. The tools give them paths like
  `3d/map/st_model.nsbmd_/Icon.ntft_` (`tools/model.py`).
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
- `gfx.encode()` is the strict way back: same map, same tile count. Redraws go through `tools/insert.py` (next section).
- 126 of the 323 cell banks have overlapping sprites (up to 5 layers). Lettering is nearly always a sprite of its own.
- 56 of the files have a few tiles with ink that no picture shows: filler and scraps of scenery, no text
  (`script/unshown.tsv`, looked at).

## Redraws: `tools/insert.py` and `tools/letter.py`
Verified by `tests/test_insert.py` (all 1,387 different pictures redrawn completely, read back as drawn, neighbours in the
same files unchanged) and in the game by the marker build (148 scenes, 1,309 shots) and the English of phase 6.
- `letter.py` draws the operations in `gfx/letters/*.tsv` (clear, fill, text, new sprite boxes) into every copy of a row;
  `gfx/en/` takes hand-drawn PNGs. `insert.py` makes the tiles, maps and sprites. Sprites may move, grow and multiply.
  Where a movie puts a sprite is in the movie file: `gfx/places.tsv` moves it there (`omv.moved()`, same file size).
- Every map belongs to one tile file, but 30 tile files serve several maps; all of a file's pictures go in together
  (`script/users.tsv`).
- Not supported: lettering in format 5 (4x4 block) texture files; the only one with Japanese (`3d/map/FieldTex`) stays as drawn.
  Inside a model it works (`KanTex`): redrawn blocks get the two colours that most blocks have.
  Colours can only be ones the palette rows already have. The same colour can stand under two numbers, and the game may change
  only one of them, so `letter.py` prefers the numbers the picture uses.
- A screen map can name only 1,024 tiles, though some tile files are longer: `insert.py` keeps new tiles below that.

### Room (verified)
Each layer has its fixed place in video memory, in movies and in all other screens (`tools/debug/bglog.lua`, `memlog.lua`
over all 148 scenes). The loader copies whole tile files and checks nothing: a file too big runs into the next layer.

| Layer | Tiles of 16 colours (half as many of 256) |
|---|---|
| sub screen background 0 | 512 |
| sub screen backgrounds 1, 2, 3 | 1,024 each |
| main screen background 2 | 512 |
| main screen background 3 | 1,024 |

- `script/users.tsv` has the limit per file: that of the smallest layer it is ever shown on, or its own size if larger.
- **Sprite files are loaded one right behind the other**, and a sprite can only start at a multiple of the mapping step (64 bytes,
  32 in the few files with mapping 0). All original files are full steps long, so `insert.py` pads to that; a file half a step
  longer tore every sprite loaded after it (score digits, portraits, "YOU"). `tools/debug/objcheck.py` compares both ROMs' loads.
- Sprites: a bank reaches 2,048 tiles; the tool stops at 1,024 or 64 more than the original. Most seen in use at once on the
  sub screen: 43 KB of 128 KB.
- **Main memory:** a stage loads the pictures of all its shots at once. Least free during play: 226 KB (stage 15, extra),
  about 250 KB in stages 1 and 3; versus play and everything outside play over 890 KB. `insert.py` stops at 150 KB of growth per stage. The marker
  build, where nearly every tile is unique, grew all files together by 155 KB, so normal redraws stay far below.
- A free-memory reading of one frame can be wrong by megabytes (taken while the game edits its list): use two frames.

### Marker build and measured boxes
`tools/marker.py build` fills every picture with blocks that hold its number and the block's place in the picture;
`tools/debug/boxtour.py` plays it and reads the blocks back from screenshots. Result: `docs/boxes.tsv`, one line per picture
with the part that is on screen, where, for how long, and the tile limit. Start each redraw from that line.
1,366 of the 1,387 different pictures are used: 1,354 read by script, 12 (turned, shrunk or tiny) measured by eye
(`script/boxes_seen.tsv`). 11 of the menu backdrops need a second console or a broken save, so they were loaded in place
of the options screen's own: their size and place on the layer are right, the rest of that screenshot isn't.

## Movie scripts (`.omv`)
Verified: `tools/omv.py` reads every byte of 1,519 of the 1,520 files the way the game does (layout at its top; the other
file, `s02/ct06_1`, is cut short and crashes the game). It gives every layer's pictures, times, visibility and scrolling.
`nitro.script_pairs`, used for the survey, had found the same pairs by searching for names. About a dozen pictures still come out in wrong colours (for example
`s01/PLD_01_GK/bg0_s`, `s02/01/bg16`, `s13/IN_01/bg0_sb`, `s15/IN_01_a/bg0_s`, `title/bg2_sa`, `title/bg3_sa`), so a palette can also be chosen in a way not understood yet. No lettering but
costume crests was seen in them.
- Names are 24-byte NUL-padded fields with junk after the NUL (often `9bd/`): read up to the NUL only.
- A scene that uses one screen keeps a palette placeholder from another scene in the other screen's list
  (`mv/s02/19bd/bg1`, `mv/s01/IN_03/bg_s`).
- Suffix `_m` = main engine, `_s` = sub engine.
- Lines of a bubble often appear one after another as separate layers, and the text can be a sprite over an empty bubble.
  Redraw all pieces of a scene together.

## Poison test (verified 2026-12-23)
`2d/mv/s00/ST_01/bg7_s.NCGR_` with its pixels blanked and recompressed by `ndspy.lz10`, in a ROM saved by ndspy: the
tutorial's first shot (貴様か！) turns flat, everything else is as before. So these files are what the game draws, and it
reads files from another LZ10 encoder. Blanking `2d/title.NCGR_` in the same build changed nothing on the title.

## Files the game never loads
`used` = `no` in `script/graphics.tsv` (21 rows): don't redraw them. Verified with every file opened in 148 scenes logged
(hooks at 0x0207B424 and 0x0207B454): none of them is, and no program text names them. Five of the 21 are loaded with a
movie shot, but their layer or sprite is off or off screen all the time; the row's notes say which.
- 342 movie graphics files: `work/gfx/survey/unreferenced.txt` after a render.
- `2d/`: `btn`, `logo`, `title`, `bg/d_g_bg`, `menu/rank_lv_m`, `menu/wireless`, `menu/rank_level` (the game opens
  `3d/menu/rank_level`), and the three `mv/s03/PLD_01_GK/bg2_sb`-`bg4_sb`, which only a stray `s06/PLB_01_GK.omv` names.
- `3d/`: `bar_yellow`, `btn`, `icon_roll_arrow`, `pen`, `red_a_s`, `start_s`, and in `menu/`: `dlbtn`, `face`, `face_m`,
  `m_name`, `m_s_0`-`m_s_3`, `message1`, `message2`, `moji`, `msg_board`, `triangle`.
- Pictures used only by the shots that no list plays (`screens.md`, Movie player). Do these last, if at all.
The marker tour (phase 5) and QA (phase 8) will show it if one of them is loaded after all.

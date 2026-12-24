# Polish

Small faults found while translating and lettering; phase 7 fixed or settled them all. Look at a scene with
`python -X utf8 tools/preview.py show SCENE` and `game SCENE`. `settled:` = looked at in the game beside the original and left
as it is, with the reason. New points go in with an empty box.

## Redone in phase 7
- [x] s08 `OP_03/bg0_s`: the plate over the girl's hand is gone, the words stand under her arm
- [x] s10 `OP_02/bg0_m`: "Slim down with pyramid power" is tilted with the magazine
- [x] s11 `OP_03/bg2_m`: the red and black rays are repaired along the rays (`heal ... @x,y`)
- [x] s04 collars: SUN | RISE over two lapels, SUNRISE on a single one, TOWN and SUNSET on the coat bands, also in `KNA_05_BD/bg1_s` and
      `KNA_06/bg2_s`, which were kept before (D17)
- [x] s04 `IN_03/bg0_s`: "Hmph!" ran under the next caption; the sign behind the speed lines looked like a scribble under a line
- [x] s04 `PLA_01_GK/obj_s`: HEAVE-HO!! stands inside its bubble; `OP_02/bg0_m`: the father's hair and jaw are redrawn
- [x] preview s06: the bubble of "Sensei, what on earth is this?" has its outline back
- [x] s05 `ED_03/bg1_s`: magazine lines without yellow plates
- [x] s09 `OV_02/obj_s`: the poem stands on three lines (5-7-5)
- [x] s13 `KNB_05_BD/obj_s`: the business card ended above the panel's edge for some frames
- [x] cm `ct07_1_a/bg4_s`, `bg9_s`: stray dark pixels beside IT!
- [x] Rank-up `rnk/LV_01/obj_s`: the names in the small frames have their own narrow lettering, centred in the frame
- [x] Menu `songtitle.tex`: the K of "Koi no Dance Site" was damaged; `g_p.tex`, `g_s.tex`: the red wireless lines were blurred
- [x] `bg/sleep/bg0_s_a`: blurred outline (the telling-off after closing the DS in the tutorial, warp `sleep`)
- [x] Script: s04 "Save it till you beat us!", "Let us join too!!"; s05 "My hand has cramped!"; s14 "Agh... gagh..."; s15 "Earth!" as in
      the preview; preview s06 "Sigh..." as in the stage
- [x] `dl_title`: "(Demo)" is back; the description moved to make room (`docs/re/text.md`)

## Settled
- [x] s13 `OP_01/bg1_m`: the man's head hides the middle of KABOOM!; settled: the original's ドーン stands behind him too
- [x] s13 `OP_03/bg2_m`: flat patch in the hair above OUENDAAAN!!; s14 `OP_04/bg2_s`: shoulder and cap redrawn by hand; preview s10: the face
      behind the bubbles is flatter; settled: not noticeable at the game's size, the art under the Japanese does not exist
- [x] preview s04: お好み焼き and a tiny bubble stay; settled: too small to read in Japanese as well
- [x] Speed lines lost behind a word: s02 `01_2`, s03 WHAM! and THUD THUD, s04 `ED_04/obj_s`, s11 `OP_01/bg0_m`, `bg1_s`; settled: the lines around
      them carry the movement, nothing looks broken
- [x] Menu difficulty prompt and buttons; menu `multi_bg_01` "Chartered"; settled: the original has
      flat plates in these places
- [x] Very small: s04 `KNB_03_BD`, `KND_03_BD`, story previews (s09 sash, s15 bubbles), s09 `KNA_02` sash, bus signs; settled: as small in Japanese, and
      the full-size line comes again in the stage (previews) or the words are part of a sign
- [x] Smaller than the original: s09 `OP_01` WHAM!, m01 FROGGER, CROCODILE, Woo-hoooo!!, Eeeeeek!!; settled: the largest size that fits the free space
- [x] s05 `OV_01` poem: four lines; settled: its first line is shown again 51 pixels to the left, so it has to stay narrow
- [x] s12 `KNC_07_GD`: the result mark covers part of both bubbles; settled: in the original too, and they can be read before the mark comes

## Seen in the game
- [x] Sprites: `tools/debug/objcheck.py`
- [x] Clear counter with 11, 12 and 14 clears (warps `map_4` to `map_6`)
- [x] s02 `15bd`, `15gd`, `16`; s01 `IN_03`, `KNB_02_GD`, `IN_04`, `OV_01`, `OV_03`; s05 `KNA_01`, `KNA_03_GD`; s06 `OV_01`; s10 `ED_04`, `OV_02`; s11 `OV_04`;
      s13 `KNB_05_BD`; m03 FLASH
- [x] The versus previews: blank in the shot viewer, right in the menu (warps `link_pick_1` to `link_pick_6`)
- [x] Wireless, multiplayer, Download Play and sleep screens (all `link_*`, `dl_*`, `ram_error`, `sleep`), rank names in the small frames
- [x] `tools/shotcheck.py`: every shot with lettering played, each text's ink compared with the screenshots; what the original hides too is in
      `script/hidden_ok.tsv`

# Polish

Small faults found while translating and lettering; phase 7 fixes and ticks them all. Look at a scene with
`python -X utf8 tools/preview.py show SCENE` and `game SCENE`. The picture review after phase 6 (every picture beside its original,
`tools/review.py pictures`) settled most of the first list: those lines are gone, history is in git.

## Lettering, accepted for now (verdict `fixed` in `work/qa/pictures/verdicts/zz_accepted.tsv`; remove the line there when you redo one)
- [ ] s08 `OP_03/bg0_s`: the white plate of "It's all because I'm too cute...!" covers the girl's hand
- [ ] s10 `OP_02/bg0_m`: "Slim down with pyramid power" stands on an upright plate on the slanted magazine
- [ ] s11 `OP_03/bg2_m`: seams in the repaired red and black rays left of the violinist

## Lettering, rough but passed by the review
- [ ] s04: collars and coat bands in 7 to 9 pixels (`KNA_05_GD/bg1_s`, `KNA_06`, `ED_04/bg2_s`, `OP_03/bg0_s`, `bg1_s`)
- [ ] s09 `KNA_02`: narrow sash; menu `multi_bg_01`: the bus signs are 8 pixels, "Chartered" is a flat plate
- [ ] s13 `OP_01/bg1_m`: the man's head hides the middle of KABOOM; `OP_03/bg2_m`: flat patch in the hair above OUENDAAAN!!
- [ ] s14 `OP_04/bg2_s`: shoulder and cap at the left edge are redrawn by hand
- [ ] preview s10: the face behind the bubbles is flatter than the original; preview s04: お好み焼き and a tiny bubble stay (too small)
- [ ] cm `ct07_1_a/bg4_s`, `bg9_s`: a few stray dark pixels beside IT!
- [ ] s09 `OV_02/obj_s`: the poem stands on four lines, three (5-7-5) would show its form; so does s05 `OV_02` (its first line repeats
      51 pixels to the left in the original, so it has to stay narrower than that)
- [ ] Speed lines or art lost behind a word: s02 `01_2` WHAM!, s03 WHAM! and THUD THUD, s04 `ED_04/obj_s`, s11 `OP_01/bg0_m` and `bg1_s`
- [ ] Flat boxes: s04 `PLB_01_GK/obj_s` (white behind HEAVE-HO!!), s05 `ED_03/bg1_s` (yellow, magazine), menu difficulty prompt and buttons
- [ ] Very small: s04 `KNB_03_BD` "Here's your change...", `KND_03_BD` "Pressed too hard...", story previews (s09 sash, s15 bubbles)
- [ ] Smaller than the original: s09 `OP_01` WHAM!, m01 FROGGER, CROCODILE, Woo-hoooo!!, Eeeeeek!!
- [ ] s12 `KNC_07_GD`: the result mark covers part of both bubbles, in the original too; the small English suffers more

## Script, minor points of the last story review
- [ ] s04 `OP_02/bg0_m`: "Talk big after you beat us!" could be "Save it till you beat us!"; `KNA_03_GD/bg1_s`: "Let us join too!!" without the comma
- [ ] s05 `PLB_01_GK/obj_s`: Tanaka's kung fu voice: "My hand has cramped!"
- [ ] s14 `OP_04/bg2_s`: "Aga... gaga..." reads as a word: "Agh... gagh..."
- [ ] s15 `IN_01_a/bg7_s` has "Earth:", the preview "Earth!"; make them the same
- [ ] preview s06: "Phew..." is the panel that says "Sigh..." in the stage (`KNA_07/bg1_s`)

## To see in the game (only checked as rendered pictures so far)
- [x] Sprites: `tools/debug/objcheck.py` after the redraws of the review: 151 of 151 scenes without a clash
- [ ] Clear counter on the stage select with 10 or more clears (`2d/menu/clear.cells`: the 1 of the 10 stood behind its plate, fixed)
- [ ] Never seen on a game screenshot: s02 `15bd`, `15gd`, `16`; s01 `IN_03`, `KNB_02_GD`, `IN_04`, `OV_01` heading, `OV_03` CHEER FAILED; s05 `KNA_01`,
      `KNA_03_GD`; s06 `OV_01` title; s10 `ED_04`, `OV_02`; s11 `OV_04`; s13 `KNB_05_BD` (is the business card cut off?); m03 FLASH
- [ ] The versus previews (`m01`-`m05`): the shot viewer shows them blank, in the original too
- [ ] Wireless, multiplayer and sleep screens were only seen in part; long rank names in the small frames of the rank-up movies

## Minor points of the second harness review of phase 6
- [ ] A check that plays every shot with lettering and compares each text's ink with the screenshots, per place of a sprite: `offscreen.py`
      and the picture review can't see text behind another layer, a sprite over its own copy, or a wrong palette. Leave out
      what only the O/X result mark covers
- [ ] s04 `KNA_05_BD/bg1_s` (朝 on the father's lapels) and `KNA_06/bg2_s` (夕) are kept as "an emblem", but they are the cut-off start of
      朝日町 / 夕日町: letter them like the other collars (D14) or give the true reason in `script/keep_jp.txt`
- [ ] s04 collars: "SUN" / "RISE" over two lapels in some pictures, "Sunrise" in others; use one form
- [ ] Rank-up `2d/mv/rnk/LV_01/obj_s`: "Full-Fledged Member" is wider than its frame (warp `rankup_05`); narrower font or two lines

## Text
- [ ] `dl_title` (trial version in another DS's Download Play list) drops "(Demo)": 48 bytes are too few, move the string (`docs/re/text.md`)

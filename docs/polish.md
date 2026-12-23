# Polish

Small faults found while translating and lettering; phase 7 fixes and ticks them all. Look at a scene with
`python -X utf8 tools/preview.py show SCENE` and `game SCENE`.

## Lettering
- [ ] s02 `08b`/`14`..`16`: not seen in a screenshot yet: `15bd` KYAHAHAHA, `16` SPLOOOSH / GRR, `15gd` "What lovely tea!"
- [ ] s02 `01_2`: WHAM! sits in a flat red patch, the speed lines behind it are gone
- [ ] s03: grandstand behind THUD THUD, the announcer's lapel behind OUENDAAAN, speed lines behind WHAM! are roughly repaired
- [ ] s04 `PLB_01_GK/obj_s`: the white behind HEAVE-HO!! is a rectangle wider than its bubble
- [ ] s04 `OP_02/bg0_m`: speckles in the hair behind "Who're you calling..."
- [ ] s04 `ED_04/obj_s`: the speed lines around the three cheers are gone
- [ ] s04: vertical English on black over the lettering of the coats' collars looks like a label
- [ ] s04 `KNB_03_BD` "Here's your change...", `KND_03_BD` "Pressed too hard...": very small
- [ ] s05 `PLA_01_GK/bg0_m`: dark stripes at the right end of the shop curtain
- [ ] s05 `OV_01/bg0_s`: faint marks on the closed-shop sign, the curtain behind it looks patched
- [ ] s05 `ED_03/bg1_s`: the magazine's lettering sits in flat yellow boxes
- [ ] s05 `OV_01` poem, `KNA_01` technique names, `KNA_03_GD` caption; s06 `OV_01` title: not seen in a screenshot yet
- [ ] s07 `PLB_01_NL/bg1_s`: left edge of the burst is rough; `OP_03/bg2_m`: smudges around OUENDAAAN!!
- [ ] s08 `OP_01/bg3_s`: the boy's hair and ear under the old caption are flat; `OP_03/bg0_s`: smear over the girl's hand
- [ ] s12 `KNC_07_GD`: the result mark covers part of both bubbles, the small English is hard to read there
- [ ] s01 `KNA_03_GD/bg1_s`: dots of the Japanese left under KATSUDON!; `OP_02` "Not listening": a dash left at its right end;
      `OP_01/bg` "I can't study...": a mark at the bubble's left edge; `OP_02` "O...": specks beside the first bubble
- [ ] s01: "I have to get fit!", "I need stamina!" (`IN_03`), two bubbles of `KNB_02_GD`, OSU!! in `IN_04`, the `OV_01` heading: not seen in a screenshot yet
- [ ] s09 `OP_01` WHAM!: smaller than the original, last change not replayed; specks on the repaired sashes
- [ ] s10 `ED_04`, `OV_02` sign: not seen in a screenshot yet; faint repair marks on the letter (`OP_01/bg1_m`) and around MUNCH
- [ ] s06 `ED_01/bg0_s`: bits of the Japanese banner show under the "Seizan Furin Exhibition" plate
- [ ] s09 `OV_02/obj_s`: the poem stands on four lines, three (5-7-5) would show its form
- [ ] s11 `OP_03/bg2_m`: blotchy red behind the shout; `OP_01/bg1_s`: the pole behind the station sign is gone; `OP_02/bg1_s`,
      `bg2_s`: TA-DAH on flat red; `OP_02/bg3_s`: dark blot beside "GIVES"; `OV_04` last word, `OP_03` Gyaaah!!: not seen in a screenshot yet
- [ ] s11 `OP_01/bg0_m`: the art behind URGH, IT HURTS! is repaired with dark blocks
- [ ] All scenes: Japanese panels read right to left. Where two captions or bubbles of one panel stand side by side, check that the
      English reads in the right order from left to right and top to bottom (s11 `OP_01` "But..." was wrong and is fixed)
- [ ] s14 `OP_03/bg0_m`: the large KEEP DRY sign half covered by an arm is still Japanese; pale marks beside "Aga... gaga..."
      (`OP_04/bg2_s`) and the second "O..." (`OP_04/bg0_m`)
- [ ] s13 `OP_01/bg1_m`: the man's head hides the middle of KABOOM; `OP_01/bg0_m`: blotches below the right caption; `KNB_05_BD`:
      the business card can be cut off
- [ ] s14 `KNA_02/obj_s`: "SHOOT LIKE CRAZY!!" is torn apart over its bubble
- [ ] cm: the countdown digits stand on red cards; specks on the faces under WE / DID / IT!; IT! not seen in a screenshot yet
- [ ] m01: FROGGER, CROCODILE, Woo-hoooo!!, Eeeeeek!! are smaller than the original; m03: traces under AHAHA, FLASH not seen yet
- [ ] preview: the story preview texts are tiny; the bubbles of `s15` ("Now is the time! / All together / Let's go!") and the sash of
      `s09` are tight, the parts marked `~` in `script/text.tsv` still show Japanese; the versus previews (`m01`-`m05`) are only seen
      as rendered pictures (the shot viewer shows them blank, in the original too)
- [ ] `dl_title` (trial version in another DS's Download Play list) drops "(Demo)": 48 bytes are too few, move the string (`docs/re/text.md`)
- [ ] menu: traces of the Japanese beside "Slide the map and tap someone to cheer for!" and above "Time" on the result graph; plates on the
      difficulty prompt and buttons, Yes/No flames and bus signs look flat; long rank names spill past the small frames of the rank-up movies;
      wireless, multiplayer and sleep screens were only seen in part
- [ ] cm: check "CHEER FAILED" (`s01/OV_03`) in the game

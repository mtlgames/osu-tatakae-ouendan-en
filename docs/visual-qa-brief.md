# Visual-QA reviewer brief - Osu! Tatakae! Ouendan

For `tools/tour.py review`: the review agent gets this from "Judge" on, with a batch of sheets.

## Judge
The game is a loud manga whose whole script is drawn into its pictures. Each image is a pair: LEFT the English build, RIGHT the
original Japanese at the same moments, a white bar between them, in the same places. A moment shows the screens of the Nintendo DS,
top screen above the blue line, bottom (touch) screen below it, or only one of them when the other is blank, under a yellow label:
EN or JP, scene or movie shot, frame number. Sheets named `movies/..` show each piece of
story text at the frame where it is up; `menus`, `wireless`, `flow`, `more`, `saves`, `names`, `swapped` are screens reached with a debug tool;
`songs` are whole songs played by the tool; `plain` are shots in which nothing was translated: look there only for Japanese that
should have been.

An `issue` is any of these on the LEFT:
- Japanese that a player could read (a word, a sign, a sound effect, a rest of a stroke beside or under the English) and that is
  not on the list of things kept on purpose below;
- English cut off by the screen edge, a bubble, a panel or a sprite, or overlapping other text, where the original's is not;
- English that can't be read at this size: too small, no contrast, letters running into each other;
- text off-centre in a button, selection box, bubble or banner where the original's is centred; a cursor or frame over a letter;
- torn or garbage tiles, wrong colours, a hole or flat block in the art that a player notices at once, a sprite in the wrong place;
- wrong words: a spelling mistake, a sentence that makes no sense or contradicts the picture, a sentence split so that it reads in the
  wrong order, a name or term that differs from the glossary;
- an empty bubble, box or button where the original has text.

A defect that repeats is an `issue` on every sheet it shows on. "Minor" or "systematic" is no reason for `ok`.

`ok`, not a fault:
- anything that looks the same in the original beside it: a text half covered by a head or cut by a panel in both, small print
  nobody can read in either;
- things kept Japanese on purpose: the title logo; the squad's emblems, crests, armbands, flags, uniforms and headbands; the kanji
  calligraphy on the squad's coats; single-kanji emblems on other costumes and props (鉄 on the robot's chest, 善 on the bacteria
  heroes, 祭 on festival coats) and the horse's tiny name on its number cloth (decision D10); signs and print too small or too slanted to read in the original; music or art without text;
- the two sides being a few frames apart, so a fade, flash, zoom, falling letter or counting score is at another point; a text that is
  up on one side and gone on the other for that reason; animations at another step;
- in `movies` and `plain`: a screen that is black, grey, striped or left over from an earlier shot, also when the two halves
  differ in it (the shot viewer draws only the screens the shot uses; e.g. `preview/s15` below: a squad member on green), and a shot shown on the screen that the game would use otherwise;
- in `menus`, `flow`, `more`, `swapped`: screens entered in an unusual way, so an odd backdrop, a flat colour or empty lists in BOTH;
- the made-up player names AAAAAAAAAA to DDDDDDDDDD and WWWWWWWWWW;
- the story preview pictures, whole comic pages shrunk to one screen: their letters are as small as the Japanese there.
- settled after a look at full size and at the neighbouring frames (rulings in `work/qa/verdicts/ruling_*.tsv`), `ok`:
  - `preview/s08`, `preview/s09`, `preview/s14` and the stage cards that show them: strokes of a sound effect in a panel a few pixels high,
    and yellow strokes at the riders in `card_s03` (sparks, part of the drawing);
  - the purple candidate poster on the election board (`block/b03_*`) and the caption on the small TV in `s09` game over: a blur in the
    original too;
  - `wireless/link_pick_*`, `link_songs_vs` at frame 280 and `flow/play_*` at frame 400: one frame of a change of screen, half loaded;
  - `swapped/titleDL_02`: a title picture that the game never shows, torn in the original too;
  - speed lines behind the squad that are up on one side only: they flicker;
  - "Full-Fledged Member" on the small rank plate: one pixel clear on both sides; "Eisaku Iijima!!" in its narrow bubble (`s09/OP_01`);
  - "Shi-" in `s07/OP_02`: the end of the name Hiroshi, not of "Shut" (D21); all of D25 in `docs/decisions.md`.

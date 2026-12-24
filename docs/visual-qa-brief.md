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
  calligraphy on the squad's coats; signs and print too small or too slanted to read in the original; music or art without text;
- the two sides being a few frames apart, so a fade, flash, zoom, falling letter or counting score is at another point; a text that is
  up on one side and gone on the other for that reason; animations at another step;
- in `movies` and `plain`: a screen that is black, grey, striped or left over from an earlier shot in BOTH halves (the shot
  viewer shows only the screens the shot uses), and a shot shown on the screen that the game would use otherwise;
- in `menus`, `flow`, `more`, `swapped`: screens entered in an unusual way, so an odd backdrop, a flat colour or empty lists in BOTH;
- the made-up player names AAAAAAAAAA to DDDDDDDDDD and WWWWWWWWWW;
- the story preview pictures, whole comic pages shrunk to one screen: their letters are as small as the Japanese there.

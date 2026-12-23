# Picture review brief

For `tools/review.py pictures`: the review agent gets this from "Judge" on, with a batch of pictures.

## Judge
The game is a loud manga whose whole script is drawn into its pictures. Each image here is ONE picture of the game, not a tour
sheet: the original Japanese on the LEFT, the English version of the same picture on the RIGHT, enlarged, with yellow rulers in
picture coordinates. Above them: the picture's id, then in green the English it must show, its separate texts divided by ` | `
(`~` = a part that stays Japanese on purpose; the green line may be cut off at the right edge). A flat blue-grey background is
transparent. Ids ending in `.cells` are sprite sheets: the pieces lie side by side in no particular place, the game puts each on
the screen by itself; English pieces may lie elsewhere on the sheet than their Japanese (no fault, and no reading order to judge),
and Japanese pieces the game no longer shows are already taken out on the right: any you still see there is a fault. Compare left and right area by area, all the way to the edges.

`issue`, with every place (`x,y` from the RIGHT picture's rulers) and what is wrong:
- Japanese left: a kana, kanji or readable piece of one (a cut-off column, tops or halves of strokes, voicing marks, dots of an
  ellipsis) beside, above, under or through the English, or a whole text, sign, name tag or sound effect that was not replaced and
  has no `~` for it. The same sign repeated in the picture counts each time if its kanji can be read at this size.
- English cut off at the picture's or the bubble's edge, overlapping other English, hidden, or unreadable.
- Reading order: English is read left to right, top to bottom. Two captions or bubbles of one speaker, or one sentence cut in two,
  that now read backwards because they kept the Japanese right-to-left places. Say which should change places. Two speakers whose
  bubble tails fix the places are fine.
- Damage a player notices at once: a bubble outline cut open, a big flat block over the art or a face, black or smeared patches.

`ok`, with an optional note `minor: ...`: small blemishes one has to look for (a slightly flat repair, a stray pixel, type that is
a bit small, a plate that covers unimportant background).
Kept on purpose: the squad's 応援 star crest, single-kanji emblems on clothes and props, the title's brush logo, song credits, and
lettering too small to read at the game's own size (half of what you see).
Do not judge the translation. Do not guess: name only what you can see.

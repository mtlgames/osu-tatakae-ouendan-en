# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1-D8 come from the owner's standing answers in the harness prompt (2026-12-23).

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-23 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first). |
| D2 | 2026-12-23 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons. |
| D3 | 2026-12-23 | Credits | stay Japanese, translate | English. |
| D4 | 2026-12-23 | Abbreviations | engine work first (default), abbreviate | Skill default, not asked: full names and terms, engine work before shortening. |
| D5 | 2026-12-23 | Graphics text left in Japanese | none (default), list | Translate all of it (titles, menus, banners, cards). The original Japanese logo stays only if it has no official English version. |
| D6 | 2026-12-23 | Specs and plans | need approval, pre-approved | Pre-approved: go through every checkpoint without asking. Never run `gh release create` or change the repo's visibility; the run ends at a built and verified release zip. |
| D7 | 2026-12-23 | Existing saves or savestates | list | None provided; build the debug tool as usual. |
| D8 | 2026-12-23 | Review agent | `agent[:model[:effort]]` | `claude:claude-opus-5-6:high`. |
| D9 | 2026-12-23 | Lettering (agent's choice, pre-approved) | 8 open fonts compared at 10-16 px; upright or sideways English | Horizontal English everywhere. Boogaloo in bubbles, captions and labels, Mouse Memoirs in very narrow bubbles, Bangers for big sound effects. Narrow Japanese caption columns become wide boxes in a free part of the panel. |
| D10 | 2026-12-23 | Emblems and tiny signs (agent's choice, pre-approved; the user can overrule) | redraw all, keep all, keep only emblems | The squad's 応援 star crest and single-kanji emblems on costumes and props stay as drawn: they are logos, not text to read. So does lettering that nobody can read at the game's size (under about 6 pixels). Everything else is redrawn. The list, with a reason each: `script/keep_jp.txt`. |
| D11 | 2026-12-23 | Title (agent's choice, pre-approved) | English logo, original logo | The game has no official English title, so by D5 the brush logo stays; its small reading line becomes "Osu! Tatakae! Ouendan", and "Touch to Start" and the trial's "Demo" are English. Song titles are the official English ones or romanised, since the songs are sung in Japanese. |
| D12 | 2026-12-23 | Staff names (agent's choice, pre-approved) | official spelling, usual reading | Official spellings where there is one (singers, lead staff); the others are the usual reading of the kanji and may be wrong for a person. |
| D13 | 2026-12-23 | Lines too long for their picture (agent's choice, pre-approved) | abbreviate, shorten, smaller type | Never under 11 pixels: the box is moved or widened first, then the line is reworded shorter without losing its point. |
| D14 | 2026-12-23 | Signs and small lettering inside the art (agent's choice, pre-approved) | keep, one sign per picture, every readable sign | Every sign a player can read is lettered, also when it stands several times in one picture (KEEP DRY on the robots of stage 14). Lettering on tags, bands, collars and signs may go under the 11 pixels of D13 when the sign itself is smaller; dialogue may not. Whatever still stays has its reason in `script/keep_parts.tsv` (parts of a picture) or `script/keep_jp.txt` (whole pictures). |
| D15 | 2026-12-23 | Two captions of one sentence side by side (agent's choice, pre-approved) | keep the Japanese places, swap, stack | They are swapped or stacked so that the English reads left to right, top to bottom. Not swapped: bubbles of two different speakers. |
| D16 | 2026-12-24 | A line the game spells one sprite at a time, from right to left (agent's choice, pre-approved) | one whole word on one sprite, letters on the Japanese places, move the sprites | The sprites are moved in the movie file (`gfx/places.tsv`), so that the English appears letter by letter from left to right: "G... Guys..." in stage 4. |
| D17 | 2026-12-24 | The town names on coats, one or two characters per lapel (agent's choice, pre-approved) | keep as emblems, one form everywhere, by lapel | Lettered everywhere. Two lapels read SUN and RISE, or SUNSET and TOWN; a single lapel reads SUNRISE. Nothing smaller than the band allows. |
| D18 | 2026-12-24 | Text that something in the picture hides (agent's choice, pre-approved) | move every text into the open, accept what the original hides | A line of dialogue must be readable in at least one frame. Background signs and effects may stand behind people, bubbles and result marks where the Japanese did. Each accepted text has its reason in `script/hidden_ok.tsv`. |
| D19 | 2026-12-24 | Dialogue in the story previews of the menu (agent's choice, pre-approved) | 11 pixels as in D13, smaller, leave lines out | Exception to D13 and D14: the preview pictures (`preview/*`) are whole comic pages shrunk to one screen, so their lines may go down to 8 pixels, as small as the Japanese there. The same line comes again at full size in the stage. Everywhere else dialogue stays at 11 pixels or more. |

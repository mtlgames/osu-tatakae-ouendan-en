# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

All from https://github.com/google/fonts (`ofl/`), downloaded 2026-12-23, drawn with antialiasing by `tools/letter.py`.

| File | Licence | Redistributable in a patch | Used for (style in `letter.py`) | Changes made |
|---|---|---|---|---|
| fonts/Boogaloo-Regular.ttf | OFL 1.1 (Boogaloo-OFL.txt) | yes, as rendered glyphs | `bubble`: speech, captions, labels; legible from 11 px | - |
| fonts/MouseMemoirs-Regular.ttf | OFL 1.1 (MouseMemoirs-OFL.txt) | yes, as rendered glyphs | `narrow`: columns under about 45 px; from 14 px | - |
| fonts/Bangers-Regular.ttf | OFL 1.1 (Bangers-OFL.txt) | yes, as rendered glyphs | `sfx`: big sound effects; from 18 px | - |

All printable ASCII of the three was drawn in the game and looked at (`python -X utf8 tools/debug/torture.py`, repeat it
after a change). Bangers has no small letters. "ij" touches in Mouse Memoirs at 14 px.

Tried and left: Comic Neue, Pangolin, Sniglet (too wide for the bubbles), Patrick Hand (thin at 12 px), Acme (wider than
Boogaloo).

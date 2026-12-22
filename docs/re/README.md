# Reverse-engineering notes

One file per subsystem. Mark every finding with how far it is proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| `files.md` | ROM layout, compression, file types and names, free space | verified, except where marked |
| `text.md` | the few real strings (banner, Download Play), their encoding and pointers, the nickname font | verified, except where marked |
| `graphics.md` | how pictures are stored and paired, movie scripts, the graphics-text survey (`script/graphics.tsv`), unused files | verified by rendering and a poison test, except where marked |
| `screens.md` | screen numbers and how to jump to them, game state, save format, movie player | verified by `tools/debug/check.py`, except where marked |

## Earlier work on this game
None to build on (web search, 2026-12-23): no English patch of this first game turned up, only a GameFAQs translation
guide (TheFreak) and spam pages that claim a patch. Ouendan 2, a separate game, has a menu patch and an unfinished
English project; both say little about formats.

# Text strings

The game has almost no text strings: dialogue, menus, messages, song titles and credits are all drawn as graphics
(`graphics.md`). Verified by scanning the decompressed ARM9, ARM7 and every unpacked file outside `sound_data.sdat` for
runs of five or more Shift-JIS or UTF-16 kana: outside the places below, every hit is code, tile-number, palette or
animation data. (One stray Windows shortcut, `2d/mv/m04/IN_04/*.lnk`, holds a developer's network path; the game never
opens it.)

| Where | Encoding | Text | Pointer | Limit |
|---|---|---|---|---|
| ROM banner (header 0x68 -> 0xBA600, version 1), six languages at +0x240, 0x100 bytes each | UTF-16LE, NUL-padded | おす! たたかえ! おうえんだん / Nintendo (the same in all six) | fixed offsets | 127 characters |
| ARM9 0x0208 97D8 (file offset 0x897D8 decompressed) | UTF-16LE, NUL-terminated | おす! たたかえ! おうえんだん(おためし) | u32 at 0x02052B1C | see below |
| ARM9 0x0208 9808 (0x89808) | UTF-16LE, NUL-terminated, CR LF | しんにゅうだんいん、だいかんげい! / ためしにおうえんしてみるべし!! | u32 at 0x02052B20 | see below |

- The two ARM9 strings are the title and description another DS shows in its Download Play list. Verified: each has
  exactly one pointer, side by side in one literal pool with `data/mbicon.nbfc` and `.nbfp`, the shape of an
  MBGameRegistry. Not seen on screen: that needs a second DS. The SDK's limits are 48 characters for the title and 96
  for the description (guess: from the SDK, not from this game's code).
- Pointers are plain u32 RAM addresses. The strings can grow in place only to 0x89808 and 0x89850; both have one
  pointer, so relocating is easy. The English build moves the description to 0x89814 (pointer at 0x52B20 changed), so
  that each has 60 bytes: 29 letters and the end mark (`ENGLISH_SLOTS` in `tools/romtext.py`).
- The banner's CRC16 (banner +2, over 0x20-0x83F) must be updated with the text.
- `script/strings.tsv` holds them; `tools/romtext.py` extracts and writes them in place (round trip and banner CRC tested in
  `tests/test_extract.py`).
- No control codes, no script, no text engine for the rest.

## The "connection lost" screen (0xC3): the one text printer
Verified with `tools/debug/vramdump.lua` (scene `ram_error`) and a test build that shows English there.
A trial version whose host is gone can't read files, so its message is in the ARM9: 16-colour 8x8 tiles at 0x020865A8 (171,
ASCII from the space on, then 75 tiles of ready-made Japanese), palette at 0x020863A8. 0x0205EFF8 prints a string: one byte
= tile byte - 0x20, at most to the right edge, no line breaks. 0x0205B2A4 on: four strings, copied to the stack first, so
their slots can't grow: rows 9 and 10 from column 9 (15 letters each), rows 12 and 13 from column 5 (23 each). The Japanese
uses two rows per line, upper and lower halves. In English each row is a line of its own: `lost_1a` to `lost_2b` in
`script/strings.tsv`. The survey missed it (it covered files only); a render of the ARM9's whole data area as tiles shows no
other picture.

## The one font
`data/2d/font10x11.*` and `data/3d/menu/font10x11.ntft_`: 10x11 px cells, 12 to a row, in the DS firmware's nickname
character set: ASCII, accented Latin, kana, symbols, no kanji (verified: rendered and read). The game draws players' DS
nicknames in the wireless lobby with it (guess: from the character set). It already has every Latin letter, so it needs
no change.

## Free space
See `files.md`, "Room for bigger files".

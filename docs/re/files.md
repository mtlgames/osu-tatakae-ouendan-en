# ROM layout, files and compression

Tools: `tools/nitro.py unpack` writes every file decompressed to `work/unpacked/`; `tools/ndsimage.py` compresses files and
the ARM9 and lays the image out again (`rebuild()`, used by `tools/build.py`).

## Layout (verified: read from the header and the FAT)
- 64 MiB image, used size 0x3FF4410 (header 0x80). The 48,112 bytes after it hold the Download Play RSA signature
  block (`ac` at 0x3FF4410, 0x88 bytes), then padding.
- ARM9 at 0x4000: 0x52E64 bytes compressed, RAM 0x02000000. ARM7 at 0x57000: 159,528 bytes, RAM 0x02380000.
  **No overlays.**
- 11,378 files from 0xBB000 to the end of the used area. Files start on 512-byte boundaries: the gaps add up to
  2,975,019 bytes.

## Compression
- **ARM9 is BLZ-compressed** (verified: `ndspy.codeCompression.decompress` gives 568,664 bytes with readable paths and
  code). The module-params word for the compressed end (0x02052E64) is at 0xB10, in the block at 0xAFC. Autoloads: ITCM
  0x01FF8000 (0x620 bytes) and DTCM 0x027C0000 (0x60 bytes). Static BSS: 0x0208A6C0-0x0209D640.
  12 bytes follow the stored ARM9 (`2106c0de`, two offsets), not counted in its header size.
- **Every file whose extension ends in `_` is one LZ10 stream** (type 0x10), nothing around it (verified: all 11,333 of
  them decompress). The other 45 files are raw.
- The game accepts files recompressed by another LZ10 encoder: see "Poison test" in `graphics.md`.
- **The original's encoders are reproduced exactly** in `tools/ndsimage.py` (verified: all 11,333 files and the ARM9 come
  back byte for byte, `tests/test_identity.py`). Both are greedy: the longest match (3-18 bytes), the nearest of that
  length.
  - LZ10: distance 4-4096, overlap allowed, no padding after the stream.
  - ARM9: runs from the end backwards, distance 3-4098, a match never overlaps its own output. The first 0x4000 bytes stay
    plain. Padded with 0xFF to a multiple of 4. If the start doesn't compress, more of it must stay plain, because the
    game unpacks in place; the tool does that.
  - Don't use `ndspy.lz10.compress`: its output differs and is 1% bigger.

## File types
| Files | What |
|---|---|
| `data/2d/**` `.NCGR_ .NCLR_ .NSCR_ .NCER_ .NANR_` | Nitro tiles, palettes, screens, sprite cells, cell animations |
| `data/3d/**` `.ntft_ .ntfp_ .ntfi_` | raw texture pixels, palettes, 4x4 block info. No header: format and width are in `script/textures.tsv` |
| `data/3d/**` `.nsbmd_ .nsbca_ .nsbtp_` | 3D models (dancers, map) and their animations |
| `data/mov/**` `.omv_` | movie scripts: one shot of a story scene (layout in `graphics.md`) |
| `data/**` `.oml_ .oml0_ .oml1_` | movie lists: which `.omv` shots a scene plays. A list name leaves out the difficulty suffix (`e n h x`) of the shot file |
| `data/seq/*.seq_` | beat maps, one per song and difficulty (e, n, h, x) |
| `data/anm/**`, `data/bgm/*`, `data/misc/stsel*` | small tables: curves, music loops, stage positions on the map |
| `data/sound_data.sdat` | 37.5 MB: music and voices |
| `data/mbicon.nbfc/.nbfp` | Download Play icon |

Names: `s01`-`s15` story stages, `s00` tutorial, `m01`-`m05` versus-mode scenes, `cm` shared pieces, `rnk` rank-up.
Inside a stage: `IN`/`OP` intro, `KNA`-`KND` the scenes between phases (`GD` good, `BD` bad), `PLA`-`PLD` the top screen
during play, `OV` game over, `ED` ending (guess for `OV` and `ED`: from the names and the pictures).

## Room for bigger files
- 48 KB is free after the used area, less than the redraws may need. Packing files at 4 bytes instead of 512 frees 2.9 MB
  more: `ndsimage.rebuild(..., align=4)`. Turn it on when a build says it is too big.
- **The game depends on neither the 512 alignment nor on where things sit** (verified 2026-12-23): an image with files at 4
  bytes and an ARM9 stored 102,788 bytes bigger, so that the ARM7, file table, banner and all files moved, passed
  `tools/debug/check.py` (148 scenes, 5 saves, 1,518 movie shots); 147 of 150 proof shots are identical to the normal
  build's, the other 3 differ in under 1% of the pixels. Emulator only, not tried on hardware.
- The image is already the full 64 MiB. Going past it needs a 128 MiB header capacity byte: avoid it.
- ARM9 zero runs of 1,248 bytes at 0xB20 and 4,384 at 0x1EE0 are candidates for code, not proven free.

## Consequence for hardware
Any edit breaks the RSA signature, so on real hardware the "send a trial version" menu (お試し版の配信) will probably be
refused by the receiving DS (guess: standard Download Play behaviour, not tested).

# ROM layout, files and compression

Tool: `tools/nitro.py unpack` writes every file decompressed to `work/unpacked/`.

## Layout (verified: read from the header and the FAT)
- 64 MiB image, used size 0x3FF4410 (header 0x80). The 48,112 bytes after it hold the Download Play RSA signature
  block (`ac` at 0x3FF4410, 0x88 bytes), then padding.
- ARM9 at 0x4000: 0x52E64 bytes compressed, RAM 0x02000000. ARM7 at 0x57000: 159,528 bytes, RAM 0x02380000.
  **No overlays.**
- 11,378 files from 0xBB000 to the end of the used area. Files start on 512-byte boundaries: the gaps add up to
  2,975,019 bytes.

## Compression
- **ARM9 is BLZ-compressed** (verified: `ndspy.codeCompression.decompress` gives 568,664 bytes with readable paths and
  code). The module-params word for the compressed end (0x02052E64) is in the block at 0xAFC. Autoloads: ITCM
  0x01FF8000 (0x620 bytes) and DTCM 0x027C0000 (0x60 bytes). Static BSS: 0x0208A6C0-0x0209D640.
- **Every file whose extension ends in `_` is one LZ10 stream** (type 0x10), nothing around it (verified: all 11,333 of
  them decompress). The other 45 files are raw.
- The game accepts files recompressed by another LZ10 encoder: see "Poison test" in `graphics.md`.
- `ndspy.lz10.compress` output is not byte-identical to the original's (1 of 60 sampled files matched) and is 1% bigger.
  The identity build must therefore copy untouched files, not recompress them.

## File types
| Files | What |
|---|---|
| `data/2d/**` `.NCGR_ .NCLR_ .NSCR_ .NCER_ .NANR_` | Nitro tiles, palettes, screens, sprite cells, cell animations |
| `data/3d/**` `.ntft_ .ntfp_ .ntfi_` | raw texture pixels, palettes, 4x4 block info. No header, so no format or size |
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
- 48 KB is free after the used area, less than the redraws may need. Up to 2.9 MB more comes from packing files closer
  than 512 bytes (guess: nothing in the game depends on the 512 alignment; test it in phase 3).
- The image is already the full 64 MiB. Going past it needs a 128 MiB header capacity byte: avoid it.
- ARM9 zero runs of 1,248 bytes at 0xB20 and 4,384 at 0x1EE0 are candidates for code, not proven free.

## Consequence for hardware
Any edit breaks the RSA signature, so on real hardware the "send a trial version" menu (お試し版の配信) will probably be
refused by the receiving DS (guess: standard Download Play behaviour, not tested).

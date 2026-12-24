# Osu! Tatakae! Ouendan - English patch v{VERSION}

Unofficial English fan translation of the Nintendo DS game (Nintendo / iNiS, 2005), the first Ouendan. The whole game is
in English: every story, the tutorial, menus, results, ranks, the sound effects drawn into the pictures, the wireless
and Download Play screens, the ending and the staff roll. The songs are the original recordings, sung in Japanese.

## How to patch

You need your own dump of the Japanese game (`.nds`) with exactly this size and these checksums:

{BASE}

1. Open the `.xdelta` file in this zip with an xdelta patcher (Delta Patcher, xdelta UI, or Rom Patcher JS in a browser).
2. Choose your Japanese dump as the original and save the output as a new file.
3. The patched ROM should match:

{PATCHED}

With the xdelta3 command line: `xdelta3 -d -B 67108864 -s original.nds patch.xdelta patched.nds`

## Notes

- Start the patched game from power-on. Don't load savestates made with the Japanese game: they bring its pictures back.
- Saves are the same in both versions: a save of the Japanese game goes on in English.
- Tested in the DeSmuME emulator, with the wireless screens brought up by a debug tool. Not tested on a real console, nor
  with several consoles together.
- Left in Japanese on purpose: the brush logo on the title screen (the game has no official English one), the emblems and
  the calligraphy on the squad's coats, and marks too small to read in the original.
- The staff's names use the official spelling where one is known, else the usual reading of the Japanese; some may be
  wrong for a person.
- Report bugs at https://github.com/mtlgames/osu-tatakae-ouendan-en/issues
- Do not share patched ROMs.

## Credits

Translation, tools and testing: minhnhattonthat, with extensive AI assistance (Claude by Anthropic). Corrections are very
welcome. Fonts: Boogaloo, Mouse Memoirs and Bangers (SIL Open Font License 1.1). Osu! Tatakae! Ouendan is (c) 2005
Nintendo / iNiS; this patch is not affiliated with them.

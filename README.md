# Osu! Tatakae! Ouendan English translation

Unofficial English fan translation of **Osu! Tatakae! Ouendan** (Nintendo DS, Nintendo / iNiS, 2005): the source text
and tools that build the patch. The whole game is in English. It draws all its text as pictures, so every speech bubble,
caption, sign and sound effect was lettered anew.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Dialogue and story (tutorial, 15 stages with their good, bad and game-over parts, ending) | Translated |
| Menus, results, ranks, system messages | Translated |
| Wireless play and Download Play | Translated; looked at with a debug tool, not with several consoles |
| Signs and sound effects in the pictures | Translated; marks too small to read in the original stay |
| Title screen | "Touch to Start" and the line under the logo are English; the brush logo stays, since there is no official English one |
| Emblems and calligraphy on the squad's coats | Japanese on purpose |
| Songs | The original recordings, sung in Japanese; titles in our letters |
| Staff roll | Translated; some names are the usual reading of the Japanese and may be wrong for a person |

Tested in DeSmuME from a cold boot, not on a real console. Start the patched game from power-on, not from a savestate of
the Japanese version. Known issues: see [Issues](../../issues).

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text: original Japanese and English. |
| `gfx/letters/` | The English lines as they are drawn into each picture; the build reads these. A translation fix goes here and in `script/text.tsv`. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched ROM

Needs Python 3.12+ and your own dump of the Japanese game.

```sh
git clone https://github.com/mtlgames/osu-tatakae-ouendan-en
cd osu-tatakae-ouendan-en
# copy your dump to: rom/Osu! Tatakae! Ouendan! (J)(ProjectG).nds
#   (67108864 bytes, CRC32 2D59B3C8, MD5 fa5ded07c758946bcecb31c2d85613c1,
#   SHA-1 f3b94b69e52ec935711521bbe6b7d9f9f3e6a3cb; the build refuses any other dump, see rom.sha1)
python -m pip install -r requirements.txt
python -X utf8 tools/build.py                          # -> build/osu-tatakae-ouendan_en.nds
python -X utf8 tools/check.py                          # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is Nintendo's and iNiS's and is included only
so the translation can be checked against it. Osu! Tatakae! Ouendan is (c) 2005 Nintendo / iNiS; this project is not
affiliated with them.
Do not share patched ROMs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.

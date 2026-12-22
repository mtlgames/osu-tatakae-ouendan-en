# Osu! Tatakae! Ouendan English translation

Unofficial English fan translation of **Osu! Tatakae! Ouendan** (Nintendo DS, Nintendo / iNiS, 2005): the source text
and tools that build the patch. Work in progress: nothing is translated yet.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Dialogue and story | Not started |
| Menus and system messages | Not started |
| Title screen and graphics with text | Not started |
| Credits | Not started |

Known issues: see [Issues](../../issues).

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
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
#   (67108864 bytes, SHA-1 f3b94b69e52ec935711521bbe6b7d9f9f3e6a3cb; the build refuses any other dump, see rom.sha1)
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

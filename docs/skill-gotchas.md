# Skill gotchas

One line each: the skill reference file it belongs in, then the fact.

- references/setup.md: `emu.py --selfcheck` shoots its final frame 240 frames after the press, so a title that fades to a black load after a touch always fails it. Press during the logos instead (Ouendan: `--mash-key t128,96 --frames 200`).
- references/setup.md: the GUI keyboard check can't be done unattended on Windows: a process started from a background shell doesn't get window focus, and forcing it would steal the user's.
- references/pipeline.md (Identity): `ndsrom.py` on this dump is not byte-identical (6 differing 4 KiB blocks: 0x0, 0x56000, 0x7d000, 0xa4000, 0xba000, 0x3ff4000). Not looked into yet.
- references/graphics.md (Find the source, NDS): an NCER's own mapping field can be junk (0x12FDE4); take the OBJ mapping from the NCGR (0 = 2D, 0x10 / 0x100010 / 0x200010 = 1D).
- references/graphics.md (Survey): pairing tiles, screens and palettes by file name scrambled about 100 pictures and blackened hundreds, which hid speech bubbles from reviewers. Take the pairs from the game's scene scripts, then list pictures that use many colour indices but show few colours, and draw those in grey.
- references/graphics.md (textures): for headerless texture pixels, the width with the smallest difference between neighbouring rows was right nearly every time; allow widths up to 512 even for 16 KB files (button strips of 512x32).
- scripts/ocr_jp.py: rapidocr uses every core. Three shards at once pushed the machine to 100% and made DeSmuME runs time out (exit 124, the original ROM too). Run one shard, and not beside the emulator.
- references/graphics.md (Survey): for a game whose whole script is drawn, have the survey reviewers transcribe as they go (`docs/graphics-survey-brief.md`): 83 sheets of 1536 px, 10 per reviewer, took each about 15 minutes.
- references/emulator-qa.md (Debug tool, NDS): under DeSmuME's JIT some exec hooks never fire (the whole start of a function here) while `--debugger` shows them all. Hook a few addresses with and without `--debugger` first; the file-open routine with a check on r14 was a good stand-in.
- references/emulator-qa.md (Debug tool, NDS): setting a register from an exec hook in the middle of a JIT block has no effect (it works at the start of one, such as right after a call returns).
- references/emulator-qa.md (Debug tool, NDS): `--script` makes desmume-headless draw every frame, about 4x slower than a plain run. Have the warp call `L.stop()` a fixed time after SCENE_OK; that cut a 145-scene regen's frames by more than half.
- references/emulator-qa.md (Debug tool, NDS): a warp straight to a screen can swap the two displays, because games set the display order (0x04000304 bit 15) in only some screens. Pass through the screen the game normally comes from.
- references/emulator-qa.md (Debug tool, NDS): wireless screens crash unless the game's own host lobby has started the wireless library. Warp to the lobby first, then fake the connected state in RAM.

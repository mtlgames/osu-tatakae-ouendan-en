# Skill gotchas

One line each: the skill reference file it belongs in, then the fact.

- references/setup.md: `emu.py --selfcheck` shoots its final frame 240 frames after the press, so a title that fades to a black load after a touch always fails it. Press during the logos instead (Ouendan: `--mash-key t128,96 --frames 200`).
- references/setup.md: the GUI keyboard check can't be done unattended on Windows: a process started from a background shell doesn't get window focus, and forcing it would steal the user's.
- references/pipeline.md (Identity): `ndsrom.py` on this dump is not byte-identical (6 differing 4 KiB blocks: 0x0, 0x56000, 0x7d000, 0xa4000, 0xba000, 0x3ff4000). Not looked into yet.

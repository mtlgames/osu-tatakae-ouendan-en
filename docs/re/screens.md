# Screens, game state, save and movie player

All addresses: decompressed ARM9 (`work/unpacked/arm9_dec.bin`, base 0x02000000, ARM code, no overlays). Verified by
`tools/debug/check.py`, which warps to these screens, unless marked (guess).

## Screen manager
The main loop is at 0x02026D60. At **0x02026DA4** r0 = what the live screen's update returned, r5 = the manager
(0x0208ED5C). Manager +0xC = live screen object, +0x10 = previous number. Screen object: +8 number, +0xC frame counter,
+0x34 button list, +0x44 movie list; vtable +4 destroy, +8 load, +0xC init, +0x10 update, +0x14 exit, +0x18 pause.

Update return codes: 0 = stay, `0xE0010000 | number` = go to that screen, 0xE002xxxx push, 0xE003xxxx pop. The debug warp
writes a "go" code into r0, so the game does its own teardown and loading. The screen factory is 0x02025250:

| Number | Screen | Number | Screen |
|---|---|---|---|
| 1 | logos | 0x80 | wireless menu |
| 2 | black, purpose unknown | 0x81 | host or join |
| 3 | title | 0x83 | host lobby |
| 4 | main menu | 0x84 | "starting" (then 0x87) |
| 5 | options | 0x85, 0x86 | please wait, waiting for the others |
| 6 | difficulty | 0x87 | versus play, only through 0x84 |
| 7 | stage map; song list in wireless play | 0x88 | lobby panel (guess) |
| 8 | attract demo, returns by itself | 0x89 | wireless results |
| 9 | erase-save prompt | 0x8A, 0x8B | connection lost, no host found |
| 0xA, 0xB, 0xC | settings, records, rank title | 0x8C | start message (guess) |
| 0x100 | play | 0xC0 | Download Play, sending |
| 0x101 | tutorial (reports 0x100 once loaded) | 0xC2 | Download Play boot (guess) |
| 0x102, 0x103, 0x104 | intro, stage clear, game over | 0xC3 | Download Play connection lost |
| 0x105, 0x106, 0x107 | results, rank-up, new area | 0xC4 | Download Play tutorial |
| 0x200, 0x201 | ending, staff roll | | |

- **Which screen is on top** (bit 15 of 0x04000304) is only set by some screens and inherited by the rest. The story,
  play and result screens expect the stage map before them, the menus expect the main menu. Entered from elsewhere, the
  two displays are swapped. `path` in `warp.lua` handles it.
- The logos can't be left for most screens (the game hangs); the title can, after about 30 frames.
- Wireless screens need the wireless library running, which the host lobby (0x83) starts. After that, link object
  *(0x0209667C) +0x7C = 4 (host) and +0xC0 = 0xF (four connected) are enough to show every one of them. Only 0x85 takes
  its mode from the host's broadcast (0x0203EC04), so the warp always shows it with the versus heading; `link_join_coop`
  shows the co-op one.

## Game state: g = *(0x0208F58C) = 0x0208ED70
| Offset | Meaning |
|---|---|
| +0 | difficulty: 0 easy (`e`), 1 normal (`n`), 2 hard (`h`), 3 extra (`x`), 4 tutorial |
| +4 | stage, 0-14 |
| +8 | area ("block") of the map, 0-6 |
| +0xA4 | 0 alone, 1 co-op, 2 versus |
| +0xA8 | the player's block; wireless: +0x128 + team * 0x34. In it: +4 shown life, +8 life (both <= 0x1000 = game over), +0x1A counts of 300, 100, 50, miss (u16 each), +0x2C score |
| +0x110 | full life |
| +0x124 | four player slots (0xFF empty): two of team A, two of team B |
| +0x194 | per player, 0x18 bytes: present, ..., name in UTF-16 at +4 |
| +0x1F4 | leftover debug flag: draws `DBG:%d KIAI:%4d` during play (guess, not tried) |

**Playing by itself** (verified: stages 8 and 9 played from the intro to their results): 0x0202F340 (note, result, ..)
scores a note, result 0-3 = 300, 100, 50, miss. Its three callers have the result at 0x0202E004 (u16 in the note at +0x46,
beats), 0x0203033C (r7, slides) and 0x020399C8 (r6, spinners); `warp.lua` HIT changes it there. A spinner is only won by
turning it (SPIN circles the pen). That brings up the hit marks, combo counter, 達成, 押忍！ and the results' graph with its
thumbnails, which no warp shows. Stage 15 has a break before its last part (movie `s15/ED_01_a`, `ED_01_b`, frame 12060 of a
warp to `play_s15`): with the pen kept down by SPIN it stands still there for good, in the original too (verified; short taps
from frame 11700 of the scene on didn't help after SPIN); without SPIN it goes on. So play stage 15 with HIT and GOD only.

Difficulty picks the squad and with it other pictures: at extra the cheerleaders' `3d/map/fudewaku2`, `rnk` and hall
pictures; `3d/cbf2N` = the costume crest of difficulty N.

Result ranks come from the counts (0x0203456C). Areas open by clears at the difficulty (table 0x02089774).

## Save
In RAM: S = *(0x02090160) = 0x0208EF70, 0x268 bytes. +0 "everything unlocked" debug flag, +4 times the story was
finished (1 on a fresh save, at most 3), +0xC combo side, +0xE backlight, +0x10: 15 stages x 5 difficulties x {rank s32:
0-4 = S to D, 0x7FFFFFFF unplayed; score s32: -1 unplayed}.
Rank title: total of all scores against 11 thresholds at 0x020862F4 (400,000 up to 60,000,000).
Extra needs all 15 stages cleared on hard (guess for the exact rule). With all 60 cleared, staff roll 1 plays, else 0.

On the 8 KB chip: 0x00 `--BKUPDEV HDR--`, 0x10 S, 0x278 CRC-16 (polynomial 0xA001, start 0), the rest 0xFF, and from
0x1D96 a second copy of S and its CRC. `tools/debug/save.py` builds a fresh save byte-identical to the one the game writes,
and the game loads its edited ones.

## Movie player
- `.oml` list: u32 number of names at +12, names of 32 bytes from +16 (a trailing `!` stands for the difficulty letter),
  then the timeline. Opened by 0x020461D8. `.omv` shot: length in frames (60 a second) at +4. Opened by 0x0202CC84, r1 = name.
- File lookup ignores case: two lists ask for `s02/14BD_1`, the file is `s02/14bd_1`.
- **1520 shots, 367,583 frames** (1 h 42 min), 173 lists. `tools/movies.py --list` gives length and users of each.
- The viewer (`tools/debug/view.py`) opens stage 1's intro and swaps the first shot's name for the wanted one. A shot
  that uses one screen leaves the other as it was, so ignore the second screen in viewer pictures.
- The list's timeline (object +0x44, 16 bytes a shot, start frame first) goes on while the viewer shows a shot: stage 1's
  second shot would take over at frame 1,710 (`misc/end/endroll`, `s00/HT1_01`, `HT2_01`, `KI_01` are longer), so the
  viewer moves that start out of reach.
- Three shots name picture files that are not on the cartridge. `s02/ct06_1` and `test` are in no list and crash the game.
  `m04/KNA_05_GDa` (versus) loads only while `m04/KNA_05_BDb` is loaded too, as in its list; the viewer does the same.
  A new build must keep both in the list, in that order.
- About 80 shots are in no list and no known path string (`tools/movies.py`, "in no list", without `preview/`, `rnk/`,
  `misc/`): mostly `s08/OP_0*`, `s15/SP_04*`, `s04/ED_11_*`, `s11/PLA_01_*`. Probably never shown (guess).

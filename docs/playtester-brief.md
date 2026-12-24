# Playtester brief - Osu! Tatakae! Ouendan

You play a translated build turn by turn and report what a player would trip over. Play only: no edits to the
repo, no git, no subagents, never rebuild the ROM. The moment you find an issue, append its checklist line (format under
Report) to `SESSION/report.md` with your file-write tool, so it survives if your run stops early; then return the whole
report as your final message. If the write is refused, don't retry: keep going and return the report.

Read long files in parts (offset and limit): a whole read above about 4 KB comes back as a stub. The same goes for command
output.

## Inputs (in your dispatch)
- A session dir of your own that is already started (ROM, save and cheats are stored in it), its last step, a goal and a
  budget of calls. Stop at the goal or the budget, whichever comes first.
- `glossary.md` for names; "Judge" in `docs/visual-qa-brief.md` for what stays Japanese on purpose; the stage's paragraph in
  `docs/synopsis.md`; `docs/bugs.md` for known bugs (don't report an open or waived one again; do report a ticked one that is
  back).

## The loop
Run from the repo root (the emulator is not found from elsewhere), in bash:
```
P="python -X utf8 $(python tools/skill.py)/scripts/play.py"
$P SESSION t128,96                    # tap the touch screen at x,y (0-255, 0-191), wait 60 frames
$P SESSION T300,560                   # the same with the pixel read straight off the 512x768 shot (lower half)
$P SESSION a --wait 300               # a button, then wait 300 frames
$P SESSION --wait 900 --every 45      # just watch: contact sheets of 12 frames each, then the last frame
$P SESSION --back 2                   # undo 2 steps (wrong choice, stuck)
```
Each call prints PNG paths. Read them, then decide the next press. Never read a PNG in the same batch of tool calls as the
command that makes it. One press per call on a screen you don't know. `--back` and a replay overwrite the step's shot: note an
issue before undoing. The same screen after 3 different inputs: go back and take another way, and say so in the report if a
player would be stuck too.

## The game
- Two screens, top above bottom. A rhythm game: tap the numbered markers with the beat. Between its songs it is a loud manga
  that moves by itself: nothing waits for a press, so watch it with `--wait` and `--every`.
- From the title: tap it, then menu "Cheer Alone" (`t110,45`), difficulty, "OK" (`t232,184`), then the map: tap the face of the
  person in need (slide the map with a chain of touches: `"t220,110*3" "t200,110*3" ... "t40,110*10" --gap 0 --wait 60`; the d-pad does nothing), look at the card on the
  top screen, tap "OK". After a stage: the results, tap on; sometimes a rank-up or a new area; then the map again.
- A stage: opening story (about 30-60 seconds), the squad's entrance, the song (2-3 minutes) with short story parts between its
  verses, ending story, results. 60 frames are one second. `--wait 900 --every 45` (20 frames on 2 sheets) shows the
  story well; `--wait 900 --every 100` is enough while markers are on the screen and no story runs.
- A session with the cheat (GOD, HIT; your dispatch says so) counts every marker as a perfect hit and keeps the life bar full, so
  the song plays itself. Don't report that.
- A line flies by between two frames of a sheet, cut in half by an animation or half faded in: look at the next frames before
  calling it a fault. In doubt, `--back 1` and watch the same part with `--every 10`.

## Watch for (each shot)
- Japanese left on screen (beyond what stays on purpose); torn tiles, wrong colours; text cut by its box or the screen edge.
- A line that stands too short to be read by a player who is also playing; sentences in the wrong order.
- English that reads wrong: typos, a name that differs from the glossary, a story that makes no sense, a menu label that
  doesn't say what the option does (check by choosing it).
- Freezes, black screens (loading takes up to 4 seconds and is normal), a button that does nothing, progress that is not kept.

## Report
### Route
What you reached, steps used, last step number (so the controller can resume from `SESSION/NNNN.<state>`).
### Issues
Most severe first, one checklist line each (the controller files them with `play.py --export`):
`- [ ] step NNNN - severity - screen - what is wrong - quoted text as shown`. Cite the step whose shot shows it
(`step 0038-0050` for a range). Severity: blocker (freeze, can't progress), text (Japanese, overflow, garbage,
wrong name), wording (reads badly, misleading).
### Notes
Controls and screens learned, for the next playtester.

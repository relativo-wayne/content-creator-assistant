---
name: voiceover-insert
description: After the user records voiceover takes (ElevenLabs or their own mic) and adds them to the media panel of the CapCut AI-edit copy, puts each take on the timeline at its script line, lowers the footage under it (8% default), captions the voiceover and sets every take to the user's loudness. Use from the app's Insert voiceover button, or when the user says "insert the voiceover", "put the VO on the timeline", "ilagay mo na yung voiceover", "match the voiceover volumes". Runs after the voiceover skill (the script) and the capcut skill (the edit).
---

# Insert the voiceover

`V="${CLAUDE_SKILL_DIR}/scripts/vo_insert.py"`, `C="${CLAUDE_PLUGIN_ROOT}/skills/capcut/scripts/capcut.py"`,
`T="${CLAUDE_PLUGIN_ROOT}/skills/cut/scripts/transcribe.py"`, `J="${CLAUDE_PLUGIN_ROOT}/lib/cca/jobs.py"`,
`X="${CLAUDE_PLUGIN_ROOT}/skills/cut/scripts/cut.py"`. Every command and flag this needs is written below: no
`--help`, no reading a script's source.
Run each with `py` (Windows) and its full quoted path, one command per call. From the app's page there is no
question box: when you need the user, say it in your reply, run `py "$J" wait <job> "<what you need>"` and end
your turn.

## 1. The copy, the takes, the script

- **Copy:** `edits/<name>/copy.txt` names the AI-edit copy this edit wrote. Write only into it.
- **Takes:** `py "$C" media "<copy>"` lists its media. The takes are the audio files not yet on the timeline
  (often `ElevenLabs_*.mp3` from Downloads), in recording order (their time stamps), which is normally script order.
  None there: ask the user to add them to the copy's media panel in CapCut and save.
- **Script:** `edits/<name>/vo/script.md`: each voiceover line, its time and its MUTE ranges.

## 2. Match each take to its line

- Transcribe every take in one run: `py "$T" batch "edits/<name>/vo" "<take 1>" "<take 2>" ... --all` (free,
  local, the model loads once). Each take gets `vo/<stem>.json` (its words: the placement's `"words"`) and
  `vo/<stem>.txt` (its phrases, "m:ss.s text" a line): read the `.txt` files to match, not the JSON.
- Match by the words recorded, not only the order: a take can differ from the script (another hook, reworded).
- `at` is the start of the line's gap. Find it on the cut's clock with `py "$X" words "edits/<name>" <a-b>
  [--find "<first words of the line>"]` (a phrase a line, each word's start), not by searching `words.json`.
- Measure every take in one call: `py "$V" measure "<take 1>" "<take 2>" ...` (length, LUFS, peak, the volume to
  the house level).
- A take longer than its gap starts earlier so it ends with the gap or the video, never past the end; say which
  on-camera line is now lowered under it.
- A MUTE range longer than its take: `duck_until` (or `duck_from`) lowers the whole range.
- A clip mostly lowered: when its leftover sound would be a cut-off half sentence, lower it to the clip's end.

## 3. Plan

Write `edits/<name>/vo-placements.json`: `[{"file", "at", "words": "edits/<name>/vo/<stem>.json", "duck_until"?,
"duck_from"?}]`, and `edits/<name>/vo-fixes.json` for words the transcriber got wrong (`{"Takaw": "Takao"}`,
`""` drops a word). Then `py "$V" plan "edits/<name>" "edits/<name>/vo-placements.json" --fixes
"edits/<name>/vo-fixes.json"`. It cuts the footage exactly at each take, lowers it to 8% under the takes (`--duck
0.05`-`0.10` when the user asks), swaps lowered on-camera captions for the voiceover's own, writes each take as its
own movable clip into `capcut.json`, and sets every take to the user's loudness (about -22.7 LUFS, peaks at most
-1.8 dB). It starts from the `*.before-vo.json` backups every time, so it is safe to run again.

## 4. Write

1. **Hand edits.** `write` rebuilds the AI layers from the plan, so a change the user made by hand in the copy
   (a trim, a moved card) is lost. Compare the copy's `draft_content.json` (track and segment counts, length) with
   `written.json` and what the last write printed. If they differ beyond volumes, say what would be lost and wait
   for a yes. If only volumes changed, use step 5 instead.
2. **CapCut closed.** `write` refuses while it runs: ask the user to close it (and its tray icon) and wait.
3. `py "$C" write "<copy>" "edits/<name>"`: it must print `ai-voiceover N` (one clip per take) and `check ok`.
4. **Verify:** each take starts at its `at`, the main track's volumes are only the duck level and 1.0, the length
   is unchanged.
5. `py "$J" stage <job> voiceover done`.

## 5. Volumes changed by hand

When the user raised some takes by ear and asks to "do the rest like these": read the volumes they set, measure
those takes, and take their average loudness (LUFS + 20·log10(volume)) as the target and their highest peak as
the cap. Set only the untouched takes: update `"volume"` in `vo-placements.json`, then, CapCut closed,
`py "$V" volumes "<CapCut drafts folder>/<copy>" "edits/<name>/vo-placements.json"` (changes only those volumes),
and copy the volumes into `capcut.json` so a later write keeps them. When their levels differ from
`TARGET_LUFS`/`PEAK_CAP` in `vo_insert.py`, update those numbers.

## 6. Tell the user

Where each take sits (time and first words), how much footage is lowered and to what level, any lowering longer
than its take and why, any on-camera line now under a take, each take's volume, and what to listen to (a quieter
take, one near the limit). The way back: `*.before-vo.json` and `draft_content.before-*.json`. From the app's
page, post each thing to listen to or fix by hand with `jobs.py check <job> "<what, at what time>"` too: the page
lists them under Progress until the user ticks them.

## Rules

- Never write the original project or a copy this edit did not make.
- Never write while CapCut is open.
- Never raise footage that was not lowered, and never change the music or sounds.
- Never move a take onto a KEEP line without saying so.

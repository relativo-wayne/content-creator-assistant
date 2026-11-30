---
name: capcut
description: Edits a video inside the user's own CapCut desktop project instead of rendering an MP4. Transcribes the take already in the project, cuts retakes and pauses, puts the hook first, then writes the cut, CapCut captions, a headline, point pop-ups, a CTA, b-roll from the project's media and the b-roll folder, animations, music and sounds onto the project's timeline, every one an editable CapCut layer, into a copy of the project. One question up front, one plan to approve, CapCut closed while it writes. Use when the user says "edit my CapCut project", "edit it in CapCut", "edit via CapCut", "do the edit in CapCut", "finish in CapCut" or "write it into CapCut". Not for a CapCut version that encrypts its projects (doctor says so).
compatibility: CapCut desktop with readable (plain JSON) projects, tested on 9.6 on Windows; macOS paths untested. ffmpeg/ffprobe on PATH. Runs from the Content Creator Assistant plugin folder.
---

# CapCut

Paths: `${CLAUDE_SKILL_DIR}` means the folder containing this SKILL.md, and `${CLAUDE_PLUGIN_ROOT}` the plugin folder two levels above it.

Every question goes in the question box: the AskUserQuestion tool (2-4 options, recommended first).
`C="${CLAUDE_SKILL_DIR}/scripts/capcut.py"`. Run scripts with `python3` on Mac and Linux, `py` on Windows.
The edit folder is `edits/<name>/` in the app's data folder (`~/.content-creator-assistant`), `<name>` a slug of the project's name.

CapCut keeps each project as plain JSON in its drafts folder. `capcut.py` writes a copy of the project
(`<project> - AI edit`) and never the original. CapCut saves over a project when it closes, so it must be closed
during every write: say so before each write, and `write` refuses while it runs.

## From the app's page

TODO phase 2: the Projects page's "Edit in CapCut" button, the job queue, the steps card and the chat feed
(`lib/cca/chatfeed.py`) are built in phase 2, which rewrites this section. What carries over: the job names the
project, the edit folder, the b-roll sources, the user's notes and these choices, which answer step 1:
`"media": "all"` (no take: do "Every video in the project" in place of step 2), `"voiceover": true` (do
"Voiceover first"), `"add"` (the "What to add" ticks: `cut`, `popups` = headline, pop-ups and CTA, `broll`,
`motion` = animations and music; do only what is listed, never ask them) and `"go": true` ("Write without asking":
step 4 shows the plan but asks nothing; only stop when something blocks the write, such as CapCut being open).
Write your messages for that page: short, plain, one line on what you are doing.

## Voiceover first (the fast path)

The user recorded (and maybe trimmed) their voiceover in CapCut before the job. It is the spine: it sets the length,
and every shot, card and caption lands on its words. Nothing to ask about timing, no estimate of a reading pace.

1. `python3 "$C" voiceover "<project>" edits/<name> [--script edits/<name>/script.md]` bounces the recorded pieces,
   on the timeline's own clock, to `vo/voiceover.wav` and writes `words.json` from it (the cue words, on that clock).
   It prints the length to fill. Run it on the project the user recorded in (an earlier AI edit copy if they
   recorded there: `media` shows `record` rows).
2. Footage: with `"media": "all"`, `footage` and the scouts as in "Every video in the project", but brief the scouts
   with the voiceover's lines; never transcribe the clips (their sound is muted).
3. Write `decisions.json` yourself, one range per beat, back to back to the voiceover's length: each beat shows what
   the line says (the item, the place, the train), cut on the word that starts it. A clip shorter than its beat
   gets a second clip; check lengths in `footage.json` before planning. No `assemble`.
4. `capcut.json` with `"voiceover": true`. The house style (below) already sets the font, sizes, colours, volumes and
   card length, so leave those keys out. A list of costs or items: one `broll` card per item (the user's photo or a
   still from the footage, as a short clip) with no `end`, and a `popups` entry `"role": "label"` with the name and
   price held until the next item; `"sounds": {"overlay": <money sound>}`. Totals and numbers: plain pop-ups; advice
   lines: captions only when the user asks for written ones (see Captions below). `"music": true` puts their usual
   music under it.
5. Plan table, one approval (none with `"go": true`), then `copy` and `write` into a fresh copy (never the copy
   holding their recording).

## The house style (learn)

`capcut-style.json` in the app's data folder holds what the user changed by hand last time: the font (a CapCut library
font while it is cached), each text role's look (`headline`, `popup`, `label`, `cta`, `captions` with lowercase,
punctuation, italic and gaps: only where no card is up), `volumes` (footage under a voiceover, the voiceover, sounds),
`music`, `cta_sound`, `overlay_sound` (the sound on every photo, clip or animation entrance: "Cut the wind Hew
somewhat lower", never the pop) and `card_hold`. Every write starts from it; the plan's own keys win, so leave
`sounds.overlay` out unless the beat needs its own sound (a money sound on a price).

## Captions, sizes and sounds (the user's rules)

- **Captions on a 9:16 edit:** leave `captions` out of `capcut.json`. The user makes them in CapCut: Text > Auto
  captions, Spoken language **Filipino**, Generate. Say so at the hand-over. Write them only when the user asks for
  them in this edit; then they come out bigger (house `captions_tall`, size 7). A 16:9 edit keeps written captions
  (`"captions": true`) at the house `captions` size, as before.
- **9:16 safe zone:** photos, b-roll clips and animations never run edge to edge on a vertical edit. `write` keeps
  each one at most 80% of the frame wide, centred, clear of the top bar, the right-hand buttons and the bottom caption
  area (`SAFE_W`, `SAFE_Y` in `capcut.py`). Plan them at `scale` 0.8 or less; only a shot meant to replace the whole
  frame takes `"full": true`.
- **9:16 pop-ups and animations:** the house `popup_tall` (scale 2.1, y 0.55) and `motion_tall` (y 0.24) win on a
  vertical edit; leave `scale` and `y` out of pop-ups and `motion` so they apply. An animation brief adds: the
  content fills the card and stays centred at every moment, no empty area waiting for a later line.
- **9:16 text size:** the headline, pop-ups and CTA start at the user's own sizes (house `headline_tall` 0.296,
  `popup_tall` 2.1, `cta_tall` 1.75: hook and CTA read big, never small), and `write` shrinks any card whose longest
  line would span more than 72% of the frame width (`text_width`, `FIT_W`), so it stays in the safe zone. Keep
  lines short (about 18 characters) so nothing has to shrink much.
- **Entrance sound:** every photo or animation lands with "Cut the wind Hew somewhat lower" (house `overlay_sound`).
After a hand-off, when the user says they retouched the copy ("look at my changes", "learn from my edit", "I fixed
it in CapCut"): `python3 "$C" learn "<copy>" edits/<name>`. Tell them in plain words what it learned, and turn
each `removed` and `added by hand` line (and anything else no setting covers) into a taste rule (TODO phase 3:
the taste rules and recipes are rewritten there; until then list them for the user).

## Every video in the project (no take)

The footage is every video in the project's media panel (a trip, a day, an event), not one talking take. You decide the
order and the cut; the user's `instructions=` (story, places, length, where their voiceover goes) lead every choice.

1. `python3 "$C" footage "<project>" edits/<name>` writes `footage.json`: every clip still on disk, oldest shot first.
   The shot order is the story's spine; change it only where the instructions or a stronger hook ask.
2. In the background, transcribe each clip to `edits/<name>/transcripts/<clip stem>.json` (TODO phase 2: the
   transcriber is rewritten there; free and local, cached, one clip at a time), and `python3 "$C" sheets edits/<name>/footage <every clip> --step 3`.
3. Split the clips into batches of about 15 in shot order and launch one footage scout agent per batch (TODO
   phase 2: the scouts are rewritten there) in ONE message, with `SHEETS` = `edits/<name>/footage`, its `CLIPS`,
   `TRANSCRIPTS` = `edits/<name>/transcripts` and `BRIEF` = the instructions. Never Read a sheet yourself.
4. From their JSON, write `edits/<name>/selects.json`: `[{"file", "from", "to"}]` in story order. Fit the length the user
   gave (no length: about 60 s for 9:16, 2-3 min for 16:9). Keep every score-3 moment that fits, a beat for each place
   or step the instructions name, moments of 1.5-4 s (a sentence someone says may run longer), and the clip's sound.
   Where the user will add a voiceover, keep 4-8 s of quiet, steady shots and note them in the plan. Hook: the most
   striking moment first (a reveal, a line to camera, the destination), then back to the start of the day.
5. `python3 "$C" assemble edits/<name>` writes `decisions.json` and `words.json` (only the speech inside the picks,
   moved onto the cut's clock). No `paper-edit.md`: step 4's plan table lists every moment (time, clip, what it shows).
6. In `capcut.json` leave out `main` (each range names its clip) and set `"aspect"` to the job's aspect. Captions only
   when `words.json` has words. Place cards suit a trip: pop-ups with `"at"` (cut seconds) in place of `"word"`, one
   as each new place starts. B-roll is usually not needed: the footage is the picture.

`capcut.py write` then builds the main track from `decisions.json`, clip after clip, each with its own sound.

## 0. Look (one call)

```bash
python3 "$C" doctor && python3 "$C" projects && python3 "$C" sounds
```

`doctor` fails on an encrypted CapCut: tell the user this CapCut version cannot be written and stop. Then
`python3 "$C" media "<project>"` for the project the user named (the newest if they named none).

## 1. One question, everything at once

Ask in ONE AskUserQuestion call, skipping what the user already said:

- **Project** (when not named): the 3 newest from `projects`.
- **What to add** (multiSelect): Cut, Captions and pop-ups, B-roll, Animations, Music.
- **B-roll from** (with B-roll): the project's other media (`media` lists it) and the b-roll folder from Settings
  (Recommended, both), or a folder they name.

Never ask for music: pick it from `sounds` by the video's mood (playful lo-fi, laid-back chill hop, a calm piano
for a serious or reflective one) at 0.11. Read the recipe's taste rules once and follow them (TODO phase 3: the
recipes and taste rules are rewritten there).

## 2. Cut (paper only, nothing renders)

TODO phase 2: the cut scripts (transcription, retake and pause finding, timeline building, script matching) are
rewritten there. What the step does: the main take is the project's video `media` names (the longest, or the one
the user named). Transcribe it, find retakes and pauses, and build `decisions.json`, `words.json` and
`paper-edit.md` with the recipe's pause target and a noise floor of -35 dB (the user's room hum hides pauses from a
derived silence level). Then list the gaps over 0.3 s between words in `words.json`: each one left must be a
sentence end or a number the transcript timed short (4.5%, 200+); any other is dead air, so raise the floor and
build again. CapCut is the review: nothing renders. The hook: keep the opening when it already asks or promises;
else move the strongest early line first.

## 3. B-roll (an agent reads the pictures, never the main session)

```bash
python3 "$C" sheets edits/<name>/broll "<each b-roll file or folder>"
```

Then launch the b-roll scout agent (TODO phase 2: rewritten there) with `SHEETS` =
`edits/<name>/broll` and `LINES` = `edits/<name>/paper-edit.md`. Never Read a sheet yourself: ten sheets in
the main session are re-read on every later step. Use its picks as given. A pick with `known_person: true`
never goes on a line that criticises someone (a red flag, an excuse, a mistake).

## 4. One plan, one approval

Show one table in cut time: the cut (before -> after length, what was cut and why), the hook, every text card
with its words, every b-roll pick with its line, each motion beat with what it will show, the music and sounds.
Motion beats: the 2-4 lines that explain something with no shot to show it (a contrast, a list, an escalation),
never the hook or the CTA. Pop-up and headline wording states the idea, not the exact words.
Ask once: write this? Nothing is built before the yes. With `"go": true` in the job, do not ask: show the
table and carry on to step 5.

## 5. Build and write

On the yes:

1. `python3 "$C" copy "<project>"` once (skip when `<project> - AI edit` exists from this video; it prints the name).
2. Write `edits/<name>/capcut.json` from the plan: `references/plan.md` (keys, cue words, framing math).
3. Animations: TODO phase 3 (the animation step and its builder agent are rewritten there). Until then the plan
   has no animation beats.
4. When every clip is back (or with no animations): the user closes CapCut, then
   `python3 "$C" write "<project> - AI edit" edits/<name>`. It ends with `check`; a PROBLEM line means fix
   `capcut.json` and write again.

## 6. Hand over

Tell the user to open `<project> - AI edit` in CapCut: what is on each track, what to look at (b-roll framing,
any first-time sound), and that every layer is editable there. On a 9:16 edit with speech and no written captions,
remind them: Text > Auto captions > Filipino > Generate. A change: edit `capcut.json`, CapCut closed, write
again (it rebuilds the whole timeline, never stacks). The original project and `draft_content.before-ai.json`
are the way back.

**Changes after the hand-over keep the page's card current.** TODO phase 2: the job page's steps card is built
there; every change asked after the hand-over posts its steps in the user's words ("Reading your changes in
CapCut", "Writing into <project> - AI edit", "Waiting for you: close CapCut") and ends with the hand-over again.

Then offer the voiceover package in one line, as the turn's next-step question (buttons "Yes, write it" / "Not now"):
the `capcut-voiceover` skill writes the hooks, the viral opener, a MUTE/KEEP voiceover script and the YouTube,
Facebook and TikTok captions for this edit. Skip the offer when the edit was "Voiceover first" (already recorded).
On a yes, run the `capcut-voiceover` skill once the user has finished their own changes in CapCut and saved.

## Rules

- Never write the original project, never write with CapCut open, never read b-roll sheets in the main session.
- One question before the cut, one approval before the build. Answer agent reports in a line.
- A CapCut update can change the project format: `doctor` first on every run.
- Every media path in the project is absolute: CapCut shows a relative one as a red (offline) clip. `sound_material`
  skips a saved sound whose path is relative or gone and `check` blocks any relative path. A clip the user reports
  red: list the project's audio and video materials with their paths, swap the sound in `capcut.json`, write again.
- Still images (screenshots, photos) go in as short clips: `capcut.py` probes them as video and stops on a PNG.
  `ffmpeg -loop 1 -i <png> -t 4 -r 30 -vf "scale=1080:-2:flags=lanczos,format=yuv420p" -c:v libx264 -crf 18
  edits/<name>/stills/<id>.mp4`, then point the `broll` item at that mp4. Hand the PNGs to the scout directly (no `sheets`).
- Captions are CapCut's caption type (its Captions panel restyles them). No emoji in cards or clips.
- One video per session: a long session re-reads everything on every step.

## Files

- `scripts/capcut.py`: doctor, projects, media, sounds, copy, sheets, footage, assemble, voiceover, write, learn, check, demo.
- `scripts/templates.json`: CapCut's clip, caption, text and audio shapes (from a 9.6 project, no user paths).
- `references/plan.md`: `capcut.json`, cue words and framing.

---
name: capcut
description: Edits a video inside the user's own CapCut desktop project instead of rendering an MP4. Transcribes the take already in the project, cuts retakes and pauses, puts the hook first, then writes the cut, CapCut captions, a headline, point pop-ups, a CTA, b-roll from the project's media and the b-roll folder, animations, music and sounds onto the project's timeline, every one an editable CapCut layer, into a copy of the project. One question up front, one plan to approve, CapCut closed while it writes. Use when the user says "edit my CapCut project", "edit it in CapCut", "edit via CapCut", "do the edit in CapCut", "finish in CapCut" or "write it into CapCut". Not for a CapCut version that encrypts its projects (doctor says so).
compatibility: CapCut desktop with readable (plain JSON) projects, tested on 9.6 and 9.9 on Windows; macOS paths untested. ffmpeg/ffprobe on PATH. Runs from the Content Creator Assistant plugin folder.
---

# CapCut

Paths: `${CLAUDE_SKILL_DIR}` means the folder containing this SKILL.md, and `${CLAUDE_PLUGIN_ROOT}` the plugin folder two levels above it.

Outside the app, every question goes in the question box: the AskUserQuestion tool (2-4 options, recommended
first). From the app's page there is no question box (see below).
`C="${CLAUDE_SKILL_DIR}/scripts/capcut.py"`. Run scripts with `python3` on Mac and Linux, `py` on Windows.
The edit folder is `edits/<name>/` in the app's data folder (`~/.content-creator-assistant`), `<name>` a slug of the project's name.

CapCut keeps each project as plain JSON in its drafts folder. `capcut.py` writes a copy of the project
(`<project> - AI edit`) and never the original. CapCut saves over a project when it closes, so it must be closed
during every write: say so before each write, and `write` refuses while it runs.

## From the app's page

A job from the page's **Edit in CapCut** button arrives as a first message naming the job file
(`~/.content-creator-assistant/jobs/<id>.json`) and the edit folder. Read the job file first. It answers step 1, so
never ask it again:

- `project`, `recipe`, `notes` (the user's own words: they lead every choice), `script` (true: `script.md` is in
  the edit folder), `catalog` (set: the user's clip catalog is `catalog.csv` in the edit folder, one row per clip with
  where, what, best moments and notes; the scout prompts already carry each clip's row, so Read it yourself only
  for the story: the places and their order, the people, the moments the user flagged as hooks or transitions). When the project was made by "Pick from my video library", the project's media is only the clips Sonnet
  picked from the user's library for this video, and each catalog row ends with `Why picked` (what it shows, which part
  of the video it serves): read those reasons for the story's order and the hook, as the user's own notes.
- `choices.media`: `"take"` (one talking take: steps 2-6) or `"all"` (no take: "Every video in the project" in
  place of step 2). `choices.aspect`: `"9:16"` or `"16:9"`.
- `choices.voiceover`: `"recorded"` (do "Voiceover first"), `"after"` (the user records after the edit: keep 4-8 s
  of quiet, steady shots where it goes and say where in the hand-over) or `"none"`.
- `choices.add`: the "What to add" ticks: `cut`, `zooms` (zoom cuts: `"zooms": true` in the plan, plus `punches`
  when the style's zoom is `on: "key_words"`; see references/plan.md), `popups` (headline, pop-ups and CTA), `broll`, `motion`
  (animations: built silent, the entrance sound comes from the house style), `music` (a music bed under the video).
  Do only what is listed: no `music`, no music bed.
- `choices.motion_style` and `choices.effort`: the project's animation style and how hard to build (the motion
  skill). Only with `motion` in `add`.
- `choices.broll_from`: the b-roll sources (the project's other media and/or the b-roll folder).
- `choices.go`: "Write without asking". `true`: step 4 shows the plan in your reply but asks nothing, and you carry
  on to step 5. `false`: show the plan, run `jobs.py wait <id> "Approve the plan"` and end your turn; the user's
  answer comes back as a chat message.

The page has no question box: never use AskUserQuestion. When you need the user (a plan to approve, a missing file,
CapCut open), run `jobs.py wait <id> "<what you need>"` (a few words: "Close CapCut", "Approve the plan"), say it in
your reply and end your turn. Their answer arrives as a chat message, in this same conversation.

**The steps card.** Before each stage, post a step in plain words: `jobs.py step <id> "Transcribing the take"`.
The steps the user should see: Reading the project, Transcribing the take, Cutting retakes and pauses, Picking
b-roll, Writing the plan, Waiting for you: close CapCut (only when it is open), Writing into <project> - AI edit,
Checking the project. When `check` passes: `jobs.py done <id>`, then the hand-over (step 6) in a few lines.

**Still to check in CapCut.** Before `jobs.py done`, post each thing you know is still off in the copy, one line
each with where it is: `jobs.py check <id> "Doubled 'mag-isa lang ako' at 1:12"`, `jobs.py check <id> "Fuji
animation runs past the frame edge at 2:40"`. The page lists them under Progress until the user ticks them, so
"Done" never hides them in the chat. Fix one in a later turn: `jobs.py checked <id> <n>` (`jobs.py show` lists
the numbers). Nothing off: post none.

**CapCut open.** `doctor` prints `running YES` when CapCut is open. Do all the paper work first; just before
`write`, check again, and if it is still open: `jobs.py wait <id> "Close CapCut"`, tell the user, end your turn.

**Chat after the hand-over.** Every message the user types arrives in this conversation. Do what it asks (a
change: edit `capcut.json`, write again, check), posting its steps the same way, and finish with `jobs.py done
<id>` again so the card turns back into "Your edit is in CapCut". A plain question: just answer it.

Everything you write shows in the job page's chat: short, plain, one line on what you are doing.

**Paths and commands.** The job's edit folder (an absolute path in the first message) is `edits/<name>` everywhere
below. Run every script as the first message shows it: `py` and the script's full quoted path, one command per
Bash call, no `cd`, `&&`, pipes or shell variables (only those commands, ffmpeg and ffprobe are allowed on the page).

**Long commands.** `capcut.py footage` and `motion.py build` take minutes: run them with `run_in_background`, say in
one line what is running, and end your turn. You are woken once, when it ends, with its summary. Never read its
output file while it runs. `capcut.py broll` takes a few minutes: run it in the foreground with a 600000 ms timeout.

**Read the short files, not the raw ones.** Every command prints a one-line summary and writes what the plan needs
as a short file: `speech.md` (who says what), `scouts.md` (the moments), `cut.md` (the assembled cut),
`broll-picks.json`, `paper-edit.md`. Never Read `footage.json`, `decisions.json`, `transcripts/*.json`,
`words.raw.json`, a contact sheet or a sheets list, and never search the app's scripts for how a command works:
this skill, `references/plan.md` and the motion skill say it.

**Step 0 from the page:** `doctor` only (the job names the project, so no `projects`), then `sounds`; `media` only
when `choices.media` is `"take"` (with `"all"`, `footage` lists the videos).

## Voiceover first (the fast path)

The user recorded (and maybe trimmed) their voiceover in CapCut before the job. It is the spine: it sets the length,
and every shot, card and caption lands on its words. Nothing to ask about timing, no estimate of a reading pace.

1. `python3 "$C" voiceover "<project>" edits/<name> [--script edits/<name>/script.md]` bounces the recorded pieces,
   on the timeline's own clock, to `vo/voiceover.wav` and writes `words.json` from it (the cue words, on that clock).
   It prints the length to fill. Run it on the project the user recorded in (an earlier AI edit copy if they
   recorded there: `media` shows `record` rows).
2. Footage: with `"media": "all"`, as in "Every video in the project", but `scout-brief.md` holds the voiceover's
   lines (and the user's notes), and `footage` runs with `--no-transcribe` (the clips' sound is muted).
3. Write `decisions.json` yourself, one range per beat, back to back to the voiceover's length: each beat shows what
   the line says (the item, the place, the train), cut on the word that starts it. A clip shorter than its beat
   gets a second clip; check lengths in `footage.json` before planning. No `assemble`.
4. `capcut.json` with `"voiceover": true`. The house style (below) already sets the font, sizes, colours, volumes and
   card length, so leave those keys out. A list of costs or items: one `broll` card per item (the user's photo or a
   still from the footage, as a short clip) with no `end`, and a `popups` entry `"role": "label"` with the name and
   price held until the next item; `"sounds": {"overlay": <money sound>}`. Totals and numbers: plain pop-ups; advice
   lines: captions only when the user asks for written ones (see Captions below). With `music` chosen,
   `"music": true` puts their usual music under it.
5. Plan table, one approval (none with `"go": true`), then `copy` and `write` into a fresh copy (never the copy
   holding their recording).

## The house style (learn)

`capcut-style.json` in the app's data folder holds what the user changed by hand last time: the font (a CapCut library
font while it is cached), each text role's look (`headline`, `popup`, `label`, `cta`, `captions` with lowercase,
punctuation, italic and gaps: only where no card is up), `volumes` (footage under a voiceover, the voiceover, sounds),
`music`, `cta_sound`, `overlay_sound` (the sound on every photo, clip or animation entrance: "Cut the wind Hew
somewhat lower", never the pop) and `card_hold`. The style comes in two layers: `capcut-style.json` is shared by every recipe, and each recipe (`recipes/<id>.json`, the job's recipe; `write` and `learn` find it from the job, or a `"recipe"` key in `capcut.json`) keeps only its own `overrides` on top, so a new recipe starts from the shared style with nothing copied. Within a recipe, each shape keeps its own look: a 9:16 edit takes the `<role>_tall` keys over the shared ones, a 16:9 edit its `<role>_wide` keys, and `learn` saves a retouch only to the shape it was made on (the shared keys came from the user's 16:9 vlog edits). Every write starts from it; the plan's own keys win, so leave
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

## Learn (after the user retouched the copy)

When the user says they retouched the copy ("look at my changes", "learn from my edit", "I fixed it in CapCut", or
the page's Learn from my changes): `python3 "$C" learn "<copy>" edits/<name>`. From the page the app has already
run it and pasted what it printed into the message: never run it again then. It compares the copy with what `write`
put there (`written.json`) and writes each real change as a proposal in `edits/<name>/learn.json`; it saves nothing
to the style. A part the user took out whole (the music, every photo, every animation, every text card) or put in
by hand (music) is already a tick proposal: its line ends `(a tick proposal: no rule needed)`, so write no rule for
it. Every other `removed` and `added by hand` line (and anything else no setting covers, like "removed 2 of 5
photos" when it shows a pattern) becomes a rule proposal: `python3 "${CLAUDE_PLUGIN_ROOT}/lib/cca/recipes.py"
propose edits/<name> rule "<rule in the user's words>"`. Before proposing, read the rules this edit followed (the
files `recipes.py taste <recipe>` lists, once): a new rule that contradicts one of them names it, `--replaces
"<the old rule, word for word>"`, so placing the new one takes the old one out. A rule never turns a part on or off
(that is the tick). Never edit `capcut-style.json`, `taste.md` or a recipe file yourself: the user picks, per
change, on the job page, whether it goes to every video (the shared layer), to some recipes, or nowhere. Tell them in
plain words what you found, then `jobs.py wait <job> "Review what I learned"`. Outside the app, list the proposals
(`recipes.py proposals edits/<name>`) and ask where each goes, then `recipes.py decide edits/<name> <n> all|<recipe ids>|skip`.

**What decides what.** Whether a part is in the edit: the job's ticks (`choices.add`; a new edit starts from the
recipe's ticks). How it looks and sounds: the shared style, the recipe's overrides on top (`write` applies them).
Everything else: the taste rules, the recipe's own after the shared ones (they win on a clash). A taste rule never
adds or drops a part: "background music on" with Music unticked means no music, and with B-roll ticked the edit
has b-roll whatever a rule says. A rule that only says how a part runs ("music the
whole video", "photos 1.5 s") applies when the part is ticked.

The user's hand trims on the main track (a clip lengthened to finish a word) are theirs: before any rewrite, read
the copy's main-track source ranges into `decisions.json` and place `words.json` on that clock, so `write` keeps
them and every pop-up, b-roll item and motion clip follows its word (CapCut ripples the main track only, so after
such a trim everything above it sits early until the copy is written again). Re-time `broll` items by their source
second, not their old cut time.

## Every video in the project (no take)

The footage is every video in the project's media panel (a trip, a day, an event), not one talking take. You decide the
order and the cut; the user's `instructions=` (story, places, length, where their voiceover goes) lead every choice.

1. Write `edits/<name>/scout-brief.md`: the user's instructions (story, places, length, where their voiceover goes),
   in their words. The scouts read it.
2. `python3 "$C" footage "<project>" edits/<name>`, in the background (see Long commands). In one run it writes
   `footage.json` (every clip still on disk, oldest shot first), transcribes every clip with sound (free, local,
   cached; clips that are only wind or crowd are marked noise and left out of captions), writes `speech.md`, makes
   the contact sheets, splits the clips into scout batches of about 15 in shot order and runs one `footage-scout`
   per batch, all at once, into `scouts.json` and `scouts.md`. A batch with no answer: `python3 "$C" scout
   edits/<name>` runs only the missing ones.
3. Read `speech.md` (the story, in the user's words) and `scouts.md` (every usable moment, numbered `m1`, `m2`...,
   with its clip, seconds, score, what it shows and says). With a `catalog.csv`, read it too: its place names, people
   and notes ("strong hook shot", "works as a transition") are the user's own and lead the order and the hook. The shot order is the story's spine; change it only where
   the instructions or a stronger hook ask. Never Read a sheet or a transcript's JSON yourself.
4. Write `edits/<name>/selects.json` in story order, one moment a line: `{"m": 12}`, with `"from"`/`"to"` beside it
   only to change its seconds (`{"file", "from", "to"}` still works for a moment no scout listed). Fit the length the user
   gave (no length: about 60 s for 9:16; for 16:9 the whole day as the user's own vlogs run it, 6-11 min, cutting
   only repeats, dead air and shaky or blurred bits, never down to a short summary). Keep every score-3 moment that fits, a beat for each place
   or step the instructions name, moments of 1.5-4 s (a sentence someone says may run longer), and the clip's sound.
   Where the user will add a voiceover, keep 4-8 s of quiet, steady shots and note them in the plan. Hook: the most
   striking moment first (a reveal, a line to camera, the destination), then back to the start of the day.
5. `python3 "$C" assemble edits/<name>` writes `decisions.json`, `words.json` (only the speech inside the picks,
   moved onto the cut's clock) and `cut.md` (each moment's cut time, length, clip, what it shows and says). A pick
   that runs past its clip's end is moved back inside it, same length, and named in the summary. A pick edge inside a
   word moves to that word's edge, and a restart inside a pick (a phrase said again straight after) loses its first
   try: each is printed (`restart cut`). Only a line said twice on purpose gets `"repeat_ok": true` on its pick.
   Read `cut.md` for the plan table and the animation cue words; no `paper-edit.md`.
6. In `capcut.json` leave out `main` (each range names its clip) and set `"aspect"` to the job's aspect. Captions only
   when `words.json` has words. Place cards suit a trip: pop-ups with `"at"` (cut seconds) in place of `"word"`, one
   as each new place starts. B-roll is usually not needed: the footage is the picture.

`capcut.py write` then builds the main track from `decisions.json`, clip after clip, each with its own sound.

## 0. Look

`python3 "$C" doctor`, then `python3 "$C" projects` and `python3 "$C" sounds` (in a plain chat one call may chain
them with `&&`; from the page, one command per call and no `projects`). `doctor` fails on an encrypted CapCut: tell
the user this CapCut version cannot be written and stop. Then `python3 "$C" media "<project>"` for the project the
user named (the newest if they named none); from the page only for a `"take"` job.

## 1. One question, everything at once (outside the app)

From the page the job file already answers this: skip to the music and taste rules below. Otherwise ask in ONE
AskUserQuestion call, skipping what the user already said:

- **Project** (when not named): the 3 newest from `projects`.
- **What to add** (multiSelect): Cut, Zoom cuts, Captions and pop-ups, B-roll, Animations, Music.
- **B-roll from** (with B-roll): the project's other media (`media` lists it) and the b-roll folder from Settings
  (Recommended, both), or a folder they name.

**Music and taste.** Music only when the user chose it (`music` in the job's `choices.add`; outside the app, Music
in What to add): then never ask which, pick it from `sounds` by the video's mood (playful lo-fi, laid-back chill
hop, a calm piano for a serious or reflective one) at 0.11. Not chosen: no `music` key in `capcut.json`, even
where a taste rule says "background music on" (taste rules say how chosen music runs; they never add it). Read the taste rules once, both layers, in the app's data folder: `taste.md` (every video), then `recipes/<recipe>.taste.md` (this recipe's own; it wins where they differ). Follow every rule that fits this edit: hook sound, pause length (`--max-pause 0.25`), the CTA from the closing question held to the last frame, entrance sounds.

## 2. Cut (paper only, nothing renders)

`X="${CLAUDE_PLUGIN_ROOT}/skills/cut/scripts/cut.py"`. The main take is the project's video `media` names (the
longest, or the one the user named). A `script.md` in the edit folder (from the job, or one the user pasted) is used
to spell names and to show each line's takes.

1. `python3 "$X" prep edits/<name> "<take>"` transcribes the take (local and free, cached: a second run is
   instant) and writes `transcript.txt` (phrases with their word numbers and seconds) and `candidates.md` (said
   again, fillers, talking to self, unfinished phrases, and each script line's takes with the keeper marked).
   Read those two, never `words.raw.json`. prep checks the transcript against the sound: speech Whisper skipped
   (often the opening) or squeezed into one long word (where retakes hide) is heard again, and speech still with
   no words is a `[?]` word. Read `candidates.md`'s "Heard again" section first: a `[?]` before a word or line
   said again is a false start (cut it), and a phrase that turns up twice there is a retake (keep the last). A
   `[?]` alone between sentences may be a breath: leave it. A first run that says "not set up": `python3
   "${CLAUDE_PLUGIN_ROOT}/skills/cut/scripts/transcribe.py" setup` (it says what it downloads), then prep again.
2. Decide the cut and write `edits/<name>/spans.json`:
   `{"remove": [{"from": 12, "to": 20, "why": "retake"}], "hook": {"from": 140, "to": 152}}` (word numbers from
   `transcript.txt`, inclusive; `{"text": "...", "after": <seconds>}` also works). Cut every retake's earlier
   tries (the LAST complete take is the keeper), false starts, talking to self and um/uh; keep soft fillers that
   carry the voice. `hook`: the strongest early line moved first, only when the opening does not already ask or
   promise something.
3. `python3 "$X" build edits/<name> "<take>" --floor -35 --max-pause 0.25` writes `decisions.json`, `words.json` and
   `paper-edit.md`, and lists every gap over 0.3 s left between words. Each must be a sentence end, a breath
   after a comma, or a number the transcript timed short (4.5%, 200+). A line marked `dead air?` (the room is louder
   than -35 dB): the same run already measured `--floor -30` and `-25` and ends with `-> build again with --floor
   <n>`: build once more at that floor, never each floor in turn. `--max-pause 0.25` on every build, unless the
   recipe's taste rules give another. build also cuts a restart the spans left in (a phrase said again straight
   after) and prints each as `restart cut`; only a line said twice on purpose goes in spans.json `"repeat_ok"`.

CapCut is the review: nothing renders.

## 3. B-roll (an agent reads the pictures, never the main session)

```bash
python3 "$C" broll edits/<name> "<each b-roll file or folder>"
```

It makes the contact sheets of the videos (screenshots and photos go in as they are), runs the `broll-scout` on
`paper-edit.md` with the job's notes, and writes `edits/<name>/broll-picks.json`. Read that file, never a sheet:
ten sheets in the main session are re-read on every later step. Use its picks as given. A pick with
`known_person: true` never goes on a line that criticises someone (a red flag, an excuse, a mistake).

## 4. One plan, one approval

Show one table in cut time: the cut (before -> after length, what was cut and why), the hook, every text card
with its words, every b-roll pick with its line, each motion beat with what it will show, the music and sounds.
Motion beats (the motion skill, step 1): the lines that explain something with no shot to show it (a contrast, a
list, a route, an escalation), never the hook or the CTA; for each, the chosen visual idea and what appears on which
word. Pop-up and headline wording states the idea, not the exact words.
Ask once: write this? Nothing is built before the yes. With `"go": true` in the job, do not ask: show the
table and carry on to step 5.

## 5. Build and write

On the yes:

1. `python3 "$C" copy "<project>"` once per edit: it always makes a new copy (`<project> - AI edit`, then `... - AI edit 2`,
   and so on) and prints its name. Save that name in `edits/<name>/copy.txt` and write only into it; a later write in
   the same edit reads `copy.txt` instead of copying again. A copy this edit did not make belongs to an earlier edit
   (the user may have retouched it, or keeps it to compare): never write into it.
2. Write `edits/<name>/capcut.json` from the plan: `references/plan.md` (keys, cue words, framing math).
3. Animations (when `motion` is in `add` and the plan has beats): follow the **motion** skill, steps 2-4 (beats.json,
   `motion.py brief`, then `motion.py build` in the background: it builds every clip at once and finishes). The
   style and effort are the job's. While it runs, show the plan table and end your turn.
4. When the build is back (or with no animations): the user closes CapCut, then
   `python3 "$C" write "<project> - AI edit" edits/<name>`. It ends with `check`; a PROBLEM line means fix
   `capcut.json` and write again.

## 6. Hand over

Tell the user to open `<project> - AI edit` in CapCut: what is on each track, what to look at (b-roll framing,
any first-time sound), and that every layer is editable there. On a 9:16 edit with speech and no written captions,
remind them: Text > Auto captions > Filipino > Generate. A change: edit `capcut.json`, CapCut closed, write
again (it rebuilds the whole timeline, never stacks). The original project and `draft_content.before-ai.json`
are the way back.

**Changes after the hand-over keep the page's card current.** Every change asked after the hand-over posts its
steps in the user's words (`jobs.py step`: "Reading your changes in CapCut", "Writing into <project> - AI edit",
"Waiting for you: close CapCut") and ends with `jobs.py done <id>` and the hand-over again.

From the page, the next steps are the page's own buttons (Voiceover script, Insert voiceover, Post): skip this
offer. In a plain chat, offer the next step in one line once the user has finished their own changes in CapCut and
saved: the `voiceover` skill (the opening hooks and a MUTE/KEEP script; not when the edit was "Voiceover first"),
then `voiceover-insert` when the takes are recorded, and the `post` skill for the hooks and captions. Each starts
from `post.py brief` on the edit folder.

## Rules

- Never write the original project, never write with CapCut open, never read b-roll sheets in the main session.
- One question before the cut, one approval before the build. Answer a helper's summary in a line.
- A CapCut update can change the project format: `doctor` first on every run.
- Every media path in the project is absolute: CapCut shows a relative one as a red (offline) clip. `sound_material`
  skips a saved sound whose path is relative or gone and `check` blocks any relative path. A clip the user reports
  red: list the project's audio and video materials with their paths, swap the sound in `capcut.json`, write again.
- Still images (screenshots, photos): point the `broll` item at the image itself. `write` turns each into a 4 s
  clip in `edits/<name>/stills/` (CapCut takes overlays as video): no ffmpeg of your own. Hand the images to the
  scout directly (no `sheets`).
- Captions are CapCut's caption type (its Captions panel restyles them). No emoji in cards or clips.
- One video per session: a long session re-reads everything on every step.
- When something is said, or what is said around a time: `python3 "$X" words edits/<name> <a-b> [--find "<words>"]`
  (`--raw` for the take's own clock), never a search through `words.json` or `words.raw.json`.
- Every script's commands and flags are under Files: no `--help`, no reading a script's source to find them.

## Files

- `scripts/capcut.py`: doctor, projects, media, sounds, copy, sheets, footage, scout, broll, assemble, voiceover, write, learn, check, demo.
- `scripts/capcut.py` flags: `new "<name>" <file|folder>... [--aspect 9:16|16:9]`, `sheets <out_dir> <file|folder>...
  [--step S]`, `footage <project> <edit_dir> [--no-transcribe] [--no-scout] [--batch N]`, `voiceover <project>
  <edit_dir> [--script F]`; the rest take `<project>` and/or `<edit_dir>` as written in the steps above.
- `../cut/scripts/cut.py`: `prep <edit_dir> <take> [--lang tl]` (transcribe, transcript.txt, candidates.md),
  `build <edit_dir> <take> [--max-pause 0.3] [--floor -35]` (spans.json to the cut), `scriptmap <edit_dir>`,
  `words <edit_dir|words.json> [<a-b>...] [--find "<words>"]... [--raw]` (the words in a time range, a phrase a line
  with each word's start, and where a phrase is said, with the words around it).
- `../cut/scripts/transcribe.py`: `<media> <out.json> [--lang tl] [--script script.md]` (one file), `batch <out_dir>
  <media>... [--lang tl] [--all]` (many clips, one model load; `<stem>.json` and `<stem>.txt` each; `--all` skips
  the noise check, for voiceover takes), `relisten <media> <out.json> <a-b>... [--lang tl]`, `setup`, `doctor`.
- `../../agents/broll-scout.md`, `footage-scout.md`: the scouts (Sonnet), read the sheets so the main session never does.
  `capcut.py footage` and `broll` run them through `../../lib/cca/fanout.py` (all at once, one summary back).
- `../../lib/cca/jobs.py`: `step <job> "<words>"`, `wait <job> "<what you need>"`, `done <job>`, `stage <job> <stage>
  <state>`, `check <job> "<text>"`, `checked <job> <n> [undo]` for the page's steps card and checks list.
- `scripts/templates.json`: CapCut's clip, caption, text and audio shapes (from a 9.6 project, no user paths).
- `references/plan.md`: `capcut.json`, cue words and framing.

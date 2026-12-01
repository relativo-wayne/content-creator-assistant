# Content Creator Assistant: spec

A video editing assistant built around CapCut. Claude edits the user's CapCut projects directly. Nothing is rendered in this app: CapCut is where every video is finished and exported.

Status: spec written 2026-12-01. Phase 1 (CapCut bridge and Projects list) built 2026-12-01. Phase 2 (edit job and job page) built 2026-12-01.

## 1. Who it is for and what they make

One creator (Wayne), who makes four kinds of video. Every one of them ends in CapCut.

| Format | What goes into CapCut | What the AI does | After the AI edit |
|---|---|---|---|
| Talking head 9:16 | One take, sometimes a script | Cut, hook first, headline and pop-ups, b-roll, 2-3 animations, music, CTA | CapCut auto captions (Filipino), post |
| Voiceover vlog 16:9 | Many clips, no take | Orders and picks moments, leaves quiet gaps for the voiceover | Voiceover script, record, insert voiceover, post |
| Voiceover vlog 9:16 (events, educational) | Clips plus a voiceover | Builds the edit on the voiceover, or leaves gaps for it | Post |
| Free-form | Anything | Works from the user's notes | Depends |

## 2. The workflow (stage bar on every project)

`Edit -> Retouch -> Learn -> Voiceover -> Post`

- **Edit**: Claude writes the edit into a copy of the project, "<project> - AI edit". The original project is never changed.
- **Retouch**: the user fixes things by hand in CapCut, then taps **I'm done retouching**.
- **Learn**: Claude reads what the user changed (house style and taste rules) and proposes updates to the project's recipe. Nothing changes without approval.
- **Voiceover**: voiceover script, then the recorded takes go on the timeline with the footage lowered under them. Skipped for formats without a voiceover.
- **Post**: hooks, YouTube title and description, TikTok and Facebook captions, saved on the project. **Mark as posted** ends the bar.

Script writing (stage 0) stays in chat. The project panel accepts a script (drop or paste) and has a small optional **Generate one** link.

## 3. Screens

Navigation: **Projects, Recipes, Settings**. Nothing else.

### Projects (home)
Top to bottom:
1. **Live strip**: one line, only while Claude is working. "Editing <project> · <current step> · Open".
2. **Needs you**: larger cards, one action each (Learn my changes, Voiceover script, Approve the plan, Record the voiceover).
3. **CapCut projects**: read straight from CapCut's drafts folder. Card: thumbnail, name, when it changed, recipe, 5-segment stage bar. Filters: All, each recipe, Not edited yet, Needs you. Plus a **New from clips** tile.

### Project panel (opens on the right when a project is clicked, about 35% wide)
- **Recipe**: 4 chips. Picking one fills in everything below.
- **What's in the project**, detected: "82 s take, 15 screenshots, no voiceover".
- **Voiceover**: already recorded / record after the edit / none. The recipe sets the default; both orders always stay available.
- **What to add**: Cut, Pop-ups and headline, B-roll, Animations and music. Pre-ticked from the recipe.
- **Script**: drop or paste, plus "Generate one".
- **Notes for Claude**.
- **Write without asking**: on by default. Claude shows the plan in the chat and writes it.
- One primary button: **Edit in CapCut**.

### Job page (one per project edit)
- **Left**: the steps card. Steps are posted by Claude as it works. It turns into "Your edit is in CapCut" when done. A chat message afterwards reopens it as "Working on your message". A **Mark as done** button ends it by hand.
- **Middle or right**: the chat with Claude (the live feed of what it does and says).
- **Script panel**: the attached script, viewable any time, marking which lines were cut and which carry b-roll or a pop-up.
- **Next-step row**: I'm done retouching, Learn from my changes, Voiceover script, Insert voiceover, Post, Mark as done.

### Post step
Saved cards with a copy button each: on-screen hook (1 of 10, flip through), YouTube title and description, TikTok caption, Facebook caption. **Write again** regenerates one card only. **Check facts** is a separate button. **Mark as posted**.

### New from clips
The user drops videos and b-roll photos and picks a recipe. The app creates the CapCut project, registers it in CapCut's project list, adds every file to its media panel, and writes the edit, without the user opening CapCut. CapCut must only be closed while the app writes; the app asks once if it is open.

### Recipes
One recipe per format to start (4). A recipe holds:
- format (shape and type) and the default voiceover order
- default "What to add" ticks
- house style for this recipe: fonts, text sizes per role (headline, pop-up, label, CTA, captions), colours, volumes, entrance sound, card hold
- caption rule (CapCut auto captions in Filipino on 9:16; written captions on 16:9)
- music mood and length rule
- learned taste rules for this format
- optional creator reference

Buttons: **Learn from an edit** (pick a finished edit; Claude compares it with what the AI wrote and proposes changes to the house style, taste rules and skill instructions; approve each; every change is logged with its date) and **New recipe from @creator** (the creator analysis seeds a new recipe).

### Settings
CapCut drafts folder (found automatically), b-roll folder, nothing else at first.

## 4. Data

- **Project**: a CapCut project (by name and folder). The app's own state per project lives in its edit folder: recipe, stage, script, plan, job steps, chat feed, post cards.
- **Recipe**: a JSON file per recipe (section 3) plus its change log.
- **Job**: one edit run on one project: steps, state (queued, working, waiting for you, done), the Claude session working on it.

Carried over from the old app (read once at first run, then owned by this app):
- house style: `~/.ai-video-editor/capcut-style.json` (becomes the starting house style of every recipe)
- taste rules: `~/.ai-video-editor/taste.json` and `taste.md`

Not carried over: past edits, the b-roll folder setting, profiles, render presets.

## 5. Which model does which job

| Job | Model |
|---|---|
| The cut, the plan, choosing b-roll and animation beats | Opus |
| Reading footage and b-roll images (scouts) | Sonnet |
| Hooks, captions, SEO, voiceover script | Sonnet, run as `claude -p --model sonnet` on a small brief file (final cut words, recipe caption rules, 2-3 past captions), never inside the Opus edit session |
| Checking the written project, inserting voiceover takes, loudness | Scripts, no model |

## 6. CapCut rules

- CapCut keeps each project as plain JSON in its drafts folder (true on CapCut 9.6 for Windows). A `doctor` check refuses an encrypted CapCut version.
- Write only into "<project> - AI edit", never the original. Keep a `.before-ai` copy of what was replaced.
- CapCut saves over a project when it closes, so CapCut must be closed during every write. The writer refuses while it runs.
- Every write rebuilds the AI layers from the plan; it never stacks layers.
- 9:16 safe zone: overlays at most 80% of the frame wide, clear of the top bar, right-hand buttons and caption area.

## 7. Where the code comes from

This app is written by Wayne. The earlier editor (`C:\Users\Wayne Relativo\WaynesEditorApp`) was forked from someone else's MIT-licensed project. Rules:

- **Copy only Wayne's own code**: `plugins/ai-editor/skills/capcut/` (SKILL.md, `scripts/capcut.py`, references), `plugins/ai-editor/lib/ai_editor/chatfeed.py`, and the user skills `~/.claude/skills/capcut-voiceover` and `~/.claude/skills/capcut-voiceover-insert`. Commit the old repo before copying so the copy is a saved version.
- **Rewrite everything else from scratch**, using the old code only as a reference for what it does. Never paste their code in. Parts to rewrite, and where to read the old version:
  - transcription, retake and pause finding, timeline building, script matching: `skills/cut/scripts/` (`transcribe.py`, `retakes.py`, `build_timeline.py`, script matching)
  - animation clips (HyperFrames + GSAP), the clip-builder agent: `skills/motion/`, `agents/clip-builder.md`
  - b-roll and footage scouts: `lib/ai_editor/broll.py`, `agents/broll-scout.md`, `agents/footage-scout.md`
  - taste rules: `lib/ai_editor/taste.py`, `skills/taste/`
  - creator analysis (only what seeds a recipe: pace, cut rhythm, caption look, hook and close): `plugins/creator-teardown/`
  - dashboard: `lib/ai_editor/home.py`, `home.html` (reference only for the CapCut parts; the design here is new)
  - job page, steps and wait loop: `lib/ai_editor/review.py`, `review.html` (CapCut card and chat only)
  - how a Claude session picks up jobs and asks questions: `launcher.py`, `askhook.py`, `toolhook.py`
  - thumbnails: `thumbs.py`
- **Not in this app at all**: rendering (style-edit, stills, the review player, Remotion, cloud renders), the Styles page and its render settings, product-video, clips, broll-reel, overlays, logo-pack, post (old), improve, start, setup, update, skill-maker, skill-improver, presets, profiles, keys and cloud models, and the herk-house, my-style and edit-like-shansebastianty skills.
- **No trace of the old project anywhere**: no "cooked", no NextWork, no old version numbers, no update channel. Versions start at 0.1.0. The licence is Wayne's own.

## 8. Shape of the app

A Claude Code plugin (skills, agents, hooks) plus a small local Python server and one web page, like the old app. Local folder `C:\Users\Wayne Relativo\ContentCreatorAssistant`, private GitHub repo `relativo-wayne/content-creator-assistant`. Windows first (`py` for Python).

## 9. Build order

Each phase works end to end before the next starts.

1. **CapCut bridge and Projects list.** Copy `capcut.py` (doctor, projects, media, copy, write, check, learn). Server plus Projects screen reading the drafts folder, with thumbnails, filters and the stage bar (stages stored per project). Done when: the page lists every CapCut project with a thumbnail, and `doctor` passes.
2. **Edit job and job page.** Project panel, job queue, a Claude session that takes the job and runs the capcut skill, steps card, chat feed, script panel, Write without asking, Mark as done, I'm done retouching. Rewrite the cut scripts and scouts here. Done when: a talking-head edit goes from Edit in CapCut to "Your edit is in CapCut" with no question asked, and the card follows every chat follow-up.
3. **Recipes and learning.** The 4 recipes, house style per recipe, taste rules, Learn from an edit with approve-each changes and a log, carry-over of the old house style and taste. Rewrite animations (motion) here.
4. **Voiceover and Post.** Both voiceover orders, voiceover script and insert, the Post step on Sonnet with saved cards.
5. **New from clips** (no CapCut open) and **New recipe from @creator**.

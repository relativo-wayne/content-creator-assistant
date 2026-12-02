# Content Creator Assistant: spec

A video editing assistant built around CapCut. Claude edits the user's CapCut projects directly. Nothing is rendered in this app: CapCut is where every video is finished and exported.

Status: spec written 2026-12-01. Phase 1 (CapCut bridge and Projects list) built 2026-12-01. Phase 2 (edit job and job page) built 2026-12-01, with phase 3's recipes and learning (layered style and taste, Learn with per-change targets). Phase 4 (animations, section 10) built 2026-12-01 to 2026-12-02: the framework, 22 ready styles (the rest paused, see section 10), and the Voiceover vlog 16:9 comparison on Mt. Takao with its fixes. Phase 5 (Voiceover and Post) built 2026-12-02: the voiceover, voiceover-insert and post skills, Sonnet side runs (lib/cca/tasks.py) and the job page's buttons and cards. Phase 6 built 2026-12-02: New from clips (skills/capcut/scripts/newproject.py makes the CapCut project from a real project's scaffold, lists it in CapCut and fills its media panel; the page copies dropped files to Videos/Content Creator Assistant and starts the edit job) and New recipe from @creator (lib/cca/creator.py: the creator's own videos, dropped or in a folder, measured for pace, pauses and music, their text look read by Sonnet from contact sheets, saved as a recipe with overrides and a taste file; their videos dropped, in a folder, or downloaded from a handle or links with yt-dlp in the app's own Python).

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
- **What to add**: Cut, Pop-ups and headline, B-roll, Animations, Music. Pre-ticked from the recipe. Animations are built silent (their entrance sound comes from the house style); Music is the music bed, on its own tick.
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

Beside it, **Edit a CapCut project** picks a project already in CapCut (searchable, each marked "Only media imported" or "Has a timeline") and opens its project panel: the same choices, and Claude starts from the media when the timeline is empty.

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
| Building animation clips | By effort (section 10): Fast Sonnet, Balanced Opus (the default), Strong Opus |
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
3. **Recipes and learning.** The 4 recipes, house style per recipe, taste rules, Learn from an edit with approve-each changes and a log, carry-over of the old house style and taste. (Built with phase 2.)
4. **Animations.** Section 10, in its own build order.
5. **Voiceover and Post.** Both voiceover orders, voiceover script and insert, the Post step on Sonnet with saved cards.
6. **New from clips** (no CapCut open) and **New recipe from @creator**.

## 10. Animations

Animations here are b-roll: a 3-14 s visual that explains what the user is saying at that moment, builds up on the spoken words, has no sound of its own (`write` adds CapCut's sounds) and sits over the footage as a card or the full frame. They are not short films: no story arc, character performance, camera grammar, score, voice or subtitles.

### Choices on the edit panel

When **Animations** is ticked, two more choices appear:

- **Animation style**: one per project. The first edit sets it; later edits of the same project show it locked. "Change style" rebuilds every animation of that project in the new one, so a video never mixes styles. Each recipe has a default (all four: Explainer cards). Each style card shows what it suits, an example still, and the time and tokens per clip at the chosen effort.
- **Effort**:

| Effort | Builder | How | Fix rounds | Time per clip (estimate) | Tokens |
|---|---|---|---|---|---|
| Fast | Sonnet | fills a ready template of the style with the line's words, no bespoke drawing | 1 | ~1-3 min | low |
| **Balanced** (default; what the old clip builder did) | Opus | a bespoke clip from the style guide, stills check before the render | up to 3 | ~5-8 min | high |
| Strong | Opus | sketches 2-3 visual ideas as stills and keeps the best, then a separate reviewer agent checks the sheet | up to 5 | ~10-15 min | highest |

- **Suggest for this video**: from the script or transcript, Claude ranks the 3 styles that fit best, one line why each ("a route with travel times: Transit map").
- **Real numbers**: every job records the minutes and tokens each clip took, per style and effort. After a few runs the cards show the user's own averages instead of the estimates.

### The flow inside a job

1. **Pick the beats** (Opus, in the plan): the 2-4 lines that explain something with no shot to show it (a count, a comparison, a route, a process, a trend, a list, a scale, a thought). Never the hook or the CTA. Per recipe: talking head 2-3, vlog 16:9 3-4, vlog 9:16 2-3, free-form none unless asked.
2. **Visual idea per beat** (in the plan): 2-3 ideas, the chosen one and why, and its build order on the words. The plan table shows it, so the user approves the animations with the rest.
3. **Build**: one builder agent per clip, all at once, at the chosen effort.
4. **Prove the look**: 3 stills (first word, middle, end) drawn with the real code and checked before the full render.
5. **Checks** (every style): it renders; it is not blank; it moves frame to frame; every piece lands on its word; nothing leaves the card or the 9:16 safe zone; the content fills the card and stays centred; every text stays up long enough to read (about letters / 15 + 1.5 s, never under 1.5 s); it does not repeat the style's starter or another clip of the same video. A clip that still fails after the effort's rounds becomes a plain pop-up.
6. **Write**: `capcut.py write` places each passed clip (`motion/<id>/beat.json` + `gates.json` + the render) on the ai-overlays track at the house `motion` / `motion_tall` spot, as a normal CapCut layer.
7. **Job page**: "Building animations (2 of 3)" and each clip's contact sheet before the write.

### The brief each builder gets

1. The idea in one sentence, and what the viewer must understand within 1 second.
2. The line, the line before and after, and when each word lands.
3. The chosen visual idea and its build order on the words.
4. The canvas: card or full frame, 9:16 or 16:9, safe zone, the house placement.
5. The chosen style's guide, and only that one (why styles differ in tokens).
6. The house rules: accurate to what is said (the right icon, chart or place, never a generic picture), fills the card, centred, readable at phone size.
7. Continuity across the video: the same palette and one recurring motif in every clip, so the clips read as one set.
8. The budget: rounds and time from the effort.

### A style is a folder

`skills/motion/styles/<id>/`:

- `style.json`: name, category, what it suits (tags), engine, builder per effort, estimated minutes and tokens, clips per video, needs.
- `STYLE.md`: the style guide: essence and what it is not, materials, colour rules, type, how things move, signature moves with the kinds of lines each suits, mistakes, the 9:16 and 16:9 card layouts.
- `templates/`: starters, which Fast fills.
- `examples/`: stills for the picker.

The pipeline, brief and checks are shared; adding a style is adding a folder. Every style builds on one shared kit
(`skills/motion/kit/kit.js`: timing on words, placement, seeded wobble and paper textures, the common moves), and adds
its own materials in `assets/<id>.js`. A 3D style lists `"engine_files": ["three"]` (three.js bundled once by setup).
`motion.py proof <id>` turns the style's proof line (style.json `proof`) into a small edit of its own; `--template`
checks its Fast template the same way. A style shows in the picker only with `"ready": true`, set after its proof
clip passes and its sheet has been looked at.

### Engines and libraries

| Tool | Licence | Use |
|---|---|---|
| HyperFrames + GSAP | Apache-2.0 / GSAP standard no-charge licence | the engine for every 2D style (what the old clips used) |
| three.js | MIT | 3D styles, rendered on the GPU (RTX 4060 laptop, 8 GB) |
| d3 | ISC | charts and data |
| Lucide / Tabler icons | ISC / MIT | accurate icons |
| OFL fonts | OFL | type per style |
| Natural Earth | public domain | country and region shapes for maps (OpenStreetMap detail only when asked: it needs "© OpenStreetMap contributors" on screen) |

Not used: Remotion (the same job as HyperFrames, in React; free for individuals, but a second toolchain; a style may declare it later if it needs it), AI video or image generation.

### Where the styles come from

Style 1 is the user's own: **Explainer cards** (white card, black ink, orange accents, icons that build up on the words, as in the old Tachikawa route clip). The other styles cover art forms and genres the user picked from a public style library. That library is only a list of which genres exist: every guide, template and name here is written from scratch, from the art form itself and from what a b-roll insert needs. Its style guides, demo code, coined names and notes are not opened for rewording, copied or installed, so nothing in this repo comes from it. Names below are working labels; each style gets its own name in the app.

### The styles

1. **Explainer cards** (the default)
2. **Painting & illustration** (5): crayon picture book, watercolor, impasto oil, pen & wash sketch, colored-pencil science
3. **Sketch & board** (7): one-line drawing, whiteboard, chalkboard, sketchnote, stick figures, tablet sketch, marker on paper
4. **Traditional crafts** (7): ink wash, shadow puppets, ukiyo-e, red paper-cut, paper-cut lightbox, stained glass, gilded illumination
5. **Print & printmaking** (8): risograph, halftone dossier, woodcut, copperplate engraving, silkscreen travel poster, scratchboard, pop art, vintage engraving collage
6. **Graphic & type** (7, +1 later): Swiss motion, 60s spy titles, art deco, pictograms, Bauhaus shapes, scale zoom, silhouette rhythm; text flash cuts later (needs an image generator)
7. **Line diagrams** (8): blueprint, isometric infographic, exploded teardown, line-art cutaway, color-coded mechanism, instruction manual, pen plotter, assembly-line diagram
8. **Cartoons** (4, +2 later): 1930s rubber hose, 80s cel anime, sci-fi toon, mid-century cartoon; comic history and manga panels later (need an image generator)
9. **Screens & interfaces** (6): dark tech keynote, mascot screencast (with a mascot of our own design), hologram HUD, app flythrough, spreadsheet, 1-bit dither
10. **Data & maps** (6): data story, projection-mapped model, data physicalization, transit map, 3D map, blob simulation
11. **Isometric people scene** (3D): little people in an isometric scene, for everyday explainers

### Build order

1. **The framework and Explainer cards.** The style folder, the brief, the picker with effort and suggest, the checks (stills, reading time), the time and token record, and Explainer cards rewritten as style 1. Done when: Trade Deficit gets its animations at Balanced, and a Nagano rebuild with the Voiceover vlog 16:9 recipe is compared with the old "naganoday1 - AI edit 3" layer by layer.
2. **One style per category** (about 10): whiteboard, watercolor, ukiyo-e, silkscreen travel poster, Bauhaus shapes, isometric infographic, mid-century cartoon, spreadsheet, data story, transit map, isometric people scene. Each passes a proof clip before it shows in the picker. Status: done; all 11 passed their Balanced proof clip and are `ready`.
3. **The rest of each category**, about 10 at a time, each with its proof clip. Batch 1 (done): chalkboard, stick figures,
   risograph, pop art, Swiss motion, pictograms, blueprint, tech keynote, red paper-cut and halftone dossier, each with
   its guide, helpers, fonts, a starter and a Fast template, passing its template proof and its Balanced proof.
4. **Later**: the three image-generator styles, once an image tool is chosen.

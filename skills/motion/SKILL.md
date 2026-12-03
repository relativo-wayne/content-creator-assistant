---
name: motion
description: Builds the animations for a CapCut edit, b-roll clips that explain what is being said at that moment, in the project's animation style and at the job's effort (Fast, Balanced, Strong). Picks nothing on its own: the capcut skill's approved plan names the beats; this skill turns them into briefs, runs one builder agent per clip at once, checks every clip, and hands every clip that rendered to `capcut.py write`, passed or not (a pop-up stands in only for a clip that never rendered). Use from the capcut skill's step 5 when the job's "What to add" has animations, or when the user asks to "animate this line", "add an animation", "rebuild the animations" or "change the animation style" for an AI edit.
---

# Animations for a CapCut edit

An animation here is b-roll: 3-14 s, it builds up on the words the creator says, it has no sound of its own (the
edit adds the entrance sound), and it sits over the footage as a card (or the full frame). Its one job is to make
the line clearer.

`M` = `python3 "${CLAUDE_PLUGIN_ROOT}/skills/motion/scripts/motion.py"` (on Windows `py` works the same).
Every command prints what it did; `M doctor` checks the engine, `M setup` installs it (once, a few minutes).

## The choices

- **Style**: the job's `choices.motion_style` (the project's animation style, locked per project; default
  `explainer-cards`). `M styles` lists them; `M suggest edits/<name>` ranks the 3 that fit the video's words.
  Never mix styles in one video.
- **Effort**: the job's `choices.effort` (default `balanced`):

| effort | builder agent | rounds | how |
|---|---|---|---|
| fast | `clip-builder-fast` (Sonnet) | 1 | fills a ready template of the style |
| balanced | `clip-builder` (Opus) | up to 3 | a bespoke clip, stills checked before the render |
| strong | `clip-builder` (Opus), then `clip-reviewer` | up to 5 | 2-3 ideas as stills first, a reviewer checks the sheet |

## 1. In the plan (before the approval)

Pick the beats: the lines that explain something with no shot to show it (a count, a comparison, a route, steps,
a trend, a scale, a before and after). Never the hook's first 2 s, never the CTA. How many: the recipe's range in
the style's `style.json` `clips` (talking head 2-3, voiceover vlog 16:9 3-4, voiceover vlog 9:16 2-3, free-form
none unless asked). Spread them across the whole video: never two back to back, at least 60 s between two
animations' starts on a 16:9 edit (30 s on 9:16), and not all in the first minutes. For each beat give 2-3 visual ideas and pick one, and its build order on the words (what
appears on which word). The plan table shows, per beat: the line, the chosen idea, the build order. That is what
the user approves.

## 2. Briefs

After the yes, write `edits/<name>/motion/beats.json`:

```json
{"style": "explainer-cards", "effort": "balanced", "aspect": "9:16", "motif": "the peso coin",
 "beats": [{"id": "01-gap", "word": "exports", "nth": 1, "until": "gap", "mode": "card",
   "idea": "imports grew far past exports this month",
   "understand": "imports are much bigger than exports",
   "ideas": ["two bars, imports towering", "a seesaw tipping to imports", "a ship unloading more than it loads"],
   "chosen": "two bars, imports towering, the gap marked",
   "build": [{"word": "exports", "show": "exports bar, $10B"}, {"word": "imports", "show": "imports bar grows to $17B"},
             {"word": "gap", "show": "the ~$7B gap marked"}],
   "fallback": "~$7B NA GAP"}]}
```

- `word`/`nth`: the cue (the clip starts 0.1 s before it); `until` (a later word) or `dur` (seconds) ends it.
  Times come from `words.json` (the cut), so cue words are spelled as it spells them (`cut.md` shows them, before
  any `fixes`). A beat always starts on a spoken word: there is no `at`. On footage, pick lines someone says.
- `build`: each step's word must be said inside the clip. The clip is held long enough after the last one to read.
- `motif`: one thing that recurs in every clip of this video, so they read as a set (optional).
- `fallback`: the pop-up text if the clip never renders (short, the idea, like any pop-up).
- `mode`: `card` (default) or `full` (the whole frame).

Then `M brief edits/<name>`. It makes `motion/<id>/` per beat (`beat.json`, `brief.md`, a starter `index.html`,
the style's assets) and prints the agent for each.

## 3. Build (all clips at once)

`jobs.py step <job> "Building animations (<n> clips)"`, then `M build edits/<name>` with `run_in_background` (it
takes minutes), and end your turn; you are woken once, when every clip is done. It runs one builder per clip that
has not passed yet, all at once, as its own Claude with the agent from the table above (`clip-builder` or
`clip-builder-fast`, prompt `Build clip <id>. Brief: <path to brief.md>`), and waits for all of them. Strong:
it then runs `clip-reviewer` on each clip that passed, and a clip the reviewer fails goes back to a `clip-builder`
with the reviewer's fixes, while rounds are left (`gates.json` `round` < `rounds`). The job page follows each clip
from its `gates.json`. Do not launch builder agents yourself: each one that finished would wake this session.

Never build or fix a clip in this session yourself: the builders keep the drawing code out of it.

## 4. Finish

`M build` ends with `M finish edits/<name>` (run it on its own only after building some other way): it records each clip's time and tokens, sets `"motion": true` in `capcut.json` when a
clip rendered, and adds the `fallback` pop-up to `capcut.json` only for a clip with no render (or a blank one). A clip
that missed a check but rendered is kept as it is, never swapped for its pop-up. Then `capcut.py write` as
usual: it places every rendered clip at its beat's time, leaving out the fallback pop-up of any clip it placed (9:16: the house `motion_tall` spot, lower, over the face;
16:9: `motion`), with the house entrance sound.

At the hand-over, say which lines got an animation (and which of those missed a check) and which fell back to a pop-up, in one line each.

## Changing one later

"Redo the animation on X" / "make the second one show Y": edit that beat in `beats.json`, `M brief edits/<name>`
(passed clips are kept; `--force` rebuilds all), `M build edits/<name>` (it builds only the clips not passed), then
write again with CapCut closed. "Change the animation style": the job page's Change style sets the new style for
the project; update `beats.json` `style`, `M brief edits/<name> --force`, then `M build edits/<name>`.

## Adding or changing a style

A style is a folder in `styles/<id>/` (style.json, STYLE.md, `assets/<id>.js` built on the shared kit in `kit/kit.js`,
fonts with their licence, `templates/starter.html` and at least one Fast template). A 3D style lists
`"engine_files": ["three"]` and gets three.js copied in. It stays out of the picker (`"ready": false`) until it passes
its proof clip: `M proof <id> --template` fills its Fast template with the template's own PROPS and checks it at once;
`M proof <id>` (Balanced, or `--fast` / `--strong`) writes a brief for its proof line in
`~/.content-creator-assistant/proofs/<id>/` for the builder agent. Look at the sheet before setting `"ready": true`.

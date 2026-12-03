# Content Creator Assistant

Claude edits your CapCut projects for you. It writes the cut, headline and pop-ups, b-roll, zoom cuts, animations, music, voiceover and post captions into a **copy** of your project. Every change is a normal CapCut layer you can move or delete, and your original project is never touched.

You finish and export the video in CapCut as usual. This app never renders an MP4.

Version 0.1.0. The plan is in [SPEC.md](SPEC.md).

---

## How it works, in one picture

```
Your CapCut project  ──►  this app (in your browser)  ──►  "<project> - AI edit" in CapCut
   (your take)              Claude cuts and plans,            you retouch it, then
                            you approve the plan               Learn picks up your changes
```

Each project moves through five steps, shown as a bar at the top of its page:

1. **Edit**: Claude transcribes your take, cuts retakes and pauses, puts the hook first, then writes everything onto the timeline of the copy.
2. **Retouch**: your turn. Open the AI edit in CapCut and fix whatever you want.
3. **Learn**: the app compares your retouched copy with what it wrote, and proposes each change as a new default for next time. Nothing changes until you pick it.
4. **Voiceover** (optional): Claude writes a voiceover script. You record the takes and add them to the project's media, then **Insert voiceover** puts each take on its line.
5. **Post**: captions for YouTube, Facebook and TikTok.

---

## What you need

Windows 10 or 11, and:

| What | Why | Check it |
|---|---|---|
| **CapCut desktop** | the editor the app writes into | open it once so it makes its projects folder |
| **Python 3.11 or newer** | runs the app | `py --version` |
| **ffmpeg** | reads your video and audio | `ffmpeg -version` |
| **Claude Code**, signed in | Claude does the editing (it uses your Claude plan) | `claude --version` |
| **Node.js 22 or newer** | builds the animations | `node --version` |
| **Google Chrome** | renders the animations | installed in the usual place |
| **Git** | downloads this project | `git --version` |

New to all of this? Open **PowerShell** (Start menu, type "PowerShell") and install what's missing with these commands, one at a time:

```powershell
winget install Python.Python.3.12
```

```powershell
winget install Gyan.FFmpeg
```

```powershell
winget install OpenJS.NodeJS.LTS
```

```powershell
winget install Git.Git
```

```powershell
npm install -g @anthropic-ai/claude-code
```

Close PowerShell and open a new one after installing, so it finds the new programs. Then run `claude` once and follow the steps to sign in. Type `/exit` when you're done.

---

## Install (once)

**1. Download the app.** This repository is private, so you need access from its owner first. Git opens a GitHub sign-in window the first time.

```powershell
git clone https://github.com/relativo-wayne/content-creator-assistant.git
```

```powershell
cd content-creator-assistant
```

**2. Set up transcription.** It's free and runs on your computer. This takes a few minutes and downloads a speech model of about 480 MB.

```powershell
py skills/cut/scripts/transcribe.py setup
```

**3. Set up animations.** This installs the animation engine.

```powershell
py skills/motion/scripts/motion.py setup
```

**4. Set up "New recipe from @creator"** (optional). This is only needed to learn a creator's style from their videos.

```powershell
py lib/cca/creator.py setup
```

**5. Check everything is ready**

```powershell
py skills/capcut/scripts/capcut.py doctor
```

```powershell
py skills/cut/scripts/transcribe.py doctor
```

```powershell
py skills/motion/scripts/motion.py doctor
```

Each line should say `ok` or show a path. If something says `MISSING`, install it (see **What you need**) and run the check again.

All of the app's own files go in `C:\Users\<you>\.content-creator-assistant`, never inside your CapCut projects.

---

## Start the app

Every time you want to use it, open PowerShell in the `content-creator-assistant` folder and run:

```powershell
py app/server.py
```

Then open **http://localhost:8765** in your browser. Leave the PowerShell window open while you use the app; closing it stops the app.

---

## Your first edit

1. **In CapCut**, make a project and put your take (the video of you talking) on the timeline. Then **close CapCut**: the app can't write to a project while CapCut has it open.
2. **In the app**, your CapCut projects show on the **Projects** screen. Click yours.
3. **Pick a recipe** (the kind of video: talking head, vlog, and so on) and tick what to add: zoom cuts, pop-ups, b-roll, animations, music. You can also paste a script and add notes for Claude (the hook, what to cut, a length). Both are optional.
4. Press **Edit in CapCut**. Claude starts, and the job page shows every step as it happens. You can type changes in the chat box at any time.
5. **The plan**: the cut, the headline, the pop-ups, the b-roll and the animations, all in one list.
   - **Write without asking** is on by default: Claude shows the plan in the chat and writes it straight away.
   - Turn it off if you'd rather approve the plan first.
6. When the page says your edit is in CapCut, **open CapCut**. You'll see a new project called **"&lt;your project&gt; - AI edit"**. Your original is untouched.
7. **Retouch** anything you like in CapCut: move a pop-up, resize an animation, swap the music.
8. Back in the app, press **Learn from my changes**. Each change you made shows as a proposal. Pick which recipes it should apply to (or skip it), and the next edit starts closer to your taste.

### Other ways to start

- **New from clips**: drop your clips (and photos) into the app, and it makes the CapCut project for you, then edits it. This works for vlogs with no single take.
- **New recipe from @creator**: paste a few links (or a folder) of a creator's videos. The app measures their pace, pauses, zoom cuts and music, and Claude reads their text look and closest font. You get a new recipe to edit in their style.

### Settings

- **B-roll folder**: a folder of your own b-roll clips and photos. Claude picks shots from it, as well as from the project's own media.
- **Clips folder**: where dropped clips are saved (by default `Videos\Content Creator Assistant`).

---

## Words the app uses

| Word | Means |
|---|---|
| **Recipe** | a kind of video (talking head, vlog, a creator's style): what gets added by default, and how it looks |
| **AI edit** | the copy of your project the app writes into |
| **Retouch** | your hand changes in CapCut after the AI edit |
| **Learn** | turns your retouch into proposals for next time |
| **House style** | the looks every recipe shares (font, caption look, volumes), learned from your retouches |
| **Taste rules** | plain-English rules Claude follows when it plans (for example "no music on serious topics") |
| **Ticks** | the parts an edit has (zoom cuts, pop-ups, b-roll, animations, music). Each recipe starts with its own ticks, and you can change them on any edit |

---

## If something goes wrong

| You see | Do this |
|---|---|
| A **Close CapCut** card under **Needs you** | Close CapCut fully (check the system tray, too), then type "closed" in the job's chat box. Claude carries on. |
| No projects on the Projects screen | Open CapCut once and make a project. Then run `py skills/capcut/scripts/capcut.py doctor`: the `projects` line shows the folder it reads. |
| `unreadable` projects in the doctor check | Your CapCut version encrypts its projects. The app needs a version that saves them as plain files. |
| `'claude' is not recognized` | Install Claude Code (see **What you need**), then open a new PowerShell window. |
| `ffmpeg ... MISSING` | Install ffmpeg, then open a new PowerShell window. |
| The page doesn't load | Check that the PowerShell window running `py app/server.py` is still open. If port 8765 is taken, run `py app/server.py --port 8766` and open http://localhost:8766. |
| An animation missed a check | It's still placed on its line. Fix it in CapCut or delete it; the rest of the edit is unaffected. |

---

## For developers

### Self-checks

Each of these runs on throwaway copies and never touches your real projects:

```
py skills/capcut/scripts/capcut.py demo
py app/server.py demo
py lib/cca/recipes.py demo
py lib/cca/creator.py demo
py lib/cca/chatfeed.py demo
py lib/cca/jobs.py demo
py lib/cca/runner.py demo
py lib/cca/fanout.py demo
py skills/motion/scripts/motion.py demo
py skills/cut/scripts/cut.py demo
```

### What is where

- `skills/capcut/`: the CapCut skill. `capcut.py` has doctor, projects, media, sounds, copy, write, learn and check.
- `skills/cut/scripts/`: `transcribe.py` (local word-timed transcription) and `cut.py` (prep, build, scriptmap).
- `skills/motion/`: the animations (HyperFrames and GSAP), with one folder per style.
- `skills/voiceover/`, `skills/voiceover-insert/`, `skills/post/`: the voiceover script, putting the takes on the timeline, and the post captions.
- `agents/`: the b-roll and footage scouts (Sonnet), and the animation builders and reviewer.
  - They run through `lib/cca/fanout.py`, all at once, each as its own `claude -p`, with one summary back.
  - They never run from the edit session's Agent tool, so a finishing helper never wakes the whole edit session.
- `app/server.py` and `app/web/index.html`: the local server and its page (Projects, project panel, job page, Recipes, Settings).
- `lib/cca/`:
  - `jobs.py`: the job queue (steps, wait, done).
  - `runner.py`: runs a job's Claude (`claude -p`), resuming it for each chat message. Learn and Insert voiceover start a fresh, small session instead.
  - `claudecmd.py`: the lean `claude` command every run uses (this plugin only: no other plugins, connectors or account skills).
  - `chatfeed.py`: the job page's feed and chat, fed by `hooks/hooks.json`.
  - `recipes.py`: recipes, ticks and Learn proposals.
  - `creator.py` and `zooms.py`: New recipe from @creator, and its zoom-cut measuring.
- App data: `~/.content-creator-assistant` (per-project state, jobs, edit folders, house style, recipes, thumbnails, the app's own Python).

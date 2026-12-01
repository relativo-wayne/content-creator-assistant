# Content Creator Assistant

Claude edits your CapCut projects for you: the cut, headline and pop-ups, b-roll, animations, music, voiceover and post captions, each as a layer you can change in CapCut.

Version 0.1.0. The plan is in [SPEC.md](SPEC.md).

## Run it (Windows)

```
py app/server.py
```

Then open http://localhost:8765. The Projects screen lists every CapCut project in CapCut's drafts folder. Click a
project, pick its recipe and press **Edit in CapCut**: a Claude Code session (Opus, headless) does the edit and the
job page follows it, with a chat box for changes.

Once, for transcription (free and local; installs faster-whisper and a ~480 MB speech model into the data folder):

```
py skills/cut/scripts/transcribe.py setup
```

## Check it

```
py skills/capcut/scripts/capcut.py doctor
py skills/capcut/scripts/capcut.py demo
py app/server.py demo
py lib/cca/chatfeed.py demo
py lib/cca/jobs.py demo
py lib/cca/runner.py demo
py skills/cut/scripts/cut.py demo
py skills/cut/scripts/transcribe.py doctor
```

## What is where

- `skills/capcut/`: the CapCut skill (`capcut.py`: doctor, projects, media, sounds, copy, write, learn, check).
- `skills/cut/scripts/`: `transcribe.py` (local word-timed transcription) and `cut.py` (prep, build, scriptmap).
- `agents/`: the b-roll and footage scouts (Sonnet).
- `app/server.py`, `app/web/index.html`: the local server and its page (Projects, project panel, job page).
- `lib/cca/jobs.py`: the job queue (steps, wait, done). `lib/cca/runner.py`: runs a job's Claude (`claude -p`),
  resuming it for each chat message. `lib/cca/chatfeed.py`: the job page's feed and chat, fed by `hooks/hooks.json`.
- App data: `~/.content-creator-assistant` (per-project state, jobs, edit folders, house style, thumbnails, venv).

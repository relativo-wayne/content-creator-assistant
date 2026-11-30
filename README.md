# Content Creator Assistant

Claude edits your CapCut projects for you: the cut, headline and pop-ups, b-roll, animations, music, voiceover and post captions, each as a layer you can change in CapCut.

Version 0.1.0. The plan is in [SPEC.md](SPEC.md).

## Run it (Windows)

```
py app/server.py
```

Then open http://localhost:8765. The Projects screen lists every CapCut project in CapCut's drafts folder.

## Check it

```
py skills/capcut/scripts/capcut.py doctor
py skills/capcut/scripts/capcut.py demo
py app/server.py demo
py lib/cca/chatfeed.py demo
```

## What is where

- `skills/capcut/`: the CapCut skill (`capcut.py`: doctor, projects, media, sounds, copy, write, learn, check).
- `app/server.py`, `app/web/index.html`: the local server and its page.
- `lib/cca/chatfeed.py`: the job page's live feed and chat box (wired up in phase 2).
- App data: `~/.content-creator-assistant` (per-project state, house style, thumbnails).

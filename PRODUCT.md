# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

A local web page (`app/web/index.html`) served by `app/server.py` at http://localhost:8765 on Windows. Not a hosted site.

## Users

One user: Wayne, a Filipino creator who makes four kinds of video (talking head 9:16, voiceover vlog 16:9, voiceover vlog 9:16 for events and educational pieces, free-form). He is the expert and the only user; the app may use his own terms (recipe, AI edit, Learn, retouch, house style, taste rules) without explaining them. No onboarding for other creators is planned.

## Product Purpose

Claude edits Wayne's CapCut projects for him: the cut, hook first, headline and pop-ups, b-roll, animations, music, voiceover and post captions, each written as an editable CapCut layer into a copy of the project ("<project> - AI edit"). CapCut is where every video is finished and exported; this app renders nothing.

Success is a video that goes from footage to "Your edit is in CapCut" with as few questions as possible, needs little retouching, and gets closer to his taste each time because Learn feeds his changes back into the recipe.

## Positioning

It works inside the creator's own CapCut project instead of rendering an MP4. Every AI change is a normal CapCut layer he can move or delete, the original project is never touched, and the app learns from what he changes by hand afterwards.

## Operating Context

- Used on one laptop screen, taking turns with CapCut: the page runs full width in its own window, never split beside CapCut, because CapCut is closed while Claude edits.
- CapCut must be closed while the app writes to a project; the app asks once if it is open.
- Each project moves through a stage bar: Edit, Retouch, Learn, Voiceover, Post.
- An edit runs as a headless Claude Code session (Opus); the job page shows its steps and a chat feed, and chat messages queue changes. Sonnet side runs write hooks, captions and the voiceover script.
- Script writing happens in chat elsewhere; the project panel only accepts a script.

## Capabilities and Constraints

- Screens: Projects (home, with live strip, Needs you cards and the CapCut project grid), project panel, job page, Recipes, Settings, New from clips, New recipe from @creator.
- Recipes hold the format, default choices, house style, caption rule, music rule, learned taste rules and an optional creator reference. Changes from Learn are approved one by one and logged.
- Animations: one style per project, chosen from the ready styles, at Fast, Balanced (default) or Strong effort.
- Windows first, Python server, single HTML page, no build step.
- Data lives in `~/.content-creator-assistant`.

## Brand Commitments

- Name: Content Creator Assistant. Version 0.1.0, Wayne's own licence.
- UI voice: short, plain English. Taglish belongs only in the video outputs (voiceover scripts, hooks, captions), never in the app's own labels and messages.
- No trace of the earlier forked editor anywhere (no "cooked", no NextWork, no old version numbers).

## Evidence on Hand

- Real CapCut projects in CapCut's drafts folder, with thumbnails, are the content of the Projects screen.
- Animation styles have example stills in `skills/motion/styles/<id>/examples/`.
- No testimonials, users or metrics beyond Wayne's own use; none should be invented.

## Product Principles

1. CapCut is the finish line: everything the app makes stays an editable layer, and the original is never changed.
2. Ask once, then work: one plan to approve, "Write without asking" on by default, and only real decisions reach the Needs you cards.
3. Show the work as it happens: steps, chat and what Claude is doing are always visible while a job runs.
4. Learn, don't guess: the app improves from what Wayne changes by hand, with every change approved and logged.
5. Built for one expert: speed and density over explanation.

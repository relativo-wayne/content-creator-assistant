---
name: Content Creator Assistant
description: A local workbench beside CapCut where Claude edits your projects and you follow, steer and approve.
colors:
  bench-grey: "#ecece7"
  panel-white: "#ffffff"
  header-wash: "#fafaf8"
  soft-wash: "#f0f0ec"
  hairline: "#e4e4df"
  edge: "#d9d9d2"
  ink: "#1c1c1a"
  ink-2: "#3d3d39"
  muted: "#6b6b66"
  action-blue: "#2f6fed"
  action-blue-wash: "#f3f7ff"
  action-blue-tint: "#e3edff"
  action-blue-deep: "#1d4fb8"
  action-blue-ink: "#2459c9"
  working-amber: "#f0a020"
  amber-tint: "#fff1d6"
  amber-ink: "#8a5a00"
  amber-line: "#f0d58a"
  amber-hover: "#ffe6b3"
  done-green: "#1f8a4c"
  green-ink: "#18723e"
  green-tint: "#e3f4e8"
  danger-red: "#c0392b"
  red-tint: "#fde8e6"
  hook-yellow: "#f4c70f"
typography:
  title:
    fontFamily: "Segoe UI, system-ui, sans-serif"
    fontSize: "15px"
    fontWeight: 700
    lineHeight: 1.45
  body:
    fontFamily: "Segoe UI, system-ui, sans-serif"
    fontSize: "14px"
    fontWeight: 400
    lineHeight: 1.45
  small:
    fontFamily: "Segoe UI, system-ui, sans-serif"
    fontSize: "13px"
    fontWeight: 400
    lineHeight: 1.45
  caption:
    fontFamily: "Segoe UI, system-ui, sans-serif"
    fontSize: "12px"
    fontWeight: 400
    lineHeight: 1.45
  label:
    fontFamily: "Segoe UI, system-ui, sans-serif"
    fontSize: "11px"
    fontWeight: 700
    lineHeight: 1.3
    letterSpacing: "0.06em"
  mono:
    fontFamily: "Consolas, monospace"
    fontSize: "12px"
    fontWeight: 400
rounded:
  xs: "4px"
  sm: "6px"
  md: "8px"
  lg: "10px"
  pill: "999px"
spacing:
  xs: "6px"
  sm: "8px"
  md: "12px"
  lg: "16px"
  xl: "28px"
components:
  button:
    backgroundColor: "{colors.panel-white}"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
    padding: "7px 14px"
  button-primary:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.panel-white}"
    rounded: "{rounded.md}"
    padding: "7px 14px"
  button-primary-hover:
    backgroundColor: "#000000"
  button-small:
    rounded: "{rounded.md}"
    padding: "4px 10px"
    typography: "{typography.caption}"
  button-danger-solid:
    backgroundColor: "{colors.danger-red}"
    textColor: "{colors.panel-white}"
    rounded: "{rounded.md}"
  action-card:
    backgroundColor: "{colors.action-blue-wash}"
    textColor: "{colors.ink}"
    rounded: "{rounded.lg}"
    padding: "14px 16px"
  action-card-hover:
    backgroundColor: "{colors.action-blue-tint}"
  action-card-quiet:
    backgroundColor: "{colors.panel-white}"
    textColor: "{colors.ink}"
    rounded: "{rounded.lg}"
    padding: "12px 14px"
  progress-chip:
    backgroundColor: "{colors.panel-white}"
    textColor: "{colors.ink}"
    rounded: "{rounded.pill}"
    padding: "4px 10px 4px 6px"
  progress-chip-next:
    backgroundColor: "{colors.panel-white}"
    textColor: "{colors.ink}"
    rounded: "{rounded.pill}"
    padding: "4px 6px"
  progress-chip-on:
    backgroundColor: "{colors.green-tint}"
    textColor: "{colors.green-ink}"
  filter-chip:
    backgroundColor: "{colors.panel-white}"
    textColor: "{colors.ink}"
    rounded: "{rounded.pill}"
    padding: "5px 12px"
  filter-chip-on:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.panel-white}"
  project-card:
    backgroundColor: "{colors.panel-white}"
    rounded: "{rounded.lg}"
    padding: "8px 10px 9px"
  panel-column:
    backgroundColor: "{colors.panel-white}"
    rounded: "{rounded.lg}"
  status-pill-working:
    backgroundColor: "{colors.action-blue-tint}"
    textColor: "{colors.action-blue-deep}"
    rounded: "{rounded.pill}"
    padding: "2px 9px"
  status-pill-waiting:
    backgroundColor: "{colors.amber-tint}"
    textColor: "{colors.amber-ink}"
    rounded: "{rounded.pill}"
    padding: "2px 9px"
  status-pill-done:
    backgroundColor: "{colors.green-tint}"
    textColor: "{colors.green-ink}"
    rounded: "{rounded.pill}"
    padding: "2px 9px"
  input:
    backgroundColor: "{colors.panel-white}"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
    padding: "8px 10px"
  chat-bubble-claude:
    backgroundColor: "{colors.soft-wash}"
    textColor: "{colors.ink}"
    rounded: "12px"
    padding: "8px 12px"
  chat-bubble-user:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.panel-white}"
    rounded: "12px"
    padding: "8px 12px"
---

# Design System: Content Creator Assistant

## Overview

**Creative North Star: "The Editing Bench"**

A quiet, tidy workbench next to CapCut. The tools are plain so the work stands out: video thumbnails, Claude's live steps, and the one thing that needs you. The bench is a warm light grey; every working surface sits on it as a white card with a hairline edge and a faint shadow. Text is near-black, set small and dense in the system font, because there is one expert user on a laptop screen who knows every term.

Colour is mostly a signal, not decoration. Blue is where you act. Amber means Claude is working or something waits on you. Green means done or learned. Red means cut, stop or delete. The thumbnails carry the rest of the colour, and the few decorative exceptions (the hook preview's black and yellow, which mirrors on-video text) are kept rare.

Motion is small and functional: a soft pulse on anything live, a 1px lift on hover for cards you can open, and nothing that plays on its own.

**Key Characteristics:**
- Warm grey bench, white cards, hairline borders, one soft shadow.
- Dense, small type in Segoe UI; hierarchy from weight, not size.
- Status colour (blue, amber, green, red) as tinted pills, badges and thin bars.
- Thumbnails in a 4:5 grid are the main visual content.
- Live things pulse; everything else stays still.

## Colors

A warm, slightly yellowed neutral base with four status hues, each in a solid, a pale tint and a dark ink for text on the tint.

### Primary
- **Action Blue**: buttons that start things ("Edit in CapCut", the action cards), links, the selected animation style, focus and drop targets, the resize gutter on hover, the edge of the progress chip that is your next step. Its pale wash fills the big action cards; its tint backs the "working" pill, b-roll badges and the NEXT tag.
- **Action Blue Ink** (#2459c9): blue as text on the bench or on white, where solid Action Blue would miss 4.5:1: inline links ("show them", "Reopen", "Show all steps") and the NEXT tag's word.

### Secondary
- **Working Amber**: anything in progress or waiting on you: the live dot, the current step, the stripe on Needs you cards, the "Learning…" tag, the queue row Claude is on. Text on its tint uses Amber Ink for contrast.
- **Done Green**: finished stages in the stage bar, ticked check boxes, copied buttons. Text in green uses the darker **Green Ink**, which passes 4.5:1 on the tint.
- **Danger Red**: cut lines, stop badges, error text and the delete zone of a recipe.

### Neutral
- **Bench Grey**: the page background behind every card.
- **Panel White**: cards, columns, the project drawer, inputs.
- **Header Wash** and **Soft Wash**: the header strip of a column, Claude's chat bubble, hover backgrounds.
- **Hairline** and **Edge**: borders and dividers; Edge is the slightly darker border on cards that sit on the bench.
- **Ink**, **Ink 2**, **Muted**: body text, secondary headings, and meta text (times, recipe names, hints).

### Named Rules
**The Signal Colour Rule.** Blue, amber, green and red each keep one meaning across every screen: act, working/waiting, done, cut/danger. Don't borrow a status colour for decoration. Decorative colour is allowed only where it previews the video itself (the hook card) and stays rare.

**The Tint-and-Ink Rule.** A status label never puts the solid colour behind text. It sits on the pale tint with the matching dark ink (amber tint with amber ink, green tint with Green Ink, blue tint with blue deep).

## Typography

**Body Font:** Segoe UI (with system-ui, sans-serif)
**Mono Font:** Consolas, for inline code in chat

**Character:** The native Windows voice: neutral, compact and familiar. One family; hierarchy comes from weight (400, 600, 700) and colour, with sizes only 11 to 15px.

### Hierarchy
- **Title** (700, 15px): panel and column titles, recipe names, the brand.
- **Body** (400, 14px, 1.45): default text, chat messages, buttons.
- **Small** (400 or 600, 13px): card names, queue rows, script lines, post card text.
- **Caption** (400, 12px): meta, hints, small buttons, errors.
- **Label** (700, 11px, 0.06em, uppercase): section headings inside panels ("ANIMATIONS", "WHAT I LEARNED"), the next-step row label, status pills.

### Named Rules
**The Five Sizes Rule.** Use only the five scale steps (15, 14, 13, 12, 11px). A new heading gets weight or uppercase tracking, not a bigger size. The one exception is the hook preview, which shows the hook at on-video weight (800, 18px) in its own on-video colours (ink #1c1c1a and Hook Yellow). Glyphs that are drawing, not text (the drawer's × at 20px, an icon tile's glyph at 22px), are sized as icons and sit outside the scale.

**Reading measure.** Prose you read through (script lines, fact checks, Lines to record) is held to about 75 characters; tables keep their own width.

## Layout

- **Header:** sticky, 56px, white, brand at left, Home / Recipes / Settings tabs, Back-to-job pill and Recent menu at right.
- **Home:** centred column up to 1440px with 24px / 28px padding. Top: a main column (Needs you, then Do this next) beside a 280-340px side column (Start a new edit: the two action cards, stacked; below 1200px wide it becomes one line, the heading and two small buttons, so the grid's stage lines stay above the fold); with neither Needs you nor Do this next, the action cards sit alone, side by side. Then the CapCut projects: the heading with search and sort at its right, the filter chips, a muted caption of the card keys (Enter, Space, S, arrows, N, each in a small key box) until they are learned, the grid (a project name wraps to two lines before it is cut; the first row's pictures load at once), and a Posted group last whose pictures are desaturated, full on hover or focus; its text stays full strength for contrast. A set-aside card says "Set aside", never "Not edited", and under Set aside the keys caption says S brings it back. A search that matches nothing offers "Clear the search".
- **Do this next:** one row for the one video to carry on with (the part-way job opened last, else the one changed last): thumbnail, the action as the headline ("Record the voiceover"), the project, then a muted line that starts with why it was picked ("You opened this last"), the stage, the time and the short recipe. At Post the headline follows the real state: "Check 4 facts, then post it", or "Post it, then tick Posted" once captions are written. Its heading says "· nothing is blocked on you" when Needs you is empty. "Show the 5 part-way ›" filters the grid to the Part-way chip (the chips already give the counts), and reads "Show every project ›" while that filter is on. The thumbnail is 80×100; a wide frame shows whole on a blurred, darkened copy of itself, like the cards. The row is capped at 760px, so below 1200px its button stays near the text. N on Home opens its job.
- **Project grid:** auto-fill columns of at least 156px with 12px gaps; each card is a 4:5 thumbnail plus a short body.
- **Project drawer:** fixed to the right under the header, 35% wide (at least 380px), its own scroll. New from clips opens in the same drawer. Once a Video library is set in Settings, its Videos and photos section starts with two chips, "Drop files or a folder" and "Pick from my video library" (the last choice is remembered). With the library picked, the drop zone and folder field give way to one plain sentence: which list Claude reads, how many clips are on disk, that nothing is copied and that only the text is read. The notes grow to 5 lines and carry the brief (and the script). Without a library, a muted line under the folder field points to Settings. Settings has a third row, **Video library**: the CSV path with Browse… (a CSV picker) and Save, and under it "1,930 clips in 26 events, all on disk", or how many have moved, or why the list can't be read.
- **Job page:** full-width, two columns that fit the window with no page scroll, split by a drag gutter the user can resize. The crumbs row carries the AI edit's name at its right ("✓ In CapCut as … · Copy name", a green-tint pill), so Progress stays short. Below 1200px wide the chat starts at 360px (drag to widen): at left Progress (stage bar, marks) over Results (no title strip: its head is the jump chips alone, with "Results" kept as a heading for screen readers and "Results: Post" when there is one panel; then one panel per stage, the current stage first, and when it has nothing to show yet the next stage that has); at right Requests (only while a request waits, runs or failed: done ones are in the chat) over Chat. While Claude is idle the chat opens on its last 4 messages, under "Show the earlier chat · N more". The action row sits at the foot of Results, one line when the column is wide enough (it wraps when narrow): first one why-line, in Ink at 13px semibold since it is the page's next step, then the buttons. The why-line names the next step at every stage ("Next: check the 4 facts under Post, then tick Posted.") and carries a copy of the tick it names (Retouched or Posted), so the step can be marked where it is read. Ticking Posted while the retouch or the voiceover is still to do, or facts are unchecked, asks once and names them ("4 facts are not checked yet: Trail 1 is about 70 minutes…; … Mark the video posted anyway?"). Insert again and Learn again ask first too (CapCut should be closed); a fact check that has run is "Fact check again" under Run again, never a button beside "check the facts". Captions & titles waits until Retouched, like Write script again (the YouTube chapters use the timeline's times), and stays out of the row through the voiceover step until there are cards. Job-page keys: / the chat, L Learn, J and Shift+J between Results panels, C copies the AI edit's name; the chat head lists them until they've been used 5 times (or 5 days of use), then keeps them on a dotted "Keys" hint. Your own script is a third column, headed "Your script", while Claude edits; after the edit it folds to a slim 36px "Your script" rail at the right (Fold / the rail toggle it, and the choice is kept), so Results gets the width. A voiceover already in the edit (Insert voiceover, or a recording the edit was rewritten around in the chat) marks the Voiceover stage done and folds Claude's script under "Your recording is in the edit"; lines older than the edit carry an amber "written before your last change to the edit". When you gave a script, a voiceover line naming a name or number your script never says gets an amber "Not in your script: …" under it. A library pick adds a "Picked clips" panel last: each clip's reason by event folder, ✓ on the ones in the AI edit, folded. A chip's accessible name leads with its label ("Posted, 4 facts to check, next step"). The header's marks wrap to a second line, right-aligned, before they push the card wider.
- **Rhythm:** 6, 8, 12, 16 and 28px are the working steps; panels use 14px / 16px padding, sections inside a panel are split by a hairline and 14-18px of space.

## Elevation & Depth

Hybrid: mostly flat, with one soft ambient shadow that lifts cards off the bench. Hover adds a slightly stronger shadow and a 1px rise on things you can open. Menus and the drawer get their own deeper shadow because they float over content.

### Shadow Vocabulary
- **Card** (`box-shadow: 0 1px 2px rgba(0,0,0,.05), 0 4px 14px rgba(0,0,0,.05)`): every card, column and live strip at rest.
- **Card hover** (`box-shadow: 0 4px 14px rgba(0,0,0,.08)` to `0 6px 18px rgba(0,0,0,.08)`, with `translateY(-1px)`): project and recipe cards on hover or when selected.
- **Floating** (`box-shadow: 0 10px 30px rgba(0,0,0,.12)`): the Recent menu.
- **Drawer** (`box-shadow: -8px 0 24px rgba(0,0,0,.06)`): the project panel's left edge.
- **Action glow** (`box-shadow: 0 0 0 3px rgba(47,111,237,.18), 0 6px 16px rgba(47,111,237,.12)`): action cards on hover and focus.

### Named Rules
**The One Lift Rule.** Only things you can open or start lift on hover, and only by 1px. Static content never moves.

## Shapes

Gently rounded and consistent: 10px on cards, columns and big buttons; 8px on buttons, inputs and rows inside a card; 6px on images inside cards; 4px on small badges and thumbnail tags; full pills for filter chips, status pills, progress chips and the Back-to-job link; 2px only on the 4px-wide gutter handle. Borders are always 1px hairlines; 1.5px is reserved for the loud action cards, the progress chip that is your next step, and dashed drop zones. Live dots and step icons are circles.

## Components

### Buttons
- **Shape:** gently curved (8px).
- **Default:** white with a hairline border; the border turns ink on hover.
- **Primary:** solid ink with white text, one per panel ("Edit in CapCut"); pure black on hover.
- **Small:** 4px / 10px padding at caption size, for row actions like Copy.
- **Copy:** one pattern everywhere. Every copy button carries the copy icon; one that copies a block has a label after it ("Copy", "Copy all", "Copy name"), and one on a single line to record is the icon alone. A click turns it Done Green with a check and "Copied" for a moment; a failed copy says "Couldn't copy" on the button.
- **Danger:** red text with a pale red border; **Danger solid** is a red fill, only inside a recipe's delete zone.
- **Disabled:** 45% opacity, no hover.

### Action cards
The big blue entry points on Home ("New from clips", "Edit a CapCut project"): a pale blue wash, 1.5px blue border, a 40px solid blue icon tile, title and one-line description. Hover deepens the wash, adds the action glow and lifts 1px. **Quiet** (beside Needs you or Do this next, where starting a new edit is the less likely act): white with the Edge border, a 34px blue-tint icon tile with a blue glyph, the title at body size and no description; hover turns the border blue.

### Chips
- **Filter chips:** white pills with a muted count; the selected one inverts to ink with white text. Set aside is a quiet chip (no border, muted) that always shows its count. Part-way shows only while it is the filter. Search and sort sit on the "CapCut projects" heading row, so the chips stay one line and the grid starts higher (at 1100×768 the first row's stage lines stay above the fold). The keys caption under the chips shows until the Home keys have been used 5 times in this browser, or the app has been opened on 5 separate sessions, then folds to a "Keys" link on the heading row.
- **Progress chips** (Retouched, Posted): small white pills with a circle check box (#8e8e87 edge, 3.3:1 on white), a toggle; once ticked they turn green-tinted with a Good Ink check. The one that is your next step stays white and unticked, with a 1.5px Action Blue edge and a NEXT tag (blue tint, Action Blue Ink). Never an ink fill: that reads as already on. Posted says "· N facts to check" in Amber Ink while facts wait.
- **Edit written:** once Claude's part is finished, plain muted caption text with a green check: a status, not a pill or toggle. A message in the chat box reopens the job. Beside it "Claude's log · 22" unfolds Claude's steps (never just "steps", which the stage line uses for the video).
- **Stage names:** one name per phase everywhere, as the filter chips say it and framed as your step: "To retouch", "To voiceover", "To post", "Posted"; "Claude is editing" only while Claude works. Never "in progress".

### Cards / Containers
- **Round 10:** on the job page Claude's "still to check in CapCut" list is the first panel in Results (jump "To check"), and the Next line names it first; a row about an animation that missed its checks points at the tile as it is now ("In the edit now: Pwesto at 0:51 ›"), and that tile says "Never checked" or "Missed: …" with a no-preview note. A number that a fact still to check names is marked amber inside the Post card text, which then never folds. Run again's items carry their one-line consequence under the name. Picked clips list the ones in the edit first and fold the rest. On Home a CapCut check on a card reads "1 CapCut check"; Do this next says "· nothing is blocked on you" when nothing is. Drawers keep what you typed (the panel per project in this tab, New from clips until reload), a panel picked from Edit a CapCut project goes back to the list and its search, the drawer search takes Escape, Enter and the arrows, New from clips from the library leads with the library recipe and Record after, the folder has Browse…, and style tiles lead with your most used, three in a row.
- **Round 11:** the job page's "still to check" row leads with what is in the edit ("Pwesto at 0:51 was never checked"), with Claude's own note under it, and its "See Pwesto ›" lands on the tile and flashes it; a tile's "Missed: …" carries a fixed CapCut fix per check. Tiles in the edit carry no "Used" badge (the head counts them). A fact matched by place names marks its whole line in the card. Run again holds every second run, even one; Posted ticks only in Progress; Insert voiceover shows disabled with its why; K goes to the next thing to tick, R opens Run again. The progress count includes Learn once it is done ("4 of 5 steps done"). In a window under 1200px the script starts folded. On Home a stage bar shows one current segment at most, its hover says "your step now", a set-aside one is grey everywhere; a search with no match here says how many set-aside projects match, with Show them. The panel head draws at once from Home's data; the hover Project button gives focus back to its card; Back to the list lands on the row. Style tiles clamp to two lines; All N styles is a three-column grid of image and name, the lead three first. A drawer's opening explainer stops showing after a few opens.
- **Home, round 9:** section heads (Do this next, Start a new edit, CapCut projects, Posted) are Labels (11px, 700, uppercase, .06em), so the Do this next action is the one 15px line. Search and sort are one pair of 30px white pills with the Edge border, the sort with its own chevron. Card bars sit at the card's foot, so a two-line name never drops its bar below its neighbours'; a set-aside card's current segment is neutral grey, not amber. Part-way's chip comes after the stage chips. With a drawer open the grid keeps card-sized columns (min 132px) and Do this next stays on one line each. The project panel opens on a head: 56x70 thumbnail, name, the stage bar, the next step, and ago · recipe · AI edit with Copy name; Set aside is a quiet line at its foot, never on a posted video. While Edit again is open, Open the job page steps back to a plain button. Script and Notes come right after the recipe (in New from clips, Notes come right after Videos and photos). Animation style shows three tiles (the picked one, then the ones that fit) and "All N styles". The drop zone is a 1.5px #8e8e87 dashed box on the head tint with an upload glyph; New from clips' source is a segmented control. Edit a CapCut project's search also lists matching projects that can't be edited, greyed, with why; its rows give the stage, not "Original: media only".
- **Project card:** 4:5 thumbnail (a wide 16:9 or 4:3 frame shows whole, centred on a blurred, darkened copy of itself, so a burned-in hook is never cut at its sides) with a problem tag at top left (red tint for Original not found, Media offline, Empty; quiet white for some files offline), Editing at top right while Claude works, the Learned tag at bottom right (none on posted or set-aside videos), and two small buttons at bottom left on hover or focus: Project (opens the drawer) and Set aside (not on posted videos); the Learned tag hides while they show. The buttons are mouse shortcuts for Space and S, which the card's name announces, so they are hidden from screen readers and the card has no nested controls; a card with a job is a link (it opens the job page), one without is a button. A click on the card opens its job, the same as Enter; Space opens the project. Then name (13px, 600), meta (ago · short recipe: the shape first, "16:9 Voiceover Vlog"), the stage bar (the job page's five segments, Learn faded or dashed as optional), the stage line ("Not edited · open to start" on a project with no edit), the meta's recipe without the word "Vlog" every recipe shares, and for a problem tag a one-line fix in its colour ("Relink the files in CapCut"). At Post with facts open, the stage line reads "To post · **4 facts to check**".
- **Lines to record:** at the voiceover step, before the insert, numbered white rows (hairline, 8px corners) with the time in muted caption and the line at body size, held to about 70 characters, each with a Copy button; Copy all above. Stage directions in brackets are never listed. The spoken hook is a Header Wash row (no side stripe; its time label is Ink 2 semibold) with 28px ‹ › buttons to flip through the script's hooks, starting on the recommended one and kept per job across reloads: where a script line already says a hook it takes that line's place and number, otherwise it is an "H" row first. Until the retouch is done the whole panel folds to one muted line ("Ready · 15 lines to record, 5 checks · for after your retouch"), with the timing note inside on Soft Wash, not amber: nothing in it is due yet. A check that names a number also sits on every line that says it (the hook's on-screen words count), so an unconfirmed "¥3,400" is flagged on the hook you record first; it is the same tick, written there as a one-line pointer ("Same check as line 9: …") so the full note is read once. The timing check is a note in the list, not dropped. Above the rows: "Check before recording · N left (M on their lines)" as an amber pill that folds the script's other checks to one line; it starts open at the voiceover step while checks are left (folded before the retouch and once all are ticked) and then keeps the way you last left it. When the fact check could not search online, the pill and the folded panel line say "not searched online". Every check is a tick (a checkbox to a screen reader), kept by the note's own words so a rewritten script starts fresh: amber with an empty box until you have looked, then muted with a filled Good Ink box; the pill counts what is left ("3 of 4 left") and turns green-tint once all are ticked. A check about one line sits on that line as its own small tick; the script's line numbers in the checks become the list's numbers. Until the retouch is done the list waits folded ("15 lines to record, after your retouch"), with no Copy all. The folded full script has no Copy buttons while the list is there. The full script folds under it. While the retouch is not done, Write script again is hidden (the note says it opens once Retouched is ticked). Notes that ask nothing of you ("confirmed …", "no … needed") are plain muted lines, not ticks. A fact about a card in the video carries an "In the video · 2:15" tag (the time is not said again in the claim) and says its fix is in CapCut. Every tick row in the app has the same tooltip: "Tick once you have checked it". The panel's title ("Voiceover script") uses the same small uppercase label as the other section heads. "Previous version" in the panel's title row swaps back to the script the last rewrite replaced.
- **Facts to check:** tick rows (as Still to check in CapCut) for the facts the check could not confirm, first; the confirmed ones fold under "N confirmed ›". The tick is the box and the claim; the note and "Appears in: YouTube, TikTok" (the cards that use the fact's numbers) sit under it as selectable caption text. A fact also matches a card when two of its place names appear there. The On-screen hook card leads with the on-screen words of the spoken hook picked under Voiceover, with the card's one Copy and "Goes with spoken hook N under Voiceover: …", so what you say and what shows match; the written alternatives fold under "N other on-screen hooks, not matched to what you say ›", flipped with 28px ‹ › buttons. With no spoken hook the card is the flip alone. Each card's title row has an amber-tint "N facts to check ›" pill that jumps to them; Post's jump chip says "4 cards · 4 to check". Tick rows are checkboxes to a screen reader.
- **Retouch panel:** while the retouch is still to do (the edit is written, Retouched not ticked, Learn not done), Results leads with "Retouch in CapCut": open the AI edit by name, fix by hand whatever is off, then tick Retouched, with Learn my changes named as the optional step after. The Retouched tick (with Next) and a Copy name button (after the sentence, never inside it) sit in the panel; the Progress head's Retouched loses its Next tag and the footer has no copy of it while the panel shows. Claude's "Still to check in CapCut" list moves here from Progress (its jump chip says "Retouch · 2 to check"), so Progress is shorter; after the retouch the list goes back to Progress while anything is left.
- **Animation tile:** led by the clip's own name ("Tengu", from its folder) with the line it sits on after it, muted; one frame of the clip's contact sheet, late in the animation (frame 8 of the 4 × 3 sheet), up to 440px wide at 16:9, instead of all twelve frames at thumbnail size. A click opens the whole sheet. A sheet of another size shows whole.
- **Wide Results:** once the Results column is wider than about 720px, animation tiles sit two to a row and Post's On-screen hook and YouTube cards take the full width and the two short captions (TikTok, Facebook) pair up below, with the facts, Post's heading and its buttons across both. Narrower, everything is one column. Each Post card's title row has one button, Copy; Write again and Previous version are quiet Action Blue Ink text links after it, so a rewrite never has Copy's weight. Every section head starts with its jump chip's word ("Learn · what I learned from your changes"). "Still to check in CapCut" rows are checkboxes to a screen reader with the one tick tooltip.
- **Panel column:** white, Edge border, Card shadow, a Header Wash title strip with a hairline under it, scrolling body.
- **Needs you card:** white with a 4px amber left stripe and one action.
- **Recipe card:** white, title, description, meta and a hairline-topped footer.

### Inputs / Fields
White fields with a hairline border and 8px corners. Drop targets use a dashed border that turns Action Blue with a pale blue wash while a file is dragged over.

### Navigation
Text tabs in the header, muted by default, ink with a 2px ink underline when active, soft wash on hover. Crumbs above the job page are small muted text.

### Stage bar (signature)
A row of thin 5px segments, one per stage (Edit, Retouch, Learn, Voiceover, Post). The project cards and the job page draw the same bar. Done is green, current is amber (pulsing only while Claude works on it), next is #8e8e87 (3.3:1 on white), later stages are #d6d6cf, a step darker than the hairline so the bar reads on white. Learn is optional: its segment is faded (55%) once decided and dashed while still to do, with an italic label. A skipped stage is diagonal stripes, so skipped differs from to do by pattern, not only colour. Progress's title row names the stage after the title ("Progress · To post · 3 of 4 done"), so the card is one line shorter.

### Status pills and badges
Pills (11px, 700, full round) say the job state: working (blue tint, with a pulsing dot), waiting (amber tint), done (green tint). Badges (11px, 4px corners) tag script lines and queue rows: pop-up (amber), b-roll (blue), cut (red), stop (red).

### Chat feed
Claude's messages are Soft Wash bubbles on the left; yours are ink bubbles on the right; tool activity is a muted caption line starting with "›". Below it, the chat box with an attach button and a queue of pending messages, the one Claude is on marked with an amber inset stripe.

## Do's and Don'ts

### Do:
- **Do** keep the bench grey background with white cards on it, each with the Edge border and the Card shadow.
- **Do** use the five type sizes (15 / 14 / 13 / 12 / 11px) and make hierarchy from weight and uppercase labels.
- **Do** show status with tinted pills, badges and thin bars, in the colour that already means that state.
- **Do** pulse only what is live right now (Claude working, the current step).
- **Do** let thumbnails and contact sheets be the largest and most colourful things on screen.

### Don't:
- **Don't** use a status colour (blue, amber, green, red) to mean anything other than its one state.
- **Don't** put white or dark text directly on solid amber or green; use the tint and its ink.
- **Don't** add a second primary button to a panel; one ink button per panel.
- **Don't** make text larger than 15px outside the hook preview.
- **Don't** animate things that are not live or that you can't open.

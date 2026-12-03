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
- **Action Blue**: buttons that start things ("Edit in CapCut", the action cards), links, the selected animation style, focus and drop targets, the resize gutter on hover. Its pale wash fills the big action cards; its tint backs the "working" pill and b-roll badges.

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
**The Five Sizes Rule.** Use only the five scale steps (15, 14, 13, 12, 11px). A new heading gets weight or uppercase tracking, not a bigger size. The one exception is the hook preview, which shows the hook at on-video weight (800, 18px).

## Layout

- **Header:** sticky, 56px, white, brand at left, Home / Recipes / Settings tabs, Back-to-job pill and Recent menu at right.
- **Home:** centred column up to 1240px with 24px / 28px padding. Order: action cards (two, side by side, max 900px), Needs you, then the CapCut projects grid.
- **Project grid:** auto-fill columns of at least 156px with 12px gaps; each card is a 4:5 thumbnail plus a short body.
- **Project drawer:** fixed to the right under the header, 35% wide (at least 380px), its own scroll.
- **Job page:** full-width, three columns that fit the window with no page scroll: steps (300px), chat (flexible, at least 280px), script (320px), separated by 12px drag gutters the user can resize.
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

Gently rounded and consistent: 10px on cards, columns and big buttons; 8px on buttons, inputs and rows inside a card; 6px on images inside cards; 4px on small badges and thumbnail tags; full pills for filter chips, status pills, next-step chips and the Back-to-job link. Borders are always 1px hairlines; 1.5px is reserved for the action cards and dashed drop zones. Live dots and step icons are circles.

## Components

### Buttons
- **Shape:** gently curved (8px).
- **Default:** white with a hairline border; the border turns ink on hover.
- **Primary:** solid ink with white text, one per panel ("Edit in CapCut"); pure black on hover.
- **Small:** 4px / 10px padding at caption size, for row actions like Copy.
- **Danger:** red text with a pale red border; **Danger solid** is a red fill, only inside a recipe's delete zone.
- **Disabled:** 45% opacity, no hover.

### Action cards
The big blue entry points on Home ("New from clips", "Edit a CapCut project"): a pale blue wash, 1.5px blue border, a 40px solid blue icon tile, title and one-line description. Hover deepens the wash, adds the action glow and lifts 1px.

### Chips
- **Filter chips:** white pills with a muted count; the selected one inverts to ink with white text.
- **Next-step chips:** small white pills with a circle check box; once done they turn green-tinted with a filled green check.

### Cards / Containers
- **Project card:** 4:5 thumbnail with a dark translucent "Has AI edit" tag at top left and a Learned tag at bottom right, then name (13px, 600), meta (11px, muted) and the stage bar.
- **Panel column:** white, Edge border, Card shadow, a Header Wash title strip with a hairline under it, scrolling body.
- **Needs you card:** white with a 4px amber left stripe and one action.
- **Recipe card:** white, title, description, meta and a hairline-topped footer.

### Inputs / Fields
White fields with a hairline border and 8px corners. Drop targets use a dashed border that turns Action Blue with a pale blue wash while a file is dragged over.

### Navigation
Text tabs in the header, muted by default, ink with a 2px ink underline when active, soft wash on hover. Crumbs above the job page are small muted text.

### Stage bar (signature)
A row of thin 4px segments, one per stage (Edit, Retouch, Learn, Voiceover, Post). Done is green, current is amber and pulsing, next is a darker grey, later stages are hairline grey. Under it, a muted line names the stage ("2 of 4 · Voiceover in progress").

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

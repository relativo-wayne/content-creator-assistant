# Explainer cards

The user's own look, from the clips that worked in their videos (a train route from home to the station to the gate;
a pension calendar that flips to the payout date; apps that all point to one QR code). A clip in this style reads
like a clean sticker diagram laid over the footage: white shapes with thick black outlines, bold short labels, one
warm accent, and real objects drawn as simple icons. It explains; it never decorates.

## 1. What makes it this style

- **White objects with thick ink outlines** (6 px on containers, 3 px on connectors) and rounded corners (radius 28 on
  cards, fully round on pins and dots). A soft drop shadow lifts each object off the ground.
- **Real things as icons**: a house, a train, a calendar, a QR code, an app logo shape, a coin. Each one is what the
  line names, recognisable at phone size. Never an abstract blob standing in for a thing.
- **Bold short labels** in TikTok Sans 800, ink colour, under or beside their object. 1-4 words each.
- **One accent** (orange `#F15A22`) for the thing that matters most in the line: the moving train, the bigger bar,
  the circled date. Green `#3DDC84` only for "this is the good / chosen one", red `#FF3040` only for "wrong, over,
  danger". Never more than one of the three in a clip unless the line contrasts good and bad.
- **It builds**: each object arrives on the word that names it, and stays. By the last word the whole diagram is
  on screen, and it holds there until the clip ends.

What it is not: not a slide (no title bar, no bullet text), not a chart with axes and gridlines (draw the bars
or the curve as objects), not a cartoon (no faces, no characters acting), not a photo collage.

## 2. Ground and layout

- Ground: plain white `#FFFFFF`, or no ground at all when the card sits on footage (the edit places it). A warm
  paper `#FDF8EC` may fill a container's inside.
- The diagram fills the canvas edge to edge: its outer objects sit 40-80 px from the canvas edges, nothing smaller.
  Layouts that read at a glance:
  - **a row** (A → B → C): a route, a process, a before and after;
  - **a stack** (items one under another, each a rounded pill with an icon): a list, a set of options, steps;
  - **one big object with marks on it**: a calendar with the date circled, a bill with the total, a phone with an
    app open;
  - **two objects side by side**: a comparison (exports vs imports, before vs now).
- When a later object needs room, slide or scale what is there to make room in the same move it arrives, so the
  picture stays centred at every moment (the route shrinks as the third stop arrives).

## 3. Colour

| Role | Colour |
|---|---|
| ink (outlines, labels) | `#171614` |
| muted (secondary labels, walking paths, the "before") | `#6B6862` |
| object fill | `#FFFFFF`, inside fill `#FDF8EC` or a light grey `#E9E4DA` |
| accent (the one thing that matters) | `#F15A22` |
| good / chosen | `#3DDC84` |
| wrong / over | `#FF3040` |

A brand's own colour (an app's logo, a country's flag) may appear inside its icon, small.

## 4. Type

- TikTok Sans 800 (`assets/tiktok-sans-800.woff2`), ink colour, tight line height (1.0-1.1).
- Labels 48-72 px on a 1280x720 card; a big number 120-220 px; a small note 32-40 px, muted.
- Text says the idea in the fewest words ("~50 min", "Batch 1", "IMPORTS $17B"), never the spoken sentence.
- Numbers keep their unit and sign: "$10B+", "~$7B", "13th month".

## 5. How things move

- **Arrive**: an object pops in 0.1 s before its word: scale 0.3 → 1 with a small overshoot (`back.out(1.6)`), or
  drops from 30 px above with a short settle, 0.35-0.6 s. Labels rise 30 px and fade in, 0.4-0.6 s.
- **Connect**: a line or path draws itself (stroke dash) from the earlier object to the new one, over the time the
  phrase takes. A rail line is solid, a footpath dotted, a flow an arrow.
- **Travel**: a moving thing (a train, a coin, a walker) rides its path while its phrase is said, eased in and out.
- **Mark**: a circle drawn around a date or number, a check, a cross, a highlight sweeping under a word.
- **Count**: a number counts up to its value on its word, then holds.
- **Settle**: after the last word everything holds still, with a very slight idle (a 1-2 px bob) at most.
- Easing: `power2.out` for arrivals, `sine.inOut` for travel. No spins, no bounces after landing, no camera shake.

## 6. Signature moves, and the lines they suit

- **Pin route**: map pins (each with the place's icon) joined by a line that draws on; a vehicle rides it; times
  sit above the legs. Suits: getting from A to B, a travel day, a delivery, a money transfer path.
- **Flip calendar**: a calendar card whose header names the batch or month, the date counting in, then circled.
  Suits: schedules, deadlines, payout dates, "starting next month".
- **Many into one**: several pills (apps, banks, sources) each with its icon, arrows curving into one object that
  lights up green. Suits: merging, "one app for all", "all of these go to".
- **Two bars**: two rounded bars with labels and values, the bigger one growing past the other in the accent, the
  gap between them marked. Suits: exports vs imports, before vs now, cost vs price.
- **Stack of steps**: pills arriving one under another, each with a number badge and an icon. Suits: steps, a
  list of reasons, requirements.
- **Big number**: one number counting up in the centre with a small icon and a one-line label. Suits: a record, a
  total, a percentage.

## 7. Mistakes to avoid

- An icon that does not match the word (a bus for a train, a generic building for a station): look it up
  (`motion.py icon <name>`) and draw the right one.
- Text too small or too long: if a label needs more than 4 words, it is the wrong label.
- Objects drifting to one side as more arrive: re-centre on every arrival.
- Everything arriving at once at the start: each object waits for its word.
- Empty space reserved for something that comes later: lay out for what is on screen now, and make room when the
  next thing arrives.
- Thin outlines or pale colours that vanish over footage: keep the 6 px ink outline and the shadow.

## 8. Card layouts

- **9:16 edit**: the card plays in the band above the speaker's head, about 74% of the frame wide, so its bottom
  fifth may sit behind the speaker's hair: keep labels out of the bottom 20% of the canvas.
- **16:9 edit**: the card plays beside or above the speaker; use the whole canvas.
- **Full frame** (`mode: full`): the canvas is the frame; keep the 9:16 safe zone (10% each side, 12% top, 20%
  bottom) free of text.

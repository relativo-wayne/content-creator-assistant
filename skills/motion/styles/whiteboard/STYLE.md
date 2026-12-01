# Whiteboard

A teacher at a whiteboard, explaining while they draw. The picture is made of dry-erase marker lines on a
white board, and it appears stroke by stroke in step with the words, the marker tip visible as it moves. It
feels quick, hand-made and clear: the viewer watches the idea being put together.

## 1. What makes it this style

- **Lines being drawn, not shapes appearing.** Every icon, arrow and box draws itself (`K.sketch`), the marker
  tip riding the stroke. Text is written left to right at a hand's pace (`K.letter` + `K.write`).
- **Marker on white.** Black for the drawing, blue for the thing the line is about, red for the remark, the
  number or the warning, green only for "yes / done / good". At most two colours besides black in a clip.
- **Hand lettering** in Kalam (700 for labels, 400 for small notes), lower case or sentence case, 1-4 words.
- **A board, not paper**: the ground is off-white with faint ghosts of erased marks (`K.board()`).
- **Simple drawings**: a thing is a few confident lines (a Lucide icon drawn as marker strokes). No shading, no
  fills except a quick hatch or a scribbled highlight.

What it is not: not a slide, not a sticker diagram with drop shadows (that is Explainer cards), not a hand holding
the pen across the whole frame, not a cartoon with characters acting.

## 2. Ground and layout

- `K.board()` first (the ground, marked `data-ground`), then `K.penOn()` for the marker tip.
- Layouts that read at once on a phone:
  - **a flow** left to right: 2-4 drawings joined by arrows (a process, a route, cause → effect);
  - **a centre drawing with notes around it**: one big drawing, labels and arrows pointing to its parts;
  - **a comparison**: two drawings with a line down the middle, a tick on one, a cross on the other;
  - **a list**: up to 4 written lines, each with a small drawing, ticked as it is said.
- Fill the card: the outer drawings sit 60-120 px from the edges. Keep the picture centred at each moment; when
  a new drawing needs room, draw the layout for the final picture and build into it from the left.

## 3. Colour

| Marker | Use |
|---|---|
| black `#1E1F22` | every drawing and label by default |
| blue `#1F5FBF` | the thing the line is about (the result, the last step, the chosen one) |
| red `#D7322B` | the remark, the number, the "!" moment, a circle around what matters |
| green `#2E8B57` | a tick, "good", "done" |

## 4. Type

- Kalam 700, 54-72 px for labels on a 1280x720 card; 80-120 px for one big word or number; Kalam 400, 40 px for a
  small note. Written, never typed: always reveal with `K.write`.
- Text is the idea in a few words ("AI cuts", "same day!", "x3 faster"), not the sentence being said.

## 5. How things move

- Drawing speed: an icon 0.7-1.0 s, an arrow 0.3-0.4 s, a circle mark 0.4 s, writing about 14 letters a second.
- The drawing starts 0.1 s before its word (`K.when(k)`), so the stroke is under way as the word lands.
- One thing is drawn at a time (one marker): stagger arrow → drawing → label by 0.2-0.3 s.
- Marks of emphasis come last: circling the number, underlining the remark, a tick on the winner.
- Nothing slides, scales or bounces: lines appear only by being drawn. After the last word the board holds still.

## 6. Signature moves, and the lines they suit

- **Flow with arrows**: drawings joined by bowed arrows (template `flow`). Suits: steps, a workflow, a route,
  "this leads to that".
- **Circle the answer**: write a few options, then circle one in red. Suits: choices, "the one that matters".
- **Before / after split**: a line down the middle, the old way crossed out, the new way ticked. Suits: changes,
  comparisons.
- **Label the parts**: one big drawing, arrows from short labels to its parts. Suits: how a thing works, what is
  inside something.
- **Quick tally**: tally marks or a hand-drawn bar that grows as numbers are said. Suits: counts, growth.

## 7. Mistakes to avoid

- Shapes that pop or fade in: on a whiteboard everything is drawn.
- Several things drawing at once: one marker, one stroke at a time.
- Too many colours, or colour used as decoration.
- Long sentences written out: the board holds keywords.
- A drawing that does not match the word: use `motion.py icon <name>` to find the right one.
- Thin strokes that vanish at phone size: keep the marker width (7 px lines, icons at width 2.1 at 170-220 px).

## 8. Card layouts

- **9:16 edit**: the card plays above the speaker; keep writing out of the bottom 20% of the canvas (put a remark
  at the top, as the `flow` template does).
- **16:9 edit**: use the whole canvas.
- **Full frame** (`mode: full`): the board is the frame; keep the 9:16 safe zone (10% each side, 12% top, 20%
  bottom) free of writing.

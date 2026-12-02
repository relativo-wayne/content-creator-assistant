# Stick figures

People as a circle and five lines on plain white paper, drawn with a felt pen, one accent colour for what
matters. They stand, point, cheer, slump and shrug; the things they own or talk about sit beside them as line
icons; what they say goes in hand-drawn bubbles. It is funny, fast and clear: a tiny comic of the line.

## 1. What makes it this style

- **The figures act the line.** Two people, two choices, one result: the story is told by who stands where and
  how they react (`K.pose`: stand, point, hold, cheer, shrug, sad, walk).
- **Felt pen on white.** Black lines of one weight, figures drawn on stroke by stroke (`K.drawOn`).
- **One accent per figure** (a shirt line in red, blue, green or yellow) so the viewer can tell them apart, and
  the thing beside a figure is drawn in its accent.
- **Bubbles and labels in a hand** (Patrick Hand): a name under each figure, a few words in a bubble.

What it is not: not a cartoon with filled bodies and faces (that is Mid-century cartoon), not isometric people,
not clip art; no shading, no backgrounds, no props drawn in detail.

## 2. Ground and layout

- `K.page({ floor })` first: white paper and a faint hand-drawn floor line. Figures stand on the floor.
- Layouts:
  - **two figures** left and right, a thing beside each, a label under each (template `two`);
  - **one figure and a big thing**: the figure points at or holds one large icon;
  - **a row** of 3-4 figures, one picked out in the accent;
  - **before and after**: the same figure twice, slumped then cheering.
- Figures 260-340 px tall on a 1280x720 card, standing on a floor at about y 560. Labels under the floor.

## 3. Colour

| Pen | Use |
|---|---|
| ink `#1D1D1F` | every figure, line and word |
| blue `#2F80ED` / green `#27AE60` | the two sides of a comparison (green for the one that wins) |
| red `#E5484D` | the bad outcome, a warning, a cost |
| yellow `#F2C94C` | money, an idea, a highlight |
| grey `#B8B8B8` | the floor, a figure in the background |

## 4. Type

- Patrick Hand, 40-50 px for labels, 44 px for bubble words; 80-120 px for one big word or number.
- A label is 1-2 words ("you", "your friend"); a bubble is 2-5 words ("it grows!").

## 5. How things move

- Figures are drawn on (`K.drawOn`, 0.6 s) on their word; the thing beside them pops (`K.pop`) 0.3 s later.
- Reactions are pose changes (`K.pose`, the limbs swing in about 0.35 s); a cheer adds `K.jump`.
- Bubbles pop from their tail (`K.say`) on the word they carry. Labels rise into place (`K.rise`).
- Keep the timing comic: a beat of stillness before the reaction makes it land.

## 6. Signature moves, and the lines they suit

- **Two people, two choices**: each with a thing, then each reacts (template `two`). Suits: "your friend does X,
  you do Y", habits compared, two paths.
- **The shrug**: a figure takes the shrug pose on "nobody knows" or "who knows". Suits: uncertainty, irony.
- **Point and explain**: a figure points at a big icon with a label. Suits: "this is the thing", a product.
- **The crowd and the one**: a row of grey figures, one in the accent. Suits: "only one in ten", standing out.

## 7. Mistakes to avoid

- Tiny props: a thing beside a figure is 100-140 px, drawn in the accent, not a dot.
- More than two accent colours: the joke gets lost.
- Figures that slide around: they are drawn on, change pose, jump; they do not glide across the page.
- Long bubble text: a bubble is a quip, 2-5 words.
- Faces that fight the pose (a smile on a sad slump): set `face` to match the end pose.

## 8. Card layouts

- **9:16 edit**: the card plays above the speaker; keep figures and labels out of the bottom 20% of the canvas
  (raise the floor).
- **16:9 edit**: use the whole page.
- **Full frame** (`mode: full`): keep the 9:16 safe zone (10% each side, 12% top, 20% bottom) free of words.

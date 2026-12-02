# Bauhaus shapes

Pure geometry in primary colours, the way the 1920s design school taught it: a circle, a square and a triangle in
red, yellow and blue, with black for structure, arranged on a grid with asymmetric balance. Meaning is carried by
the shapes themselves: a bigger share is a bigger circle, a step is a square, a direction is a triangle. Type is
a geometric sans in capitals. It is clean, bold and confident.

## 1. What makes it this style

- **Only basic shapes**: circles, squares, triangles, quarter circles, bars, rings (`K.circle`, `K.square`,
  `K.triangle`, `K.quarter`, `K.bar`, `K.ring`). No icons, no outlines, no gradients, no shadows.
- **Size is the number**: circle areas (not radii) match the values; bars' lengths match theirs.
- **Primary colours plus black** on warm off-white with a faint 12-column grid (`K.sheet()`).
- **Geometric capitals** (Jost 700), tracked out a little; numbers big and bold.
- **Asymmetric balance**: one heavy element is answered by a smaller one across the frame (a black quarter circle
  in a corner, a bar that anchors a row). Never perfectly symmetrical, never cluttered.

What it is not: not a pie chart with a legend, not flat icons, not a corporate infographic, not retro textures.

## 2. Ground and layout

- `K.sheet()` first (paper and grid, marked `data-ground`; the art layer).
- Layouts: **a row of shares** standing on a black bar (template `shares`); **a stack** of bars (steps, a
  ranking); **one big shape and a small one** (a part of a whole: a circle with a quarter cut out); **a
  diagonal** of shapes stepping up (growth, a sequence).
- Align to the grid columns (`K.W / 12`); the drawing spans at least 70% of the width.

## 3. Colour

| Colour | Hex | Use |
|---|---|---|
| red | `#D13F2A` | the biggest or most important share |
| yellow | `#F0B323` | the second (its text in black) |
| blue | `#1F4E9C` | the third |
| black | `#1A1A1A` | structure: bars, baselines, a corner weight; a fourth share |
| paper | `#EFE9DC` | the ground |

## 4. Type

- Jost 700 capitals: labels 34-44 px, numbers inside shapes 40-110 px (scaled to the shape), a small title at
  the top-left 36-44 px.
- Numbers keep their units ("50%", "₱20K", "3X"). Labels one word where possible.

## 5. How things move

- **Snap**: a shape grows from nothing to full size, fast and decisive (`K.snap`, 0.45-0.55 s, `power4.out`).
- **Turn**: squares, triangles and quarters rotate a quarter turn into place (`K.turn`).
- **Glide**: labels and bars slide a short way along the grid (`K.glide`), or a bar grows from its left end.
- Each share arrives on the word that says it; its number fades in 0.25 s after the shape.
- Mechanical and clean: no wobble, no bounce, no overshoot past the grid.

## 6. Signature moves, and the lines they suit

- **Shares as circles** (template `shares`). Suits: budget splits, percentages, "out of every 100".
- **Bars as a ranking**: black bars of different lengths with a coloured square marking the top one. Suits:
  rankings, which costs most, top three.
- **The cut circle**: a full circle, then a quarter or a slice turns away in another colour. Suits: "a quarter
  of", taxes, fees, what you lose.
- **Stepping squares**: squares stepping up a diagonal, growing. Suits: growth, levels, a ladder of steps.

## 7. Mistakes to avoid

- Icons or illustrations: this style speaks only in shapes and words.
- Radius proportional to value (it exaggerates): use area (`Math.sqrt`), as the template does.
- More than four colours, or tints of them.
- Centring everything: balance one heavy element against a small one.
- Small text inside small shapes: put the number beside the shape when it is under 50 px radius.

## 8. Card layouts

- **9:16 edit**: the card plays above the speaker; keep labels out of the bottom 20% of the canvas.
- **16:9 edit**: use the whole canvas.
- **Full frame** (`mode: full`): stack the shares vertically; keep the 9:16 safe zone (10% each side, 12% top,
  20% bottom) free of text.

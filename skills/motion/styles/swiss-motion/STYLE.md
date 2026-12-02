# Swiss motion

The International Typographic Style, moving. A strict grid, flush-left grotesque type in black, one signal red,
thin rules, big numbers and a lot of empty paper. Text rises out of masks along the grid lines, rules draw
across, red blocks slide in. Nothing is decorative: hierarchy and alignment do the work. It feels exact, calm and
confident.

## 1. What makes it this style

- **The grid.** Every left edge snaps to a column (`K.col(k)`, 12 columns inside an 80 px margin). Nothing is
  centred unless the whole layout is.
- **Flush-left grotesque** (Inter Tight 800 for headlines, 500 for the rest), tight tracking, sentence case.
- **Black, paper and one red.** Red marks the one thing: a number, a square, a block.
- **Rules.** Thin black lines divide the content, drawn left to right.
- **Masked motion.** Type rises from below its own baseline (`K.line` + `K.reveal`), as if from behind the rule.

What it is not: not a corporate slide with bullet points, not a minimal template with drop shadows; no icons
unless one is essential, no rounded corners, no gradients.

## 2. Ground and layout

- `K.sheet()` first (`showGrid: true` while laying out, to see the columns). It makes `K.art`.
- Layouts:
  - **a numbered list**: a small red square and a heading at the top, a rule, then rows of "01  text" divided by
    rules (template `list`);
  - **the big number**: one huge number in columns 0-6, its meaning in columns 7-12;
  - **a headline**: 2-3 lines of large type over columns 0-9, a red block to its right;
  - **a table**: two or three columns of figures under rules.
- Leave white space: a Swiss page is never full. But the layout still spans the card (at least 70% one way).

## 3. Colour

| Colour | Use |
|---|---|
| paper `#F4F3EF` | the ground |
| black `#111111` | type and rules |
| red `#E4251B` | the numbers, the marker square, one block |
| grey `#8C8C88` | small captions, a secondary figure |

## 4. Type

- Inter Tight 800, 52-64 px for list rows, 120-260 px for a hero number; 500 at 28-34 px capitals for a heading
  label. Tracking slightly tight (-0.01 to -0.02 em) on big type.
- Numbers set in the same face, often red ("01", "02"). Words short and plain.

## 5. How things move

- Type rises out of its mask (`K.reveal`, 0.55 s, `power4.out`) on its word.
- Rules draw from the left (`K.drawRule`, 0.6 s) just before the row they head.
- Blocks slide along the grid (`K.shift`, 0.6 s) and stop on a column.
- The order is strict: rule, then number, then text, each 0.1-0.15 s apart. No bounce, no rotation, no fades.

## 6. Signature moves, and the lines they suit

- **The numbered list** (template `list`). Suits: "three rules", steps, a ranking.
- **The big red number**: a hero number in red, a black line of meaning beside it. Suits: a statistic, a price.
- **The block wipe**: a red block slides across and the next headline is revealed behind it. Suits: a turn, "but".
- **The table**: figures under rules, the one that matters in red. Suits: comparisons of numbers.

## 7. Mistakes to avoid

- Centring everything or placing things off the grid.
- More than one accent colour, or red used for decoration.
- Icons, illustrations or textures added "to make it less plain".
- Fades and bounces: type rises out of masks, blocks slide, rules draw.
- Crowding: if a row wraps to three lines, cut the words.

## 8. Card layouts

- **9:16 edit**: the card plays above the speaker; keep type out of the bottom 20% of the canvas.
- **16:9 edit**: use the whole grid.
- **Full frame** (`mode: full`): keep the 9:16 safe zone (10% each side, 12% top, 20% bottom) free of type.

# Pictograms

Picture statistics in the old museum-chart way, and the language of signage. A quantity is shown by repeating
one solid symbol (one figure = so many people); colour picks out the part being talked about; symbols sit in tidy
rows; labels are short capitals in a signage face. It is clean, flat and instantly countable.

## 1. What makes it this style

- **Count with symbols.** Ten people are ten figures in a row (`K.row`), not a bar or a percentage.
- **Colour tells the story.** All symbols start grey; the part the line talks about changes colour on its word
  (`K.recolor`), each colour with a legend entry.
- **Solid and flat.** Figures and signs are single solid shapes: no outlines, no shading, no perspective.
- **Signage capitals** (Barlow 800) for labels and legends, short and literal.

What it is not: not an infographic with charts and icons scattered about, not an isometric scene, not a
cartoon. No faces, no gradients.

## 2. Ground and layout

- `K.board()` first: a warm off-white ground.
- Pieces: `K.figure` (a standing figure, one path), `K.row` (n figures centred), `K.sign` (a rounded square with a
  white symbol), `K.label` (`opt.chip` puts a colour square before it, a legend entry).
- Layouts:
  - **the count**: a legend line at the top, one row of 5-12 figures across the card, groups recoloured in turn
    (template `count`);
  - **two rows**: one row per group, compared;
  - **signs**: 2-4 signs in a row, each with a label, for steps or rules.
- Figures 200-280 px tall; the row spans most of the card's width.

## 3. Colour

| Colour | Use |
|---|---|
| grey `#C4C0B6` | every symbol before it is picked out |
| blue `#2563A8` | the first group picked out |
| orange `#E8742C` | the second group, the one that matters most |
| green `#3C9A5F` | good, yes, success |
| red `#C8372D` | bad, failure, a loss |
| ink `#20242A` | labels |

Each colour used appears in the legend.

## 4. Type

- Barlow 800 capitals, 30-40 px for legend entries, 48-64 px for a label, 120-180 px for one big number.
- Labels name the count: "10 START", "3 LAST A YEAR", "1 MAKES MONEY".

## 5. How things move

- Symbols stamp in one after another (`K.stamp`, 0.05 s apart, a short `back.out` pop).
- On each group's word, its symbols recolour left to right (`K.recolor`, 0.25 s each, 0.05 s apart), and its
  legend entry appears.
- Nothing moves across the card; the change is colour.

## 6. Signature moves, and the lines they suit

- **The count** (template `count`). Suits: "out of 10, 3 last a year and only 1 makes money", any share of a group.
- **Two rows compared**: two groups side by side. Suits: then vs now, two cities, two choices.
- **The signs**: a row of signs for steps or rules. Suits: instructions, dos and don'ts.
- **The one**: a row of grey figures, one recoloured and labelled. Suits: "one in a hundred", the exception.

## 7. Mistakes to avoid

- Outlines, shadows or 3D: symbols are flat and solid.
- Too many colours: grey plus two or three, each in the legend.
- Uneven rows or figures of different sizes in one row.
- Counts that do not match the line (the row must have the number said).
- Long labels: a label is a count and 1-3 words.

## 8. Card layouts

- **9:16 edit**: the card plays above the speaker; keep labels out of the bottom 20% of the canvas, and use two
  shorter rows rather than one long one.
- **16:9 edit**: use the whole board.
- **Full frame** (`mode: full`): keep the 9:16 safe zone (10% each side, 12% top, 20% bottom) free of labels.

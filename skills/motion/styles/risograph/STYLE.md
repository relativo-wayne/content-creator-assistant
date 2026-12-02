# Risograph

A zine page printed on a risograph: two or three bright spot inks (fluoro pink, blue, yellow) laid down one
drum at a time on off-white paper. Where inks overlap they multiply into new colours, every layer sits a little
off register, the solids carry grain and the shading is halftone. Type is big and heavy. It feels indie,
hand-made and loud in a friendly way.

## 1. What makes it this style

- **Spot inks that overprint.** Each ink is its own drum (`K.riso([inks])`); shapes and type multiply, so a
  blue disc under pink type turns purple where they cross. Make overlaps on purpose.
- **Off register.** Each drum is shifted a few px; never line two inks up perfectly.
- **Grain and halftone.** Solids are grainy; shading is a dot screen (`opt.halftone`).
- **Big, heavy grotesque type** (Archivo 800) for the number or the claim; Archivo 500 for small lines.

What it is not: not a clean flat vector illustration, not a gradient, not CMYK photo printing; no black outlines
round shapes, no drop shadows.

## 2. Ground and layout

- `K.riso([c, b, a])` first: the paper, then one drum per ink (the last listed prints on top).
- Shapes: `K.dot` (a disc), `K.slab` (a block), `K.blob` (a free shape), `K.people` (a row of figures, a count).
- Layouts:
  - **the big number**: a disc with the icon on it to the left, the number starting just over its edge, a small
    caption above and a detail on a slab below (template `number`);
  - **a poster**: one big shape, a heavy headline across it;
  - **a count**: a row of `K.people`, the first few in one ink, the rest in another.
- Keep 60-100 px from the edges. Let shapes overlap each other and the type; that is where the inks mix.

## 3. Colour

Pick 2-3 inks per clip, the first for the number or the headline:

| Ink | Hex |
|---|---|
| fluoro pink | `#FF48B0` |
| blue | `#0078BF` |
| yellow | `#FFE800` |
| green | `#00A95C` |
| orange | `#FF6C2F` |
| purple | `#765BA7` |

Paper `#F5F0E6`. Pink + blue + yellow is the classic set; blue + orange, green + pink also work.

## 4. Type

- Archivo 800, 140-200 px for the number or the claim; 54-64 px capitals for a caption; Archivo 500, 48-58 px for a
  detail. Set type with `K.inkType` so it multiplies like the shapes.
- Numbers as numerals with their sign ("₱100,000", "19").

## 5. How things move

- Each piece prints in (`K.print`): it lands slightly off its mark and settles in 0.35 s, like a drum turning.
- Big shapes roll on top to bottom (`K.roll`, 0.45 s); slabs wipe across (`K.wipe`).
- Order: the shape, then the type over it 0.15 s later, then the icon, then the detail.
- One drum at a time: stagger pieces 0.1-0.3 s. Nothing bounces or spins.

## 6. Signature moves, and the lines they suit

- **The big number on a disc** (template `number`). Suits: an amount, an age, a milestone.
- **Overprint reveal**: a second ink rolls over the first and the overlap changes colour on the word. Suits: "and
  then", a twist, two things combining.
- **The count**: `K.people` with the first few in the accent ink. Suits: "3 out of 10", shares of a group.
- **Poster headline**: one heavy line across a blob. Suits: a bold claim, a title.

## 7. Mistakes to avoid

- Perfect registration or no overlaps: the style lives in the overprint.
- More than three inks, or black used as an ink for shapes.
- The number sitting fully on top of the disc so the two muddy together: start it near the disc's edge.
- Gradients, outlines or shadows.
- Thin type: riso type is heavy.

## 8. Card layouts

- **9:16 edit**: the card plays above the speaker; keep type out of the bottom 20% of the canvas.
- **16:9 edit**: use the whole sheet.
- **Full frame** (`mode: full`): keep the 9:16 safe zone (10% each side, 12% top, 20% bottom) free of type.

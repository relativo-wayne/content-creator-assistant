# Travel poster

A screen-printed travel poster: a handful of flat spot inks pushed through a screen one colour at a time, so where
two inks cross they darken (overprint), the plates sit a hair out of register, the ink has grain, shade is made
of halftone dots, and the place's name stands tall in condensed capitals. Each plate is pulled across as its word
is said; the facts land like stamps.

## 1. What makes it this style

- **Spot inks, 3-5 per clip** (`K.ink`, `K.rect`, `K.disc`, `K.peaks`, `K.stripes`): flat, no gradients. Dark
  inks multiply where they overlap; white and cream are printed opaque on top (snow, highlights).
- **Out of register on purpose**: each colour's plate is shifted 1-3 px (automatic per colour).
- **Grainy ink and halftone dots**: every plate has a fine grain; use `halftone: true` for a field, a shadow or a
  sea of dots instead of a tint.
- **Simplified scenery**: a sun, peaks, stripes of sea, blocks of a skyline: geometric, big, few.
- **Condensed capitals** (Bebas Neue) for the title, large, with a coral sub-line; facts as stamps (`K.fact`).

What it is not: not a photo, not a gradient vector illustration, not a busy infographic, not a vintage pastiche
with fake wear and tear on everything.

## 2. Ground and layout

- `K.stock()` first (the paper, marked `data-ground`).
- **Scene panel + type column** (template `poster`): the scene in a square panel on one side, the title and the
  facts on the other. Or **full scene, title over it**: the scene fills the card, the title across the sky.
- Keep a clean paper margin of 40-70 px around the print. Big shapes: the sun 70-120 px radius, peaks 150-300 px
  tall; nothing fiddly.

## 3. Colour

| Ink | Hex | Use |
|---|---|---|
| navy | `#1B2A4A` | title, night, city blocks, the darkest plate |
| teal | `#0F5C66` | mountains, sea, trees |
| coral | `#E8603C` | the sub-line, the warm accent, fields of halftone |
| sun | `#F2B33D` | sun, sand, lights |
| sky | `#8CC7D8` | sky panel |
| white / cream | `#FFFFFF` / `#FBF3E2` | snow, foam, clouds (opaque) |

Pick the inks for the place (cold: navy, teal, sky, white; tropical: teal, coral, sun) and keep them for every clip
of the video.

## 4. Type

- Bebas Neue: title 130-170 px, sub-line 56-70 px in coral, facts 54-64 px in navy. Capitals.
- Facts: a number with its unit or two or three words ("-10°C", "FRESH SNOW", "₱1,500 / NIGHT").

## 5. How things move

- **Pull**: each plate wipes across like a squeegee (`K.pull`, 0.4-0.6 s, left to right; a sky top to bottom).
- Plate order on the first word: sky → sun → land → light inks → ground → title.
- **Stamp**: each fact is pulled on its word, 0.4 s.
- Nothing floats or bounces; after the last word the poster holds.

## 6. Signature moves, and the lines they suit

- **Poster with stamps** (template `poster`). Suits: what a place is known for, the weather, prices, "three
  reasons to go".
- **Two posters**: two places side by side, each pulled on its word. Suits: comparisons (Tokyo vs Osaka).
- **Season change**: the same scene reprinted in another set of inks. Suits: when to go.
- **Big number poster**: one huge figure in the title spot ("6 HOURS", "₱25K") over a small scene. Suits: one
  striking fact about a trip.

## 7. Mistakes to avoid

- Gradients, glows, shadows: only flat ink and dots.
- More than 5 inks, or inks that change between clips of the same video.
- Small shapes and thin lines that the grain eats away.
- Long sentences: a poster says the place and a few words.
- White ink in multiply (it vanishes): white and cream are opaque plates (automatic).

## 8. Card layouts

- **9:16 edit**: the card plays above the speaker; keep facts out of the bottom 20% of the canvas.
- **16:9 edit**: use the whole canvas.
- **Full frame** (`mode: full`): a tall poster: title at the top, scene in the middle, facts above the bottom 20%;
  keep the 9:16 safe zone (10% each side, 12% top, 20% bottom) free of type.

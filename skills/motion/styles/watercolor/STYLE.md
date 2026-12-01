# Watercolor

A page from a travel sketchbook: transparent washes of colour on warm cold-press paper, with a fine sepia pen
line drawn over them. Paint spreads outward where the brush touched, the edges stay ragged and a little darker
where the water dried, and nothing is perfectly filled. It is calm and personal; it suits places, food, mornings,
memories and the slower lines of a vlog.

## 1. What makes it this style

- **Transparent washes** (`K.blob`, `K.band`, `K.wash`): colour you can see the paper through, overlapping washes
  darken where they cross (multiply). Ragged edges and a darker rim, never a crisp vector fill.
- **Pen and wash**: the drawing is a sepia pen line (`K.penIcon`, `K.penLine`) laid over the colour, slightly
  uneven like a dip pen. Colour and line do not have to line up exactly: a little offset is right.
- **Paper you can feel**: warm white with grain and a soft vignette (`K.sheet()`).
- **A soft serif** (Fraunces 700 for labels, 400 for a written title) in sepia ink, short and lower case.
- **Few pigments per clip**: two or three from the palette, and the same ones in every clip of the video.

What it is not: not flat vector illustration, not a gradient-heavy digital painting, not photos with a filter,
not cartoon characters.

## 2. Ground and layout

- `K.sheet()` first: the paper (marked `data-ground`) and the pen layer.
- Layouts:
  - **vignettes**: 1-3 round washes, each holding one drawing and a caption (template `vignettes`);
  - **a painted strip**: a wide band of sky or water with small drawings along it (a coastline, a route);
  - **one scene**: a band of sky, a band of land, a few drawn things in it (a mountain, a street, a table);
  - **a painted map**: washes as areas (sea, land, a park) and a dotted pen route joining drawn stops.
- Fill the card: washes reach 60-120 px from the edges; let them breathe, never tile them in a grid.

## 3. Colour

| Pigment | Hex | Use |
|---|---|---|
| ultramarine | `#3B5BA9` | evening, deep water, the main thing when it is cool |
| sky | `#5C9CC4` | sky, rivers, the sea |
| sap green | `#6E8B3D` | parks, tea, plants |
| burnt sienna | `#B5562B` | roofs, wood, earth, warmth |
| yellow ochre | `#D9A441` | sunlight, sand, stone, bread |
| rose | `#B23A48` | a single accent: a lantern, a fruit, the one that matters |
| sepia ink | `#4A3426` | every pen line and every label |

Wash opacity 0.55-0.7. A second wash over the first for shadow (same pigment or grey `#56616E`), never black.

## 4. Type

- Fraunces 700, 48-62 px captions; Fraunces 400, 56-70 px for a title line; in sepia ink.
- Revealed with `K.inkIn` (written in from the left), never popped.
- Lower case or sentence case, the place or the thing ("the river", "matcha", "first morning in Kyoto").

## 5. How things move

- **Bloom**: a wash opens from where the brush touched (`K.bloom`, 0.8-1.0 s, `power2.out`), its colour
  deepening a moment longer as it "dries".
- **Then the pen**: the drawing is inked over the wash 0.3-0.4 s later (`K.draw`, 0.8-1.0 s).
- **Captions** write in with the pen (0.6-0.8 s).
- A dotted route between vignettes reveals as the next stop is named.
- Slow and soft: no bounces, no snaps, no fast moves. After the last word, everything rests.

## 6. Signature moves, and the lines they suit

- **Vignettes on a walk**: washes joined by a dotted pen path (template `vignettes`). Suits: a day's route,
  "first we…, then…", three places.
- **Painted horizon**: a sky band blooms, then a land band, then small drawings appear on the line. Suits: a view,
  arriving somewhere, a landscape.
- **Still life**: one larger wash with a cup, a bowl or a plate inked over it, a caption with the price or name.
  Suits: food, a café, a souvenir.
- **Painted map**: land and sea washes, the route inked on, stops circled. Suits: getting around, where things are.

## 7. Mistakes to avoid

- Hard vector shapes or solid fills: every colour area is a wash.
- Too many pigments or saturated colours: two or three soft ones.
- A drawing that does not match the place (a classical bank for a Japanese temple, a bus for a train): use
  `motion.py icon <name>` and pick the right one, or draw it in pen.
- Busy text: captions name the thing; the speaker says the rest.
- Washes appearing all at once at the start: each blooms on its own word.

## 8. Card layouts

- **9:16 edit**: the card plays above the speaker; keep captions out of the bottom 20% of the canvas.
- **16:9 edit**: use the whole canvas; a wide horizon suits it.
- **Full frame** (`mode: full`): the paper is the frame; keep the 9:16 safe zone (10% each side, 12% top, 20%
  bottom) free of text.

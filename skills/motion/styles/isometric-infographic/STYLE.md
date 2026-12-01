# Isometric infographic

A clean technical illustration in true isometric (30° axes, no perspective): solid blocks with three flat shades,
standing on pale tiles over a faint isometric grid, with crisp labels. Numbers become heights; systems become
blocks and flows laid out on the ground. It reads as precise and modern, like a product or business explainer.

## 1. What makes it this style

- **True isometric** (`K.P(gx, gy, z)`): x runs right-down, y runs left-down, z goes straight up; one unit is
  `K.u` px. Never perspective, never a tilted 2D chart.
- **Three shades per colour** (`K.block`): top lightest, left face mid, right face dark. No outlines except a thin
  light edge on top faces, no gradients, no shadows.
- **Blocks grow to their values** (`K.extrude`), on tiles or a platform (`K.slab`).
- **Flows on the ground** (`K.flow`): arrows lying in the plane, drawn on.
- **Crisp sans labels** (Space Grotesk 700 for values, 500 small capitals for notes); values above their blocks, names
  on the floor in front of them, or on leader lines (`K.tag3`) when space is tight.

What it is not: not a 3D render with lighting and reflections, not a cartoon city, not a flat bar chart.

## 2. Ground and layout

- `K.plane()` first (ground and grid, marked `data-ground`; the art layer).
- Place things in grid units, then `K.isoFit(points, 0.84)` to scale and centre them on the card (include the
  tops and the labels' spots in the points).
- A row along the diagonal (k, -k) reads level on screen: use it for side-by-side columns (template `columns`). A row
  along x or y runs downhill: use it for a flow or a sequence going "into" the picture.
- Layouts: **columns** (amounts, growth); **a stack** of slabs (layers of a system, costs adding up); **a
  floor plan** of blocks joined by flows (how a business or a process is laid out); **one big block with parts**.

## 3. Colour

| Name | Top / left / right | Use |
|---|---|---|
| blue | `#A9C1FB` / `#5B86F5` / `#3557C4` | the default for things |
| orange | `#FFCB9E` / `#F98A3D` / `#D2661B` | the one that matters (the latest, the biggest, "you") |
| teal | `#93E1D2` / `#2BB39A` / `#1C8572` | good, growth, money in |
| red | `#FBB1A9` / `#EF5A4B` / `#C23A2D` | loss, cost, risk |
| slab | `#FFFFFF` / `#E4E9F0` / `#CBD3DE` | tiles and platforms |
| ink / muted | `#1F2937` / `#6B7280` | labels, flows |

One accent per clip; the rest blue or grey.

## 4. Type

- Values: Space Grotesk 700, 42-56 px, ink. Units and names: 500 or 700 capitals, 24-34 px, muted, tracked.
- A takeaway line at the top centre (50-56 px) when the clip has a word for it ("4x in 3 months").

## 5. How things move

- **Extrude**: a block rises from its tile on its word (0.7-0.9 s, `power3.out`); its value rises in after 0.4 s.
- **Tiles** fade in just before their block; **flows** draw along the ground (0.4-0.6 s).
- **Stack**: slabs drop onto each other one per word.
- Precise and calm: no bounce, no wobble, no camera moves. After the last word, everything holds.

## 6. Signature moves, and the lines they suit

- **Columns** (template `columns`). Suits: growth month by month, comparing amounts, before and after.
- **Layer stack**: slabs stacking up, each labelled. Suits: costs adding up, layers of a system, a tech stack.
- **Floor plan with flows**: blocks for places (warehouse, store, customer) joined by arrows on the ground. Suits:
  how a business works, supply chains, where the money goes.
- **The odd one out**: a grid of small grey blocks with one orange block rising high. Suits: "1 in 10", standing
  out, the exception.

## 7. Mistakes to avoid

- Perspective, tilted axes or rotated 2D shapes: everything goes through `K.P`.
- Labels hidden behind blocks: put values above tops, names on the floor in front, or use leader lines.
- Heights that do not match the numbers: height = value / max × the tallest height.
- More than one accent, or rainbow colours.
- A scene that sits small in the middle: fit it with `K.isoFit`.

## 8. Card layouts

- **9:16 edit**: the card plays above the speaker; keep labels out of the bottom 20% of the canvas (fit with a
  little negative `dy`).
- **16:9 edit**: use the whole canvas.
- **Full frame** (`mode: full`): stack things vertically (a layer stack suits it); keep the 9:16 safe zone (10%
  each side, 12% top, 20% bottom) free of labels.

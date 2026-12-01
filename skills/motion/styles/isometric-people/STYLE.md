# Isometric people

A small 3D world in true isometric view, rendered on the GPU with three.js: low-poly people, houses, shops and banks
standing on a tile, soft shadows, things that pop up, people who walk, and coins or parcels flying between them.
White pills pin names to things. It turns "who gives what to whom" into a toy town the viewer reads in a glance.

## 1. What makes it this style

- **A real 3D scene** (`K.stage`): an orthographic camera at the isometric angle, a sky/ground light and a sun with
  soft shadows. Nothing is drawn in perspective; parallel lines stay parallel.
- **A tile for the ground** (`K.tile`), thick edged, in sand; everything stands on it.
- **Low-poly things** with flat shading: `K.person` (legs, body, arms, round head, hair), `K.house`, `K.shop`,
  `K.bank`, `K.tower`, `K.prop` (a box: a desk, a counter), and the things that move: `K.coin`, `K.parcel`, `K.note`.
- **Pills pinned to things** (`K.label3`): white with ink text, red for a loss or a cut; they follow what they label.
- **Bouncy arrivals** (`K.arrive`, back-out) and **arcs** (`K.toss`) for anything that changes hands.

What it is not: not a flat icon diagram, not a map, not a cartoon with faces and speech. No perspective camera, no
textures, no realistic people.

## 2. Ground and layout

- `K.stage({ view, lift, pan })` first (it is the ground: the canvas sits in a `data-ground` wrapper and is not
  measured; the checks measure a box around every visible thing). `view` is how many world units fit top to bottom
  (6-9), `lift` raises the centre so standing things sit in the middle (0.5-1).
- `K.tile(w, d, { noInk: true })` under everything.
- Place by screen position, not world axes: in the template, `at(u, v)` gives a world [x, z] for u left to right
  and v toward the viewer. A row of 2-4 things from u -3.3 to 3.0 reads like a sentence.
- Keep 2-4 named things, a crowd of 0-3 people at each. Keep every thing and its landing point on the tile.
- Layouts: **a hand-off** (A → middle → B: template `transfer`); **two sides** (a shop and its customers, money one
  way and a parcel the other); **a street** (several shops along the row, one lit by its label); **growth** (towers
  rising with `K.arrive` as numbers are said).

## 3. Colour

| Use | Hex |
|---|---|
| background | `#F3EFE6` |
| tile top / edge | `#EADFC8` / `#D6C7A6` |
| you / the main person | orange `#F15A22` |
| others | blue `#3B82F6`, green `#10B981`, purple `#8B5CF6` |
| banks and offices | blue roof, white columns |
| homes | red roof `#C2553B` |
| coin / note / parcel | `#F5C542` / `#86C27A` / `#C8955B` |
| a loss, a fee, a cut | red pill `#EF4444` |

## 4. Type

- Nunito 800 in the pills, 32-38 px; ink on white, white on red.
- Short labels: "You", "Bank", "Family", "In minutes", "− fee", "₱5,000". No sentences in the scene.

## 5. How things move

- **Arrive** on the word that names them (0.5 s, back-out); a crowd arrives 0.1 s apart.
- **Toss** whatever changes hands in an arc (0.8-0.9 s) that starts 0.3 s before the word for where it lands.
- **Walk** a person to a new spot (`K.walk`, legs and arms swing, 1-2 s) when the line says they go somewhere.
- **Hold** a thing floating over a place (`K.hold`) for what is kept or waiting; **raise** an arm (`K.raise`) for a wave
  or a hand-over.
- Pills pop 0.1-0.15 s after their thing. The camera never moves.

## 6. Signature moves, and the lines they suit

- **The hand-off** (template `transfer`): you → the middle → them, the middle keeps a small one under a red pill.
  Suits: remittances, fees, middlemen, delivery apps, "where your money goes".
- **Trade**: a coin one way, a parcel the other, between a shop and a person. Suits: buying and selling, a small
  business, online orders.
- **The street**: shops arrive along the row, the one the line is about gets its pill. Suits: "in my town", choosing
  where to buy, a market.
- **Growing**: towers rise one by one with their numbers. Suits: growth, savings, more customers.

## 7. Mistakes to avoid

- Things or landing points off the tile; a coin landing inside a building or behind people where it can't be seen.
- Pills on top of each other: a second pill for the same place goes beside it, not above its label.
- Too many things: more than 4 places or 6 people becomes noise at phone size.
- Using a world axis as "left to right": x runs down-right on screen; place with `at(u, v)`.
- Moving the camera, perspective, or bright saturated grounds.

## 8. Card layouts

- **9:16 edit**: the card plays above the speaker; keep pills out of the bottom 20% (nothing below y 560 on a 720 canvas
  except the tile's edge).
- **16:9 edit**: use the whole canvas; `view` 6.5-7.
- **Full frame** (`mode: full`): stack the row as a column (u small, v from -3 to 3) and keep the 9:16 safe zone free
  of pills.

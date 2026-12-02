# Pop art

A single comic-book panel blown up big. Flat primaries with Ben-Day dots, heavy black outlines, speed lines, a
jagged burst for the shock, a yellow caption box for the narrator and a balloon for the voice, all in tall comic
capitals. Everything lands with a punch. It is loud, funny and impossible to scroll past.

## 1. What makes it this style

- **One panel, one shock.** The line is staged as a comic moment: a caption sets it up, a burst delivers the
  number or the word, a balloon says the reaction.
- **Flat colour, Ben-Day dots, black outlines.** Every shape has a thick black line and a hard offset shadow.
- **Speed lines** radiate from the burst (`K.panel(bg, { lines: [x, y] })`).
- **Comic capitals** (Bangers) with a black outline.
- **Punches.** Things arrive with an overshoot and a little shake (`K.punch`).

What it is not: not a meme with Impact text over a photo, not a manga page, not a soft cartoon. No gradients,
no thin lines.

## 2. Ground and layout

- `K.panel(bg, opt)` first: a flat colour with Ben-Day dots and a black frame; `opt.lines` adds speed lines from
  a point (put it at the burst). It makes `K.art`, where the burst and balloons go.
- Layouts:
  - **the shock**: caption top left, an icon badge under it, the burst off centre, a balloon bottom right
    (template `shock`);
  - **two panels**: the frame split by a thick black gutter, before and after;
  - **the reaction**: a balloon big in the middle, the caption above it.
- Keep 50-80 px inside the frame. The burst at radius 220-260 px on a 1280x720 card.

## 3. Colour

| Colour | Use |
|---|---|
| blue `#1C6DD0`, red `#E8202A`, pink `#FF8FB1`, cyan `#3FC8F2` | the panel |
| yellow `#FFD400` | the burst and the caption box |
| red | the shock word inside the burst |
| white `#FFFFFF` | balloons, badges |
| black `#111111` | every outline, shadow and balloon word |

One panel colour per clip; the burst stays yellow with red type unless the panel is yellow or red.

## 4. Type

- Bangers, always capitals. 160-190 px in the burst (1-6 characters reads best); 52-62 px in balloons; 50-58 px
  in the caption box.
- Words a comic would use: "+20%!", "WHAT?!", "IN JUST ONE MONTH!".

## 5. How things move

- The burst punches in (`K.punch`): from 1.35-1.6x scale with a turn, settles with `back.out` in 0.32 s, then a
  short shake. Start the burst's shape and its text 0.04 s apart.
- The caption slams in from the side (`K.slam`, a 50 px slide, 0.25 s).
- Balloons pop from their tail (`K.speak`) on the word they carry.
- Badges punch in a beat after the caption. Everything else holds still.

## 6. Signature moves, and the lines they suit

- **The shock burst** (template `shock`). Suits: a price jump, a big number, "you won't believe".
- **Narrator box**: a caption that sets the scene ("MEANWHILE...", "ONE MONTH LATER"). Suits: time jumps, setups.
- **The reaction balloon**: a large balloon with the punchline. Suits: a quote, the kicker.
- **Split panel**: two halves, before and after. Suits: comparisons, then vs now.

## 7. Mistakes to avoid

- A punch so big the burst leaves the panel: keep its start scale at 1.35-1.6.
- Captions sliding in from off the canvas: the slam is short and starts inside the panel.
- More than one shock per panel: one burst.
- Thin outlines or soft shadows: lines are 8-14 px black, shadows are hard offsets.
- Lower-case or long text: comics shout in a few words.

## 8. Card layouts

- **9:16 edit**: the card plays above the speaker; keep the balloon and burst out of the bottom 20% of the canvas.
- **16:9 edit**: use the whole panel.
- **Full frame** (`mode: full`): keep the 9:16 safe zone (10% each side, 12% top, 20% bottom) free of words.

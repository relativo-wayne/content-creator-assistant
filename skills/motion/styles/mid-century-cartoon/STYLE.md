# Mid-century cartoon

The modern cartoon of the 1950s: flat shapes in a period palette (turquoise, mustard, coral, olive on cream),
colour printed a little off the ink line, starbursts and boomerangs, and simple geometric characters who snap
from pose to pose instead of moving smoothly. The ink line "boils", redrawn a few times a second like hand-drawn
animation. It is playful and punchy: a fact lands like a gag.

## 1. What makes it this style

- **Off-register colour** (`K.toon`): every fill sits a few px off its ink line, like a cheap print run.
- **The boil**: every ink line wobbles slightly and redraws 8 times a second (automatic with `K.backdrop()`).
- **Period shapes**: starbursts (`K.burst`), sparkles (`K.sparkle`), boomerangs, kidney shapes.
- **Geometric characters** (`K.person`): oval head, trapezoid body, stick limbs, dot eyes. Poses: stand, point,
  cheer, shrug, switched with `K.pose` (pose to pose, no in-betweens).
- **Chunky rounded type** (Fredoka 700) with a coral drop, ribbon banners (`K.banner`), speech bubbles (`K.bubble`).

What it is not: not modern flat vector, not anime, not a meme template, not rubber-hose 1930s. No gradients, no
3D, no smooth tweening on characters.

## 2. Ground and layout

- `K.backdrop()` first (cream, grain and a big pale shape, marked `data-ground`; starts the boil).
- Layouts: **fact and reaction** (a starburst with the number, a character reacting: template `fact`); **before
  / after** (the same character in two poses with an arrow); **a little scene** (a character with one prop: a
  wallet, a phone, a shop sign drawn with `K.toon` or an icon); **a list of gags** (up to 3 bursts in a row).
- Characters 300-450 px tall; the main shape 350-450 px across. Fill the card; keep a clear silhouette.

## 3. Colour

| Name | Hex | Use |
|---|---|---|
| cream | `#F4E9D2` | the ground |
| ink | `#2B2321` | every line, the number |
| mustard | `#E3A72F` | starbursts, the headline thing |
| coral | `#E66B4F` | banners, the drop under titles, warnings |
| turquoise | `#3FA7A3` | the character's shirt, bubbles' shadow, calm things |
| olive | `#8A9A3B` | plants, money, a second character |
| white / skin | `#FFF8EC` / `#F2C9A0` | bubbles, sparkles / faces |

Keep the character's colours the same in every clip of a video: it is the recurring motif.

## 4. Type

- Fredoka 700: the number 100-130 px in a burst; titles 60-80 px with the coral drop (`K.say`); banners 44-56 px
  in white on coral; bubbles 40-48 px in ink.
- Short and punchy: "8/10", "want a business", "only 1 started!".

## 5. How things move

- **Boing**: shapes and banners arrive with squash and stretch (`K.boing`, about 0.4 s).
- **Hop**: characters jump in from a little below and land (`K.hop`).
- **Pose snaps**: a character's reaction is an instant pose change on the punchline word (`K.pose`).
- **Pop**: sparkles and numbers pop in after their burst.
- After the last word everything holds, but the line keeps boiling, so the hold is alive.

## 6. Signature moves, and the lines they suit

- **Fact and reaction** (template `fact`). Suits: a surprising number, "most people…, but only…".
- **The double take**: the character points, then snaps to a shocked pose as a second burst appears. Suits: a twist,
  a hidden cost.
- **Cheer**: the character cheers under a burst of the good number. Suits: a win, a saving, a result.
- **Gag row**: three small bursts in a row, each with an icon, popping on their words. Suits: three tips, three
  mistakes.

## 7. Mistakes to avoid

- Smooth, floaty character motion: characters hop and snap.
- Fills perfectly inside their lines: the offset is the look.
- Too many characters or props: one character, one or two things.
- Modern UI icons dropped in as they are: draw the prop with `K.toon` or put the icon inside a burst.
- Long text in banners or bubbles: a few words.

## 8. Card layouts

- **9:16 edit**: the card plays above the speaker; keep text out of the bottom 20% of the canvas (a character's
  feet can go there).
- **16:9 edit**: use the whole canvas.
- **Full frame** (`mode: full`): the burst at the top, the character below it; keep the 9:16 safe zone (10% each
  side, 12% top, 20% bottom) free of text.

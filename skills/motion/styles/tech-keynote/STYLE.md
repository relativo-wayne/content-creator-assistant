# Tech keynote

A launch-event slide. A near-black stage with soft coloured glows behind, one huge number or claim in a clean
geometric sans with a gradient running through it, a small eyebrow line above, quiet support text, glassy chips
with icons. Things rise out of a blur, numbers count up, colour shimmers through the hero. It feels calm,
premium and certain.

## 1. What makes it this style

- **One hero.** A single number or two-word claim, huge, with the stage's gradient running through it (`K.hero`).
- **Dark stage with glows.** Near-black and two soft radial glows (`K.dark({ glow })`: cool, warm or green).
- **Restraint.** An eyebrow (small spaced capitals), one support line, at most 2-3 chips. Lots of black.
- **Glass chips** (`K.chip`): an icon and 1-3 words in a pill with a hairline border.
- **Manrope**, 800 for the hero, 500 for the support line.

What it is not: not a busy dashboard, not a neon cyberpunk scene, not a slide with bullets; no outlines round
the hero, no lens flares, no boxes of light sweeping across.

## 2. Ground and layout

- `K.dark({ glow })` first.
- Layouts:
  - **the stat**: the eyebrow over the hero on the left, the support line and chips in a column to its right
    (template `stat`); the whole block centred on the card;
  - **the claim**: a 1-3 word hero centred, the eyebrow above, one support line below;
  - **before and after**: two numbers side by side, the old one grey, the new one in the gradient.
- The hero 200-280 px tall. Measure it at its final value and fix its width so counting does not shift it.

## 3. Colour

| Colour | Use |
|---|---|
| bg `#07080C` | the stage |
| gradients: cool (cyan → blue → violet), warm (orange → pink → violet), green (green → cyan → blue) | the hero and the glows |
| text `#F5F7FA` | support line, chip words |
| muted `#8B93A1` | eyebrow, small captions, an old number |

Pick one glow per clip. The chip icons take the gradient's first colour.

## 4. Type

- Manrope 800, 200-280 px for the hero, tracking -0.04 em; 800 capitals at 28-32 px, tracking 0.22 em for the eyebrow;
  500 at 44-50 px for the support line; 600 at 34 px in chips.
- The hero is a number with its unit ("80%", "20 min", "₱999") or 1-3 words.

## 5. How things move

- Everything rises out of a blur (`K.blurIn`): 24 px up, blur 18 px to 0, 0.8 s `power3.out`.
- The hero counts up to its value (`K.count`, 1.0 s) as it appears, then the gradient shimmers through it once
  (`K.shimmer`, 1.4 s).
- Order: eyebrow, hero, support line, chips 0.12 s apart. Slow and smooth; nothing bounces.

## 6. Signature moves, and the lines they suit

- **The stat** (template `stat`). Suits: a spec, a launch number, "charges to 80% in 20 minutes".
- **The claim**: one huge word in the gradient. Suits: a product name, "faster", a one-word verdict.
- **Old vs new**: the old number grey, the new one counts past it in the gradient. Suits: upgrades, improvements.
- **Chip row**: three chips appear one by one under a hero. Suits: features, what is included.

## 7. Mistakes to avoid

- A box of light swept over the hero: the shimmer moves the gradient inside the letters.
- The hero shifting sideways as it counts: fix its width at the final value.
- More than one glow colour set, or bright backgrounds.
- Crowding: one hero, one line, a few chips.
- Fast, bouncy motion: keynote motion is slow and smooth.

## 8. Card layouts

- **9:16 edit**: the card plays above the speaker; keep the side-by-side stat layout (a stack under the hero is too
  narrow to fill the card) and keep it out of the bottom 20% of the canvas.
- **16:9 edit**: use the whole stage.
- **Full frame** (`mode: full`): keep the 9:16 safe zone (10% each side, 12% top, 20% bottom) free of text.

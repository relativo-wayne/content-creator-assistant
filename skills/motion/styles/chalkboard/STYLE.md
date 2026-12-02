# Chalkboard

A teacher at a classroom slate, working it out in front of you. Dark green board, chalk with a dry grainy
edge, hand lettering, faint smudges where the board was wiped. Sums are written out, answers get a ring round
them, arrows show what leads where. It feels patient and familiar, like a lesson you can follow.

## 1. What makes it this style

- **Chalk, not ink.** Every line and letter carries the chalk grain (the `#chalk` filter `K.slate()` makes):
  dry edges, a little broken, never a clean vector line.
- **Written and drawn as it is said.** Words are written left to right at a hand's pace (`K.write`), lines and
  icons are drawn (`K.chalkDraw`), a ring is drawn round the answer (`K.ringAround`).
- **Working it out.** The style suits arithmetic, a small sum, a rule, a before and after: the board shows the
  steps, then the answer is marked.
- **Hand lettering** in Caveat, sentence case or lower case, a few words at a time.

What it is not: not a whiteboard (white ground, marker colours, a marker tip), not a slide with typed text, not
a blackboard texture behind ordinary graphics.

## 2. Ground and layout

- `K.slate()` first: the green board, smudges and a wooden frame. It makes `K.chalkLayer`, where every chalk
  line goes.
- Layouts:
  - **a sum** across the middle: terms, operators and the result on one line, the result ringed (template `sum`);
  - **a title and its working**: a short underlined heading, 2-3 written lines below it;
  - **cause and effect**: two drawings joined by a chalk arrow, each with a word;
  - **a list** of up to 4 lines, each ticked or underlined as it is said.
- Keep 80-180 px from the frame. When the sum is wide, shrink it to fit (the `sum` template's fit loop) rather
  than run it into the frame.

## 3. Colour

| Chalk | Use |
|---|---|
| white `#F2F0E6` | every word and line by default |
| yellow `#F4D35E` | the answer, the ring round it, the result |
| pink `#F29CB0` | a warning, a "but", a cross-out |
| blue `#9CCBEA` | a second thing being compared, a note in the margin |
| green `#B8E0A0` | a tick, "yes", what works |

White plus one coloured chalk per clip reads best; two at most.

## 4. Type

- Caveat 700, 64-110 px for the working; 140-200 px for one big number; Caveat 500, 40-48 px for small notes.
- `K.chalkText` pads the glyphs so the wipe does not clip their tails: use it for every word.
- Numbers as numerals ("₱120,000", "12 months"), words short. The board holds the working, not the sentence.
- Caveat has no ₱ glyph: the browser falls back to another face for it. That reads fine at sum sizes; for a
  hand-drawn look, draw the sign as a small chalk path before the digits.

## 5. How things move

- Writing: `K.write` wipes left to right, about 0.25 s plus the width over 900 px/s, capped at 1.1 s. For a sum,
  write each term in 0.3-0.5 s: thin chalk on a dark board changes few pixels, and slow writing can fail the
  moves check.
- Lines and icons: `K.chalkDraw` (steady, no easing), 0.4-0.8 s.
- When a piece of chalk lands (a dot, a small mark, a tick), `K.tap` gives it a small settle.
- Each piece starts 0.1 s before its word. One hand: stagger pieces 0.2-0.4 s.
- The ring and the underline come last, on the answer's word.
- Nothing slides or bounces; after the last word the board holds.

## 6. Signature moves, and the lines they suit

- **The sum**: terms written in turn, an equals sign, the result in yellow, ringed (template `sum`). Suits:
  "if you save X a month, in Y months that is Z", any arithmetic.
- **Underline the rule**: one line written large, underlined twice. Suits: a principle, a rule of thumb.
- **Arrow to the result**: a drawing, a chalk arrow, the result. Suits: cause and effect, "this leads to that".
- **Cross it out**: a wrong belief written, a pink line through it, the right one below. Suits: myths, corrections.

## 7. Mistakes to avoid

- Clean vector lines or typed text without the chalk filter.
- Text that pops or fades in: chalk is written.
- Too many colours: white plus one, two at most.
- The sum running into the wooden frame: fit it.
- Letters with clipped tails: use `K.chalkText`, which pads them, and keep the filter region it sets.
- Thin rings and hairline strokes: a ring is 8-10 px of chalk, or it disappears at phone size.
- The sum floating in the top third with an empty board below: centre the working on the board.

## 8. Card layouts

- **9:16 edit**: the card plays above the speaker; keep writing out of the bottom 20% of the canvas.
- **16:9 edit**: use the whole board inside the frame.
- **Full frame** (`mode: full`): the slate is the frame; keep the 9:16 safe zone (10% each side, 12% top, 20%
  bottom) free of writing.

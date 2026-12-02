# Red paper-cut

Festive designs cut from one sheet of red paper and laid on a cream card, the way window cuttings are made for
the New Year. Shapes are symmetrical (cut folded), with scalloped edges and small cut-out holes, and each cut-out
casts a soft shadow on the card behind. Things unfold open from their fold line or drift down and settle. It
feels warm, celebratory and handmade.

## 1. What makes it this style

- **Cut from red paper.** Every shape is one red piece with holes cut through it (`K.rosette`, `K.scroll`,
  `K.banner`), on the `K.cuts` layer, which casts a soft shadow (`#lift`).
- **Symmetry.** Medallions, scrolls and banners are mirrored, as if cut from folded paper.
- **Icons as paper strips** (`K.cutIcon`): a thick red line icon, set in the open centre of a rosette.
- **Serif lettering** (DM Serif Display): cream on red in banners, deep red on the card.

What it is not: not a Chinese-restaurant cliché with dragons and gold gradients, not a flat vector with outlines,
not origami; no photos, no gradients, no colours beyond the red family and a touch of gold.

## 2. Ground and layout

- `K.card()` first: cream with fibre; it makes `K.cuts`.
- Layouts:
  - **the medallion**: a big rosette in the centre with an icon in its open middle and a banner under it, a
    smaller rosette on each side with its caption and a scroll ornament (template `medallion`);
  - **a banner headline**: one wide banner across the middle, scrolls at its ends;
  - **a row of rosettes**: 3-4 small medallions, each with an icon and a caption, for a list.
- Keep it symmetrical about the vertical centre. The main rosette 170-210 px in radius.

## 3. Colour

| Colour | Use |
|---|---|
| cream `#F6ECD9` | the card |
| red `#C8102E` | every cut-out |
| deep `#9E0B22` | banner tails, a second layer under the first |
| gold `#D9A441` | a small accent (a coin, a centre dot); sparingly |
| ink `#5A0F18` | captions on the card |

## 4. Type

- DM Serif Display, 52-64 px in banners (cream on red), 40-48 px for captions (`K.caption`, deep red on cream).
- Words short and warm: "Red envelopes", "money", "good luck".

## 5. How things move

- Cut-outs unfold from their vertical fold line (`K.unfold`: scaleX from 0, 0.6 s, a small overshoot).
- Side pieces drift down and settle with a little swing (`K.drift`, 0.8 s elastic).
- Captions rise into place (`K.rise`).
- Order: the medallion, its icon 0.15 s later, the banner 0.3 s later; side pieces on their words.

## 6. Signature moves, and the lines they suit

- **The medallion** (template `medallion`). Suits: a tradition, a holiday, a blessing with its parts.
- **Unfold the banner**: one banner unfolds with the key words. Suits: a greeting, a title, a wish.
- **Drifting tokens**: small rosettes drift down one by one, each with an icon. Suits: gifts, wishes, a list.

## 7. Mistakes to avoid

- An icon on solid red: icons sit in a rosette's open centre, where the cream shows through.
- Asymmetric layouts: the cut is folded.
- Outlines, gradients or extra colours.
- Too many pieces: 1 main medallion and 2 side pieces is plenty.
- Hard drop shadows: the lift is soft.

## 8. Card layouts

- **9:16 edit**: the card plays above the speaker; stack the side pieces above and below the medallion and keep
  captions out of the bottom 20% of the canvas.
- **16:9 edit**: use the whole card.
- **Full frame** (`mode: full`): keep the 9:16 safe zone (10% each side, 12% top, 20% bottom) free of words.

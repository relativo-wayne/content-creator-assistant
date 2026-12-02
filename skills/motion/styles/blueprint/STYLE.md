# Blueprint

A technical drawing in white line on deep blue paper with a fine grid. Objects are drawn as clean outlines,
measured with dimension lines (extension lines, arrowheads, the measure in the middle), explained with callouts on
leader lines, and signed off in a title block. Lettering is a draughtsman's hand. It feels precise, considered
and a little nerdy: the line is being engineered.

## 1. What makes it this style

- **White line on blue.** Everything is an outline in one thin weight (`K.part`, `K.bpLine`, `K.bpRect`,
  `K.bpCircle`); no fills.
- **Measured.** Dimensions (`K.dim`) carry the numbers: "an arm's length", "90°", "60 cm", in yellow.
- **Called out.** Callouts (`K.callout`) put a dot on a part and run a leader line out to a short note.
- **The sheet.** A fine and a major grid, a double border, a title block bottom right (`K.blueprint({ title })`).
- **Draughtsman's lettering** (Architects Daughter), lower case, small and neat.

What it is not: not a 3D render, not a CAD screenshot, not a sketch on paper; no colour fills, no shadows.

## 2. Ground and layout

- `K.blueprint({ title })` first: the paper, the grids, the border and the title block.
- Layouts:
  - **the spec**: one object in the middle, 2-4 marks (callouts and dimensions) around it, each on its word
    (template `spec`);
  - **an exploded view**: an object and its parts spread out, each part called out;
  - **plan and elevation**: two views of the same thing side by side.
- The object 280-420 px across. Notes sit clear of the object on leader lines, left and right.

## 3. Colour

| Colour | Use |
|---|---|
| paper `#1B4F8A` | the ground (grid lines `#2C64A3`) |
| line `#EAF2FF` | every outline and note |
| yellow `#FFE08A` | dimensions and their measures |
| red `#FF8A80` | a correction, a warning, "wrong" |
| faint `#5E8FC6` | hidden lines, construction lines |

## 4. Type

- Architects Daughter, 30-38 px for notes and measures, 26 px in the title block; 60-90 px for one big measure.
- Notes are short and lower case ("top at eye level", "elbows at 90°"). Measures use their units.

## 5. How things move

- Lines are drafted (`K.draft`): drawn at a steady speed, no easing, 0.6-1.0 s for an object.
- Words are lettered left to right (`K.letter`), about 0.2 s plus the width over 900 px/s.
- A mark (`K.mark`) drafts its lines, then letters its words 0.35 s later.
- The object first, then each mark on its word. Nothing pops or bounces.

## 6. Signature moves, and the lines they suit

- **The spec sheet** (template `spec`). Suits: how something should be set up, the right measurements.
- **Dimension the claim**: a dimension line grows across and the measure appears. Suits: sizes, distances, "X wide".
- **Exploded view**: parts slide apart and get labelled. Suits: what is inside, how it is built.
- **Red correction**: a wrong measure struck through in red, the right one lettered beside it. Suits: myths.

## 7. Mistakes to avoid

- Fills, thick lines or colour on the object: it is white outline only.
- Notes laid over the object: run a leader line out to clear space.
- Too many marks: 2-4 per clip.
- Measures without units, or long notes.
- Easing on drafted lines: a draughtsman's line is steady.

## 8. Card layouts

- **9:16 edit**: the card plays above the speaker; keep notes out of the bottom 20% of the canvas (the title block
  moves up or is left out).
- **16:9 edit**: use the whole sheet.
- **Full frame** (`mode: full`): keep the 9:16 safe zone (10% each side, 12% top, 20% bottom) free of notes.

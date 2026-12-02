# Ukiyo-e

A Japanese woodblock print of the Edo landscape kind: flat areas of colour, each printed from its own carved block,
held together by a black key line; skies that fade from deep blue (bokashi); seas of patterned waves; bands of
mist that cut across the view; a title in a framed cartouche and a red seal. Every piece of the picture is
"printed" onto washi as its word is said.

## 1. What makes it this style

- **Flat colour blocks with a black key line** (`K.block`, `K.key`, `K.mountain`): no shading except the grade of
  a bokashi; the block edges are soft and a touch uneven, like ink pressed from wood.
- **Graded skies and seas**: `K.bokashi` (deep at the top, fading down), `K.waves` (rows of wave scales).
- **Mist bands** (`K.mist`) with squared, stepped ends crossing the view, used to divide near and far.
- **Washi paper** with grain and fibres, inside the print's double border (`K.washi()`).
- **Cartouches and a seal** for the words (`K.cartouche`, `K.seal`): Shippori Mincho 800, ink on cream or white.
- **A view, not a diagram**: the facts are placed in the scene (a height mark beside the peak, a town on the
  horizon, a cartouche by the thing it names).

What it is not: not anime, not a samurai cartoon, not photo-real, not a modern flat infographic with a Japanese
font. No characters acting, no glossy gradients, no drop shadows.

## 2. Ground and layout

- `K.washi()` first (paper and border, marked `data-ground`, and the print layer).
- Compose like a print: a low horizon (sea or land at the bottom fifth), the main subject large and off-centre,
  the title cartouche top-left with the seal beside it, facts in cartouches near what they describe.
- Layouts: **a landmark view** (template `landmark`); **a coast** (waves rolling in from one side, a boat or a
  town on the shore); **a road** (a path winding back into the view, small figures or stations along it);
  **seasons** (the same view printed again in a second palette: blossom pink, autumn ochre, winter white).
- Fill the print: the subject spans at least 60% of the width; mist and sea reach the border.

## 3. Colour

| Block | Hex | Use |
|---|---|---|
| sumi (key) | `#1C1B1A` | key lines, cartouche frames, text |
| bero (Prussian blue) | `#1F3F73` | sky tops, the sea, the mountain |
| indigo / pale | `#5E7FA8` / `#A9BCD0` | far hills, mist shadows, lighter water |
| vermilion | `#C8452D` | the seal, the one mark that matters (a height, a route) |
| rose | `#E3B4A0` | mist bands, dawn |
| ochre / moss | `#C99A4B` / `#6F7F45` | roofs, earth, fields, autumn |
| snow / cream | `#F7F1E2` / `#F3E7B8` | snow caps, cartouche fill |

## 4. Type

- Shippori Mincho 800, 40-52 px in cartouches; numbers with their units ("3,776 m", "1 hour").
- Short: a name, a number, a place. Titles horizontal; a vertical cartouche only for 1-4 letters.
- No free-floating text: every word sits in a cartouche or on the seal.

## 5. How things move

- **Press**: a block lands with a quick settle of a few px into register (`K.press`, 0.3-0.4 s).
- **Pull**: a graded sky is wiped down, a sea rolls in from the side (`K.pull`, 0.6-0.8 s).
- The order of a print: sky → main subject → sea → mist → cartouches and seal, all on the first word, then each
  fact on its own word.
- Quiet: nothing bounces or spins. After the last word the print holds; at most the mist drifts a few px.

## 6. Signature moves, and the lines they suit

- **Landmark with facts**: the subject printed, a vermilion mark for its size, facts in cartouches (template
  `landmark`). Suits: how tall, how old, how far, "you can see it from…".
- **The great wave**: a sea of wave scales rising at one side, a small boat or town opposite. Suits: weather,
  danger, the power of nature, a rough trip.
- **The road of stations**: a path into the distance with cartouches at each stop. Suits: a route, a pilgrimage,
  stages of something.
- **Seasons**: the same view reprinted in another palette as the season is named. Suits: when to go, changes
  over a year.

## 7. Mistakes to avoid

- Gradients or shading on anything but skies and seas.
- Missing key lines on the main subject: the black line is what makes it a print.
- Text without a cartouche, or long text: a cartouche holds a few words.
- Modern icons dropped on the scene as they are: cut them as key blocks on a fan (`K.fan`) or draw the thing.
- Everything pressed at once: the print builds in its order, then fact by fact on the words.

## 8. Card layouts

- **9:16 edit**: the card plays above the speaker; keep cartouches out of the bottom 20% (the sea can sit there).
- **16:9 edit**: the classic landscape print; use the whole canvas.
- **Full frame** (`mode: full`): a tall print (a waterfall, a tower, a mountain road); keep the 9:16 safe zone
  (10% each side, 12% top, 20% bottom) free of cartouches.

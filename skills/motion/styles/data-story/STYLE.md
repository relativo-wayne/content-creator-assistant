# Data story

One clean chart in the manner of a good news graphic: the takeaway written as the headline, light gridlines, a
single series in the accent colour, everything else grey, and a few call-outs on the points that matter. The line
draws on as the numbers are said, so the viewer follows the story of the data, not a dashboard.

## 1. What makes it this style

- **One chart, one point**: a line (`K.series` + `K.reveal`) or bars (`K.bars`), never both, never a dashboard.
- **The headline says the finding** (`K.headline`): "My followers in 2025", "Rent doubled since 2019". A grey
  line under it says what is measured.
- **Quiet scaffolding**: light gridlines and grey tick labels (`K.frame`), 3 ticks at most, no chart border.
- **One accent** (`#E4572E`) for the series or bar that matters; comparison series in grey or the second colour.
- **Call-outs** (`K.callout`): a dot on the point, a short leader, the number in bold, a few words of note.

What it is not: not a spreadsheet (that is Spreadsheet), not an isometric chart, not an infographic poster with
icons everywhere, not a stock-ticker look with glows.

## 2. Ground and layout

- `K.page()` first (white, marked `data-ground`; the art layer).
- Headline top-left (x 80, y 40); plot area about x 170-1180, y 200-590 on a 1280x720 card; the x labels under it.
- Scale: from 0 for amounts (`K.nice(max × 1.08)` for the top); a line chart of rates may start elsewhere, said
  in the sub-line.
- Layouts: **trend** (one line, call-outs on start, middle, end: template `trend`); **ranking** (horizontal or
  vertical bars, the one that matters in the accent); **two lines** (mine vs average: accent vs grey, labelled at
  their ends); **one big number with a sparkline** under it.

## 3. Colour

| Role | Hex |
|---|---|
| background / ink | `#FFFFFF` / `#1A1A1A` |
| muted text, ticks | `#80868B` |
| gridlines | `#E8EAED` (baseline `#C9CDD1`) |
| accent (the story) | `#E4572E` |
| second series | `#2E86AB` |
| other bars and lines | `#B8BDC2` |

## 4. Type

- IBM Plex Sans 700: headline 42-50 px, call-out numbers 40-56 px (the last one biggest). 400: sub-line 24-28 px,
  ticks and x labels 22-26 px, notes 22 px.
- Numbers formatted the way they are said ("10,000", "₱25K", "8.7%"); scale ticks short ("6K").

## 5. How things move

- On the first word: the headline rises in, the gridlines and labels fade in (0.4 s).
- **Reveal**: the line draws left to right up to the point being said (`K.reveal`, 0.6-0.9 s), area fill with it.
- **Call-out**: the dot pops, the number rises in, as its word lands (`K.showCallout`).
- Bars grow from the baseline, one per word (`K.grow`).
- Calm and exact: no bounces, no camera moves. After the last word the chart holds.

## 6. Signature moves, and the lines they suit

- **Trend with call-outs** (template `trend`). Suits: growth over a year, prices over time, before and after.
- **Mine vs everyone**: the accent line against a grey average, labelled at their ends. Suits: "compared to most
  people", beating or trailing a benchmark.
- **The ranked bar**: grey bars with one in the accent, sorted. Suits: "the most expensive", "where I rank".
- **The gap**: two points connected by a bracket with the difference written beside it. Suits: how much more,
  how much it dropped.

## 7. Mistakes to avoid

- Made-up data points: every value comes from the line or the brief; when only a few values are said, chart only
  those (or a smooth path between them, said in the sub-line as "approx.").
- A truncated axis that exaggerates (bars must start at 0).
- Legends, 3D, gradients, many colours.
- Call-outs on every point: two to four.
- A headline that only names the chart ("Followers"): say what happened.

## 8. Card layouts

- **9:16 edit**: the card plays above the speaker; keep call-outs and x labels out of the bottom 20% (plot area up
  to y 560).
- **16:9 edit**: use the whole canvas.
- **Full frame** (`mode: full`): headline at the top, the chart in the middle; keep the 9:16 safe zone (10% each
  side, 12% top, 20% bottom) free of text.

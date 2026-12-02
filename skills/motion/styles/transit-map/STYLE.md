# Transit map

A route drawn as a metro diagram: thick coloured lines that only run straight or at 45°, rounded at the bends,
station ticks and white interchange rings, names in a bold signage face, line badges, and a train that rides the
line as the next stop is named. Travel times sit in dark pills. It turns "take this, then switch to that" into a
picture anyone who has used a subway reads instantly.

## 1. What makes it this style

- **Octilinear lines** (`K.track` through `K.octi` points): horizontal, vertical or 45°, nothing else; corners rounded.
  Line width 24 px.
- **The right colour for the right line**: a real line's own colour when it has one (the Yamanote line is green
  `#80C241`, Tokyo Metro Ginza is orange), otherwise one from the palette. Each line keeps its colour everywhere.
- **Stations**: a tick on the line for a stop (`K.station`), a white ring with a black outline for a change of line
  or the start and end (`K.interchange`).
- **Signage type** (Overpass 800) for names; **badges** (`K.bullet`) with the line's code or short name;
  **time pills** (`K.time`) beside the leg they belong to.
- **A train rides** each leg as it is drawn (`K.train` + `K.ride`).

What it is not: not a street map, not a satellite view, not pins on a geographic map, not a timeline chart.
Geography is simplified: order and connections matter, distances do not.

## 2. Ground and layout

- `K.mapGround()` first (plain off-white, marked `data-ground`; optional `river` path for a water landmark).
- Stations spread across the card, 150-170 px from the sides; legs zig-zag level → 45° → level so the map has
  shape (template `route`). 2-5 stations per clip.
- Names never cross lines: put them above level legs' stations at the top, below those at the bottom.
- Layouts: **a trip** (A → B → C with changes: template `route`); **a loop** (a line around a city with the stops
  said); **two options** (two lines from A to B, the faster one with its time pill); **where it is** (one line with
  many ticks, the destination ringed).

## 3. Colour

| Line | Hex |
|---|---|
| red | `#E4002B` |
| blue | `#0079C2` |
| green | `#80C241` |
| orange | `#F39700` |
| purple | `#9B5BA5` |
| brown | `#8F7E6E` |
| navy | `#1E3A8A` |
| ink / muted / ground | `#1C1C1C` / `#8A8A85` / `#FAFAF7` |

## 4. Type

- Overpass 800, station names 44-54 px; badges 24-30 px in white; time pills 30-34 px in white on ink.
- Names as the signs say them ("Shinjuku", "Narita Airport"), times as "40 min", "2 h 15".

## 5. How things move

- **The leg draws** from its start station (`K.draw`, 0.8-1.0 s), starting 0.6 s before the next station's name so
  the train arrives as the name is said.
- **The train** rides the leg while it draws and fades out at the station.
- **Stations pop**, names rise in (0.3-0.4 s); badges pop after the station.
- **Time pills** pop on the word that says the time.
- Nothing else moves; after the last word the map holds.

## 6. Signature moves, and the lines they suit

- **The trip** (template `route`). Suits: airport to hotel, "take X then switch to Y", a day's train plan.
- **Faster vs cheaper**: two lines from the same start to the same end, each with its time pill. Suits: choosing a
  route, express vs local.
- **Count the stops**: one line with ticks appearing as they are counted, the destination ringed. Suits: "it's
  only 5 stops", how far something is.
- **The loop**: a rounded loop line with a few named stations. Suits: city loops, "everything is on this line".

## 7. Mistakes to avoid

- Lines at angles other than 0/45/90°.
- A line in the wrong colour (the Yamanote line is green): look it up from the line, not the palette order.
- Names on top of lines or pills on top of names.
- Too many stations: 2-5 named ones; more become unreadable at phone size.
- Times or line names that were not said: leave them out.

## 8. Card layouts

- **9:16 edit**: the card plays above the speaker; keep names and pills out of the bottom 20% (stations no lower
  than y 480 on a 720 canvas).
- **16:9 edit**: use the whole canvas.
- **Full frame** (`mode: full`): run the line top to bottom; keep the 9:16 safe zone (10% each side, 12% top,
  20% bottom) free of names.

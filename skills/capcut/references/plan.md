# capcut.json

The plan `capcut.py write` builds the timeline from, in the edit folder beside `decisions.json` and `words.json`.
Write it once the user approves the plan; change it and run `write` again for any fix (every write rebuilds).

```json
{
 "main": "C:/Users/me/Desktop/take.mov",
 "fixes": {"pul": "full", "mim": ""},
 "captions": {"y": -0.42, "size": 10, "scale": 0.9, "color": "#ffffff"},
 "headline": {"text": "3 RED FLAGS\nSA FIRST MEETING", "until": "Una"},
 "popups": [{"word": "Una", "text": "RED FLAG 1\nIba ang trato sa staff", "hold": 2.5}],
 "cta": {"word": "Ikaw,", "text": "Anong red flag ang\npinapansin mo?"},
 "broll": [{"start": 8.5, "end": 10.1, "file": "C:/footage/DJI_0238.MP4", "from": 87.5, "scale": 1.6, "x": -0.6, "y": -0.2}],
 "motion": {"scale": 0.74, "y": 0.5},
 "sounds": {"hook": "Swish", "popup": "Mouse click sound", "overlay": "pop"},
 "music": {"name": "Vlog/Cute/Stylish/Lo-Fi(1510669)", "volume": 0.11}
}
```

Every key but `main` is optional: leave a layer out and it is not written.

| key | rule |
|---|---|
| `main` | the take, exactly as `capcut.py media` prints it (the project's media panel). Left out when assembled from footage (`capcut.py assemble`): each `decisions.json` range names its `file` |
| `aspect` | `"9:16"` or `"16:9"`: the canvas. Left out: the main clip's shape |
| `fixes` | misheard words, transcript spelling -> caption spelling; `""` drops the word. Applied before cue words are matched: a pop-up, headline or CTA cue is spelled the fixed way. Animations keep the times `motion.py brief` gave them, so fixes never move them |
| `captions` | 9:16: left out by default (the user generates them in CapCut: Auto captions, Filipino), `true` only when they ask, at the bigger house `captions_tall` size. 16:9: `true` for the defaults, at the house `captions` size. CapCut's own caption type either way |
| `headline` | on from 0:00 until the cue word `until` (or `end` seconds). Yellow, black outline, top |
| `popups` | each on its cue `word` (`nth` for a repeat), or at `at` cut seconds (footage with no words), for `hold` s, a white box in the middle. Pop-ups share their own track, so they may overlap the headline |
| `cta` | from the LAST time its `word` is said to the end, no animation. A `word` only: it takes no `at` |
| `broll` | cut-clock `start`/`end`, the source second `from`, muted. Framing below |
| `motion` | `true` (set by `motion.py finish`) or `{"scale", "y", "length"}` (`length`: the share of each clip's length kept, 0.3-1; the house `motion<shape>` gives all three, learned from the user's own resizes and trims): places every clip in `motion/*/` that rendered (passed or not; a clip already in `broll` stays there), at its beat's time, as a card (a `full` beat fills the frame) |
| `zooms` | only when Zoom cuts is ticked (`zooms` in `choices.add`): `true` for the style's zoom (`zoom_tall`/`zoom_wide`: `scale`, `on`; none: 1.15 on every cut), or `{"scale", "on"}`. `on: "every_cut"`: `write` punches in every other jump cut itself, nothing to plan |
| `punches` | with `zooms` and the style's `on: "key_words"`: `[{"word", "nth"}]`, about the style's `per_min` a minute, on the words that land a point. `write` punches in from the word to the end of its piece; a word within 0.3 s of a cut or 0.5 s of the piece's end is skipped |
| `sounds` | a name from `capcut.py sounds` (CapCut's cache) or a file path (`"pop"`: a short pop the script makes). `hook` at 0:00, `popup` on each pop-up, `overlay` on each b-roll or motion entrance (left out: the house `overlay_sound`, "Cut the wind Hew somewhat lower") |
| `music` | a name from `capcut.py sounds` or a file, under the whole cut at `volume` (0.11 sits under a voice); `true`: the house style's |
| `voiceover` | `true`: `vo/voiceover.wav` from `capcut.py voiceover`, on its own track; or `{"file", "volume"}`. With it the footage is muted (house `volumes.main_under_voiceover`) unless a `decisions.json` range has its own `volume` |
| `card_hold` | seconds a `broll` item with no `end` stays up (house style, else 2) |

Every text role (`headline`, a pop-up's `role`: `popup` or `label`, `cta`, `captions`) takes `color`, `size`,
`scale`, `y`, `bold`, `italic`, `outline` (a colour, or `false`), `outline_width` and `box` (a colour, or `null`
for none). `captions` also takes `lowercase`, `punctuation` (`false` strips it) and `gaps` (only where no card is
up). Leave them out to use the house style (`capcut.py learn`), then the defaults below.

Cue words are matched as `words.json` spells them, punctuation ignored. A cue not in the cut stops the write.

## Framing (CapCut's canvas units)

`x` and `y` run -1 to 1 across the canvas, `y` up. A video is first fitted to the canvas width, then `scale`d.

- 9:16 safe zone (the user's rule): photos, clips and animations are cards inside TikTok's safe zone, never edge to
  edge. `write` clamps every overlay on a 9:16 canvas to `scale` 0.8 or less (864 px wide), `x` 0 to -0.04, `y`
  -0.3 to 0.45. Plan landscape stills and 16:9 b-roll at `scale` 0.8, `y` about 0.1. An item that must replace the
  whole frame (vertical 3:4 b-roll at `scale` 1.333) takes `"full": true`, and only then is it left unclamped.
- Motion clips are 1280x720 cards at `scale` 0.74. 9:16: the house `motion_tall` puts them at `y` 0.24
  (just over the face, as the user placed them); 16:9: `y` 0.45. Pop-ups on 9:16 take the house `popup_tall` (scale 2.1, y 0.55).
- Captions at `y` -0.42 (lower third), the headline at 0.68, pop-ups at 0, the CTA at 0.45.
- 9:16 text: the house `headline_tall`, `popup_tall` and `cta_tall` sizes, each card shrunk to keep its longest line within
  72% of the frame width (`capcut.py text_width`). Leave `scale` out of the plan so this applies.

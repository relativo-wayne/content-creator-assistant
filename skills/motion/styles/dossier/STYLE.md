# Halftone dossier

An investigation file on a dark desk. A manila folder, a typed sheet with a file number, lines typed out on a
typewriter, black redaction bars, a grainy halftone photo clipped to the page, red pen circles round what
matters and a rubber stamp slammed on at the end. It is made for exposés, scandals and "what they don't tell
you": serious, a little conspiratorial, gripping.

## 1. What makes it this style

- **A file, not a slide.** Everything is on one typed sheet in an open folder (`K.desk()` returns the sheet's box).
- **Typed as it is said.** Facts are typed out letter by letter (`K.typed` + `K.typeOut`, 28 letters a second).
- **Evidence marks.** Redaction bars wiped across (`K.redact` + `K.bar`), a halftone photo dropped on
  (`K.photo` + `K.drop`), a red pen circle drawn round the key fact (`K.penCircle`).
- **The stamp.** The verdict is a rubber stamp slammed on last (`K.stamp` + `K.slam`).
- **Courier Prime**, 700 for the subject, 400 for facts, capitals.

What it is not: not a crime show's glowing screens, not a newspaper front page, not a meme; no photos of real
people, no neon, no clean sans type.

## 2. Ground and layout

- `K.desk()` first: the desk, the folder and the sheet; it makes `K.marks` for the photo and pen marks.
- Layouts:
  - **the case file**: file number and a rule top left, the subject typed under it, the photo clipped top right,
    facts typed in rows, filler lines redacted, the stamp bottom right (template `file`);
  - **the redacted line**: one sentence typed, a word blacked out, then revealed;
  - **exhibit**: the photo large, two pen-circled notes beside it.
- Text starts 50 px inside the sheet. Wrap the subject before the photo. Measure a typed line before `K.typeOut`
  (typing empties it until its time).

## 3. Colour

| Colour | Use |
|---|---|
| desk `#2A2622` | the ground |
| folder `#D9B77A` / `#C9A462` | the folder |
| sheet `#F3EEE2` | the page |
| ink `#1E1C1A` | type, redaction bars, the photo's subject |
| red `#C0392B` | pen circles |
| stamp `#B3261E` | the stamp |

## 4. Type

- Courier Prime capitals: 700 at 46-50 px for the subject, 400 at 44-48 px for facts, 30 px grey for the file
  number; the stamp 64-72 px, 700, spaced.
- Facts as "LABEL:  value" ("PROFIT:   ₱2 BILLION", "TAX PAID: ALMOST ZERO"). A stamp is 1-3 words.

## 5. How things move

- Typing at 28 letters a second, starting on the word.
- The photo drops on 0.3 s after the subject starts (0.45 s, a small turn); bars wipe across (0.35 s).
- A pen circle draws (0.5 s) as soon as its fact finishes typing.
- The stamp slams last: from 2.4x down in 0.16 s, then a small shake of the stamp itself.

## 6. Signature moves, and the lines they suit

- **The case file** (template `file`). Suits: "the company made X, paid Y", any exposé with 2-3 facts.
- **Circle the damning fact**: one fact ringed in red pen. Suits: the number that matters.
- **Redact and reveal**: a word blacked out, then the bar wipes off. Suits: a hidden fact, "what they won't say".
- **The verdict stamp**: "NO CHARGES", "DENIED", "CONFIRMED". Suits: the outcome, the punchline.

## 7. Mistakes to avoid

- Real people's photos or names presented as evidence: the photo is an icon in halftone.
- Text that pops in: it is typed.
- The subject running into the photo: give it a width that stops before the photo.
- The stamp over the redaction bars: put it to their right.
- Shaking the whole card: only the stamp shakes.

## 8. Card layouts

- **9:16 edit**: the card plays above the speaker; keep facts and the stamp out of the bottom 20% of the canvas.
- **16:9 edit**: use the whole sheet.
- **Full frame** (`mode: full`): keep the 9:16 safe zone (10% each side, 12% top, 20% bottom) free of text.

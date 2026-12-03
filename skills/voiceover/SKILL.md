---
name: voiceover
description: Writes the voiceover script for a finished CapCut AI edit (any kind of video, mostly travel vlogs) - 5 viral opening hooks (a spoken line plus on-screen text) and a timestamped Taglish script marked MUTE/KEEP around what the creator already says on camera, sized to the quiet stretches, with a check list of facts to confirm before recording. Use from the app's Voiceover script button (it hands over the brief), or when the user says "voiceover script", "VO script", "gawa ng voiceover". Not for the post captions (the post skill) and not for putting recorded takes on the timeline (voiceover-insert).
---

# Voiceover script

The audience is mainly masa Pinoy. Write conversational Taglish, the way you'd tell a friend: simple words, peso
amounts first, no textbook English. The voiceover teaches something; it does not just react to the footage.

## 0. What you get

The first message names the edit folder and its brief, `edits/<name>/brief.md`, made by
`post.py brief` from the AI edit as the user left it (their retouch counts). It has the length, every clip on
the timeline (its time, what its file name says it shows, its volume, what is said in it), the cards on screen,
the animations, the quiet stretches and the user's earlier captions. Read the brief; read `words.json`,
`selects.json` and `capcut.json` in the edit folder only when the brief leaves a question. Never read or write
the CapCut project itself.

## 1. The content type

Decide it from the footage and the words, one line ("Travel vlog, 10:52"). Closest type when unsure.

| Type | Story flow | What the voiceover teaches |
|---|---|---|
| Travel vlog | getting there, arriving, activity, food, highlights, wrap-up | history, tips, prices, best time, how to get there |
| Food review | the place, ordering, first bite, verdict, price | the dish, how it's made, value for money |
| Day in the life | morning, main event, small moments, reflection | the why behind the routine, small lessons |
| Tutorial | problem, steps, result, mistakes | each step's reason, the pitfalls |
| Talking head / story | hook, context, conflict, lesson | numbers, the takeaway |
| Product review | first look, specs, real use, pros and cons, verdict | specs in plain words, who it's for |
| Event | lead-up, arrival, highlights, people, ending | context, what the moment means |

## 2. Research

Not optional: before writing, run WebSearch for every fact the script will claim (prices, fares, travel times,
names, dates, heights, history) and for today's peso rate, on official or tourism sources (one search can cover
several facts). A fact no search confirms stays out of the script, or is said loosely ("mura lang ang pamasahe"),
and goes to the check list. The check list says which facts were confirmed and where.

## 3. The script

- The voiceover goes only in gaps: the brief's quiet stretches, or on-camera talk that is filler and can be muted.
- **KEEP** the creator's own important lines (prices, reactions, verdicts, key points, the closing). Never repeat
  what they say on camera or what a pop-up or animation already shows.
- **MUTE** a stretch only when the voiceover adds more than the original sound. Give the exact range.
- Size each line to its gap at about 2.5 words a second, numbers counted as said ("nineteen eighty-three" is 3
  words), half a second clear at each end.
- **Numbers in the Say column:** English words, the way a Pinoy says them out loud, never digits and never Tagalog
  or Spanish counting: "nine AM", "six hundred yen", "around two hundred thirty pesos", "five hundred ninety-nine
  meters", "twenty twenty-six".
- **Numbers on screen stay digits** (hook text): "₱230", "599 M".
- Follow the story flow of the type, in the creator's own voice. Each line teaches one thing or moves the story;
  no empty "ang ganda" lines. Describe only what is on screen at that second.
- A video with few gaps gets fewer, punchier lines; say so.
- The table: `| # | Time | Your audio | On screen | Say (VO) |`, where Your audio is MUTE (with the range),
  KEEP (with the line) or quiet. The KEEP rows sit between the VO rows so the video reads top to bottom.

## 4. The 5 opening hooks

For 0:00 to the first on-camera line. Each: the on-screen text (short, all caps, readable in 1 second, digits
allowed), the spoken line sized to the opening gap (numbers in words), why it works and the time where the video
proves it. Every hook fits what the first clip actually shows: a payoff that comes later may be teased ("...may X
pa"), never claimed as on screen. Recommend one, give an optional second text line for when the payoff word is
said, and name the script line it replaces so nothing is said twice.

## 5. Write it

Write `edits/<name>/vo/script.md` (the Write tool), in this order:

1. `# Voiceover script: <project>` and the type line.
2. `## Opening hooks`: the 5 as a table (`| # | On screen | Say | Why | Proven at |`), then **Recommended:** the
   pick, its second text line and the line it replaces.
3. `## Script`: the table.
4. `## Check before recording`: every unconfirmed number, the peso rate used, any name you were unsure of, garbled
   on-camera bits to cut or mute. Add that the times follow the timeline as it is now, so a trim moves them.
   One bullet per claim, each short enough to tick once checked (the job page makes every bullet a tick), and name
   the line it is on ("line 9", "hook #4") so the tick sits on that line.

Then reply in 2-3 lines: the type and length, how many voiceover lines, the recommended hook, how many things to
check. The app shows the script itself on the page; do not paste it in the reply.

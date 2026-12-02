---
name: post
description: Writes the posting cards for a finished CapCut AI edit - 10 on-screen hooks (2 recommended), the YouTube title, backups, description with chapters, and tags, the TikTok caption and the Facebook caption, in the user's Taglish voice - or rewrites one card, or checks the facts the cards claim. Saves them through post.py so the app's Post step shows each as a card with a copy button. Use from the app's Post, Write again and Check facts buttons (they hand over the brief), or when the user says "captions for this video", "YouTube title", "hook options". Not for the voiceover script (the voiceover skill).
---

# Post cards

`P="${CLAUDE_PLUGIN_ROOT}/skills/post/scripts/post.py"`. Run it with `py` on Windows, `python3` elsewhere.

The audience is mainly masa Pinoy: conversational Taglish, peso amounts first, simple words. Captions keep digits
("₱230", "599 M") because they read faster and search better.

## 0. What you get

The first message names the edit folder, its brief (`edits/<name>/brief.md`, the AI edit as the user left it)
and the job: **all** cards, **one** card (`hooks`, `youtube`, `tiktok` or `facebook`: Write again), or **facts**
(Check facts). Read the brief. Its "earlier captions" are the user's own voice: match their length, tone and
hashtag habits. When `vo/script.md` is in the brief, the hooks and chapters follow it too.

## 1. The cards

- **hooks**: 10 on-screen text hooks for the first 1-3 seconds, each `{"text", "angle"}`. Short, all caps, true,
  and proven later in the video. Mix the angles that fit: a surprising fact, a peso price or number, a comparison
  to the Philippines, a mistake or warning ("HUWAG MONG GAWIN 'TO"), underrated or hidden, POV, before and after,
  a bold opinion, "skip X, do Y". The top 2 must fit what the first clip shows; a hook that fits only a later shot
  is for the thumbnail. **pick**: the indexes of the 2 you recommend.
- **youtube**: `{"title", "backups": [2 titles], "description", "tags"}`.
  - title: main keyword first (the place, dish, product or topic), then a peso, number or curiosity hook, then a
    niche tag ("| Japan Vlog Tagalog"); 100 characters at most, best under 70.
  - description: keywords in the first 150 characters; the how-to sections for the type (travel: Magkano? /
    Paano pumunta? / Tips; food: Magkano? / Saan? / Best order; product: Magkano? / Specs / Saan mabibili?);
    chapters from the brief's timeline (the first at 0:00, each at least 10 s, keywords in their names); a
    comment-bait question; the 3 main hashtags first, 10 at most.
  - tags: about 20 search terms, English and Tagalog, comma-separated.
- **tiktok**: 1 line with the main keyword written out, plus about 5 hashtags. No fluff.
- **facebook**: 2 lines, 📍 the place when there is one, 3 hashtags. No fluff.

## 2. Facts

Not optional: every number, price, name, date and height a card or the voiceover script claims gets a WebSearch
on official or tourism sources (one search can cover several), prices in pesos at today's rate. A claim no search
confirms stays out of the cards, or is marked `check`. **facts**: `[{"claim", "status", "note"}]`, status
`ok` (confirmed, the note says where), `check` (could not confirm) or `wrong` (the note gives the right one).
For **all**, check the hooks' and title's claims and include `facts`. For **facts** alone, check every claim in
`post/cards.json` and the script.

## 3. Save

Write only the keys of your job to `edits/<name>/post/new.json` (the Write tool), then:
`py "$P" cards "<edit folder>" "<edit folder>/post/new.json"`. It checks the file and replaces only those cards.
When it prints ERROR, fix the file and run it again.

Then reply in 1-3 lines: what you wrote, the recommended hooks, any fact marked `check` or `wrong`. The cards
show on the page; do not paste them in the reply.

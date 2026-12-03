#!/usr/bin/env python3
"""The cut, on paper: code finds where a cut could go and does the timing; Claude decides what goes.

    py cut.py prep <edit_dir> <take> [--lang tl]   transcribe the take (words.raw.json), then transcript.txt and
                                                   candidates.md: what Claude reads to decide the cut
    py cut.py build <edit_dir> <take> [--max-pause 0.3] [--floor -35]
                                                   spans.json -> decisions.json, words.json, paper-edit.md, and the
                                                   gaps left over 0.3 s (each must be a sentence end or a number)
    py cut.py scriptmap <edit_dir>                 script.md line by line: kept, cut or partly cut, and which lines
                                                   carry a pop-up or b-roll (the job page's script panel)
    py cut.py words <edit_dir|words.json> [<a-b>...] [--find "<words>"]... [--raw]
                                                   the words (words.json, the cut's clock; --raw: words.raw.json,
                                                   the take's) whose start is in a-b seconds, a phrase a line with
                                                   each word's start ("[12-15] 36.12-38.40  Hi@36.12 Japan@36.40"),
                                                   and each place the --find words are said, with a few words around:
                                                   instead of searching the JSON by time or by text
    py cut.py demo                                 self-check on a made-up take

transcript.txt: the take as phrases, each with its word numbers and seconds:
    [12-20] 3.20-5.10  so the thing about the bank is
Claude writes spans.json from it, by word number (or quoting, when that is easier):
    {"remove": [{"from": 12, "to": 20, "why": "retake, said again at 8.1"},
                {"text": "teka ulit", "after": 30.0, "why": "talking to self"}],
     "hook":   {"from": 140, "to": 152}}
"remove" ranges are inclusive word numbers. "hook" (optional) plays first: those words move to the start of the
cut. A quoted phrase said more than once needs "after" (seconds) to say which one: the first match is never guessed.
"repeat_ok" (optional, same ranges as remove): words said twice on purpose, which build leaves alone (below).

build then reads the cut it made for a restart left in it (restarts(): a phrase said again straight after, "mag-isa
lang ako mag-isa lang ako"), cuts the first try and builds again, and prints each one it cut. Plain code, no model.

prep also checks Whisper against the audio, because a retake can vanish from the transcript: a word timed across
a pause (more than 0.8 s with a pause inside it) is heard again on its own window (transcribe.py relisten), and
speech between two words that no word covers becomes a "[?]" word. Both are listed first in candidates.md under
"Heard again"; a "[?]" is usually a false start, sometimes a breath.

build keeps every other word, back to back, with a little air around each word (PRE before, POST after) that never
reaches into a removed word. Pauses inside what is kept are measured from the audio (ffmpeg silencedetect at the
noise floor, -35 dB by default: a room hum hides pauses from a higher floor) and any silence over --max-pause is
tightened to it. A piece ends where the sound dies (up to 0.5 s past the word's timed end, never into the next
word), so a soft last syllable is not clipped; before a cut-out retake it keeps the pause up to where the cut
speech really starts (--max-pause of quiet at most), because Whisper drags a false start's onset back over that pause. "[?]" words keep their sound but leave words.json. Every edge snaps to the 30 fps frame grid.
"""
import difflib
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FPS = 30
PRE, POST = 0.06, 0.10        # air kept before a word's onset and after its tail at a cut
TAIL_MAX = 1.0                # a cut may run this far past a word's timed end to reach where the sound dies
BREATH = 0.3                  # after a line's last word (. ? !) the piece keeps this much quiet once the sound dies
CUT_AIR = 0.6                 # before a cut-out retake, the pause after the last kept word is kept up to this long
TAIL_DB = 15                  # ... measured this many dB under the floor (a soft "s" or breathy end is quiet:
                              # the user lengthened "systems.", "excuses." and "goals." past a -45 dB end)
STRETCH = 0.8                 # a word longer than this with a pause inside it hides more speech than its text
UNHEARD_SPAN = 1.0            # speech with no words over this long is heard again, shorter is a "[?]"
UNHEARD = "[?]"               # speech Whisper gave no words, kept as a word so it has a number and can be cut
PHRASE_GAP = 0.45             # a pause this long starts a new transcript line
REPEAT_WINDOW = 40.0          # words said again within this many seconds: a restart or a retake
RESTART_GAP = 4.0             # a phrase said again this soon after its first try ends, still in the cut: a restart
HARD_FILLERS = {"um", "umm", "uh", "uhh", "uhm", "eh", "ehh", "hmm", "hm", "mm", "ah", "ahh", "erm"}
SOFT_FILLERS = {"like", "parang", "ano", "basically", "actually", "so", "yung", "ganun", "diba"}
SELF_TALK = ["wait", "teka", "ulit", "sorry", "start again", "isa pa", "one more", "cut", "mali", "again"]


def load(p, default=None):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        if default is not None:
            return default
        raise


def save(p, data):
    Path(p).write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def norm(t):
    return re.sub(r"[^\w]+", "", t.lower())


def words_of(edit):
    return [w for w in load(Path(edit) / "words.raw.json") if w.get("type", "word") == "word"]


def clock(s):
    return f"{int(s // 60)}:{s % 60:04.1f}"


# ---------------------------------------------------------------- prep: transcript.txt and candidates.md

def phrases(words):
    """[(first index, last index)] split at pauses and sentence ends."""
    out, start = [], 0
    for i, w in enumerate(words):
        last = i == len(words) - 1
        gap = (words[i + 1]["start"] - w["end"]) if not last else 0
        if last or gap >= PHRASE_GAP or (w["text"][-1:] in ".?!" and i - start >= 3) or i - start >= 16:
            out.append((start, i))
            start = i + 1
    return out


def transcript_text(words):
    return "\n".join(f"[{a}-{b}] {words[a]['start']:.2f}-{words[b]['end']:.2f}  " +
                     " ".join(w["text"] for w in words[a:b + 1]) for a, b in phrases(words)) + "\n"


def repeats(words, n=4):
    """[(i, j, length)]: words i.. said again from j (within REPEAT_WINDOW s), at least n words long."""
    toks = [norm(w["text"]) for w in words]
    out, covered = [], set()
    for i in range(len(toks) - n + 1):
        if i in covered or not all(toks[i:i + n]):
            continue
        for j in range(i + 1, len(toks) - n + 1):
            if words[j]["start"] - words[i]["start"] > REPEAT_WINDOW:
                break
            if toks[j:j + n] == toks[i:i + n]:
                k = n
                while j + k < len(toks) and i + k < j and toks[i + k] == toks[j + k]:
                    k += 1
                out.append((i, j, k))
                covered.update(range(i, i + k))
                break
    return out


def restarts(words, ok=()):
    """[(i, j, k)]: in a cut's words, i..j-1 is a first try (and what it trailed off into) said again from j, k words
    the same: a restart the cut kept, to cut. Back to back, from 2 words ("limang pushups limang pushups"); with 1-2
    words between (where the first try trailed off), from 3. Two words with any punctuation between are left alone
    (said twice on purpose: "Not bad, not bad", "Grabe talaga. Grabe talaga."), and so is the same word over and
    over ("go go go").
    A word whose index is in ok (said twice on purpose) is never part of one. Keeps the LAST try: three tries give
    two hits."""
    toks = [norm(w["text"]) for w in words]
    out, i = [], 0
    while i < len(toks) - 3:
        hit = None
        for k in range(min(8, (len(toks) - i) // 2), 1, -1):
            ph = toks[i:i + k]
            if not all(ph) or len(set(ph)) == 1 or max(map(len, ph)) < 3:
                continue
            for gap in ((0, 1, 2) if k >= 3 else (0,)):
                j = i + k + gap
                if toks[j:j + k] != ph or words[j]["start"] - words[i + k - 1]["end"] > RESTART_GAP:
                    continue
                if any(x in ok for x in range(i, j + k)):
                    continue
                if k < 3 and any(words[x]["text"][-1:] in ",.?!" for x in range(i, j)):
                    continue
                hit = (i, j, k)
                break
            if hit:
                break
        if hit:
            out.append(hit)
            i = hit[1]
        else:
            i += 1
    return out


def script_lines(edit):
    p = Path(edit) / "script.md"
    if not p.exists():
        return []
    out = []
    for ln in p.read_text(encoding="utf-8").splitlines():
        t = ln.strip().lstrip("#->*").strip()
        if t and len([x for x in t.split() if norm(x)]) >= 1:
            out.append(t)
    return out


def match_line(line, words, toks=None):
    """[(score, first, last)] best windows of the transcript for one script line, best first, not overlapping."""
    want = [norm(x) for x in line.split() if norm(x)]
    toks = toks or [norm(w["text"]) for w in words]
    n = len(want)
    if not n:
        return []
    hits = []
    least = 0.6 if n >= 4 else 0.8   # a short line matches anywhere at a loose score
    for i in range(0, max(1, len(toks) - n + 1)):
        for size in {n, max(min(n, 2), n - 1), n + 1}:
            win = toks[i:i + size]
            if not win:
                continue
            r = difflib.SequenceMatcher(None, want, win, autojunk=False).ratio()
            if r >= least:
                hits.append((round(r, 2), i, min(len(toks), i + size) - 1))
    hits.sort(key=lambda h: (-h[0], h[1]))
    out = []
    for h in hits:
        if all(h[2] < o[1] or h[1] > o[2] for o in out):
            out.append(h)
    return sorted(out[:4], key=lambda h: h[1])


def candidates(words, edit):
    lines = ["# Places to look (each is a place to look, not a decision)", ""]
    again = [i for i, w in enumerate(words) if w.get("heard")]
    if again:
        lines += ["## Heard again (speech the first transcript squeezed into one word or skipped: retakes hide here)", ""]
        for r in runs(again):
            a, b = r[0], r[-1]
            before = " ".join(w["text"] for w in words[max(0, a - 3):a])
            after = " ".join(w["text"] for w in words[b + 1:b + 4])
            lines.append(f"- [{a}-{b}] {words[a]['start']:.2f}-{words[b]['end']:.2f}s \"...{before} | "
                         f"{' '.join(w['text'] for w in words[a:b + 1])} | {after}...\"")
        lines += ["", f"{UNHEARD} is speech with no words: usually a false start (cut it), sometimes a breath. A word "
                  "marked (?) was heard again over mostly quiet: maybe a stumble Whisper named. Words said twice around "
                  "here are a retake: keep the LAST one, cut everything before it (the user cut a stray \"once "
                  "Exactly\" left between two tries).", ""]
    rep = repeats(words)
    if rep:
        lines += ["## Said again (a restart or a retake: usually the LAST take is the keeper)", ""]
        for i, j, k in rep:
            lines.append(f"- [{i}-{i + k - 1}] {words[i]['start']:.2f}s \"{' '.join(w['text'] for w in words[i:i + k])}\""
                         f" -> again at [{j}-{j + k - 1}] {words[j]['start']:.2f}s. If it is a retake, the first try runs "
                         f"from about [{i}] to [{j - 1}]; a line simply said twice on purpose is not one.")
        lines.append("")
    fill = [(i, w) for i, w in enumerate(words) if norm(w["text"]) in HARD_FILLERS]
    if fill:
        lines += ["## Fillers (always cut)", "", ", ".join(f"[{i}] {w['text']} {w['start']:.2f}s" for i, w in fill), ""]
    soft = [(i, w) for i, w in enumerate(words) if norm(w["text"]) in SOFT_FILLERS]
    if soft:
        lines += ["## Soft fillers (cut only where they add nothing)", "",
                  ", ".join(f"[{i}] {w['text']} {w['start']:.2f}s" for i, w in soft), ""]
    talk = []
    low = [norm(w["text"]) for w in words]
    for k in SELF_TALK:
        ks = k.split()
        for i in range(len(low) - len(ks) + 1):
            if low[i:i + len(ks)] == ks:
                talk.append(f"- [{i}] {words[i]['start']:.2f}s \"{' '.join(w['text'] for w in words[max(0, i - 3):i + 5])}\"")
    if talk:
        lines += ["## Talking to self (a restart cue?)", ""] + talk + [""]
    hang = [i for i in range(len(words) - 1) if words[i + 1]["start"] - words[i]["end"] > 1.0
            and words[i]["text"][-1:] not in ".?!"]
    if hang:
        lines += ["## Unfinished phrase, then a long pause (a false start?)", ""]
        lines += [f"- [{i}] {words[i]['end']:.2f}s \"...{' '.join(w['text'] for w in words[max(0, i - 5):i + 1])}\" "
                  f"then {words[i + 1]['start'] - words[i]['end']:.1f}s quiet" for i in hang] + [""]
    sl = script_lines(edit)
    if sl:
        toks = [norm(w["text"]) for w in words]
        lines += ["## The script, line by line (takes of each line; the LAST complete one is usually the keeper)", ""]
        for n, line in enumerate(sl, 1):
            hits = match_line(line, words, toks)
            if not hits:
                lines.append(f"{n}. \"{line}\": not found (cut, reworded, or misheard)")
                continue
            full = [h for h in hits if h[0] >= 0.8]
            keep = full[-1] if full else None
            takes = "; ".join(f"[{a}-{b}] {words[a]['start']:.1f}s ({int(r * 100)}%)" + (" keeper" if h is keep else "")
                              for h in hits for r, a, b in [h])
            lines.append(f"{n}. \"{line}\": {takes}")
        lines.append("")
    return "\n".join(lines) + "\n"


def prep(edit, take, lang=None):
    ed = Path(edit)
    ed.mkdir(parents=True, exist_ok=True)
    raw = ed / "words.raw.json"
    args = [sys.executable, str(HERE / "transcribe.py"), str(take), str(raw)]
    args += (["--lang", lang] if lang else []) + (["--script", str(ed / "script.md")] if (ed / "script.md").exists() else [])
    r = subprocess.run(args)
    if r.returncode:
        return r.returncode
    words = hear(ed, take, words_of(ed), lang)
    (ed / "transcript.txt").write_text(transcript_text(words), encoding="utf-8")
    (ed / "candidates.md").write_text(candidates(words, ed), encoding="utf-8")
    n = sum(1 for w in words if w.get("heard"))
    print(f"{len(words)} words, {words[-1]['end'] if words else 0:.1f}s -> transcript.txt, candidates.md" +
          (f" ({n} heard again: read that section first)" if n else ""))
    return 0


# ---------------------------------------------------------------- hear: what Whisper squeezed or skipped

def bursts(sil, a, b, least=0.2):
    """[(start, end)] speech inside [a, b]: the stretches between silences, each at least `least` long."""
    out, cur = [], a
    for s0, s1 in sil:
        if s1 <= cur or s0 >= b:
            continue
        if s0 - cur >= least:
            out.append((cur, s0))
        cur = max(cur, s1)
    if b - cur >= least:
        out.append((cur, b))
    return out


def suspects(words, sil, dur):
    """[(kind, i, j, a, b)] where the words and the sound disagree; words[i:j] are replaced. "hear": hear a-b again,
    for a word over STRETCH s with a pause of 0.15 s or more inside it (j = i + 1) or a stretch of UNHEARD_SPAN s or
    more that no word covers (j = i: Whisper skipped it, often the opening); two of those with at most 3 words
    and 3 s between them are heard as one, those words with them (the words around a skip are often misplaced).
    "gap": a shorter burst no word covers, one "[?]". A short burst running straight into the next word is that
    word's first syllable, one straight out of the last word (under 0.8 s) that word's soft ending: both are left alone."""
    out = []
    for i in range(len(words) + 1):
        lo = words[i - 1]["end"] + 0.05 if i else 0.0
        hi = words[i]["start"] - 0.05 if i < len(words) else dur
        bs = [(a, b) for a, b in bursts(sil, lo, hi)
              if not ((b - a < 0.5 and b >= hi - 0.01 and i < len(words)) or (b - a < 0.8 and a <= lo + 0.01 and i))]
        if bs and bs[-1][1] - bs[0][0] >= UNHEARD_SPAN:
            out.append(["hear", i, i, round(bs[0][0], 3), round(bs[-1][1], 3)])
        else:
            out += [["gap", i, i, round(a, 3), round(b, 3)] for a, b in bs if i and i < len(words)]
        if i < len(words):
            w = words[i]
            if w["end"] - w["start"] > STRETCH and any(min(s1, w["end"]) - max(s0, w["start"]) >= 0.15 for s0, s1 in sil):
                out.append(["hear", i, i + 1, w["start"], w["end"]])
    merged = []
    for x in out:
        prev = next((m for m in reversed(merged) if m[0] == "hear"), None)
        if x[0] == "hear" and prev and x[1] - prev[2] <= 3 and x[3] - prev[4] <= 3.0:
            prev[2], prev[4] = x[2], x[4]
            merged = [m for m in merged if m is prev or not (m[0] == "gap" and prev[1] <= m[1] <= prev[2])]
        else:
            merged.append(x)
    return [tuple(m) for m in merged]


def splice(words, sus, heard, sil):
    """The words with each suspect replaced: a window by what relisten heard in it; a burst it missed keeps the
    old word that ends in it, any other burst is a "[?]" word; a gap is a "[?]"."""
    out = list(words)
    for kind, i, j, a, b in sorted(sus, key=lambda x: (x[1], x[2]), reverse=True):
        if kind == "gap":
            out[i:j] = [{"text": UNHEARD, "start": a, "end": b, "type": "word", "heard": "gap"}]
            continue
        new = [dict(w, heard="again") for w in heard.get(f"{a}-{b}", [])]
        for w in new:   # a re-heard word laid mostly over quiet is a guess (a stumble Whisper named): say so
            d = w["end"] - w["start"]
            talk = d - sum(max(0.0, min(s1, w["end"]) - max(s0, w["start"])) for s0, s1 in sil)
            if d > 0.4 and talk < 0.5 * d:
                w["text"] += "(?)"
        if not new and j - i > 1:   # nothing heard over several words: keep them as they were
            new = [dict(w, heard="again") for w in words[i:j]]
        left = [(x, y) for x, y in bursts(sil, a, b) if not any(min(y, w["end"]) - max(x, w["start"]) > 0.1 for w in new)]
        for o in words[i:j]:   # a burst the new hearing missed keeps the old word that ENDS in it: Whisper times a
            # stretched word's end right and drags its start back over the false start before it
            got = [(x, y) for x, y in left if x - 0.05 <= o["end"] <= y + 0.15]
            if got:
                x, y = got[-1]
                left.remove((x, y))
                new.append(dict(o, start=round(x, 3), end=round(y, 3), heard="again"))
        new += [{"text": UNHEARD, "start": round(x, 3), "end": round(y, 3), "type": "word", "heard": "gap"} for x, y in left]
        out[i:j] = sorted(new, key=lambda w: w["start"])
    return out


def hear(edit, take, words, lang=None, listen=None):
    """words.raw.json checked against the audio (see the top). Returns the words, saved again when changed.
    listen(windows) -> {"a-b": words} stands in for transcribe.py relisten (the demo)."""
    ed = Path(edit)
    sil, dur = silences(take, -35, 0.12), duration(take)
    changed = False
    for rnd in range(3):   # a word heard again can come back stretched: a smaller round, then a split by sound
        sus = suspects(words, sil, dur)
        if not sus:
            break
        wins = [(a, b) for k, _, _, a, b in sus if k == "hear"] if rnd < 2 else []
        heard = {}
        if wins and listen:
            heard = listen(wins)
        elif wins:
            if not lang:
                lang = load(ed / "words.raw.meta.json", {}).get("language")
            out = ed / "relisten.json"
            args = [sys.executable, str(HERE / "transcribe.py"), "relisten", str(take), str(out)]
            args += (["--lang", lang] if lang else []) + [f"{a}-{b}" for a, b in wins]
            if subprocess.run(args).returncode == 0:
                heard = load(out, {})
            else:
                print("relisten failed: each stretched word keeps its text on its longest burst, the rest is [?]")
        words, changed = splice(words, sus, heard, sil), True
    if changed:
        save(ed / "words.raw.json", words)
    return words


# ---------------------------------------------------------------- words: a time range or a phrase, read cheaply

def words_list(src, wins=(), finds=(), raw=False):
    """The lines `cut.py words` prints (see the top)."""
    p = Path(src)
    p = p if p.is_file() else p / ("words.raw.json" if raw else "words.json")
    data = load(p)
    words = [w for w in (data["words"] if isinstance(data, dict) else data) if w.get("type", "word") == "word"]
    out = []
    for a, b in wins:
        idx = [i for i, w in enumerate(words) if a <= w["start"] <= b]
        out.append(f"{a:g}-{b:g}:" + ("" if idx else " no words"))
        sub = [words[i] for i in idx]
        for x, y in phrases(sub):
            i0 = idx[x]
            out.append(f"[{i0}-{idx[y]}] {sub[x]['start']:.2f}-{sub[y]['end']:.2f}  " +
                       " ".join(f"{w['text']}@{w['start']:.2f}" for w in sub[x:y + 1]))
    keys = [norm(w["text"]) for w in words]
    for f in finds:
        toks = [t for t in (norm(x) for x in f.split()) if t]
        hits = [i for i in range(len(words) - len(toks) + 1) if toks and keys[i:i + len(toks)] == toks]
        out.append(f'"{f}": ' + (f"{len(hits)} time(s)" if hits else "not said"))
        for i in hits:
            j = i + len(toks) - 1
            say = lambda ws: " ".join(w["text"] for w in ws)   # noqa: E731
            ctx = f"{say(words[max(0, i - 4):i])} >{say(words[i:j + 1])}< {say(words[j + 1:j + 5])}"
            out.append(f"[{i}-{j}] {words[i]['start']:.2f}-{words[j]['end']:.2f}  {ctx.strip()}")
    return out


# ---------------------------------------------------------------- build

def duration(media):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(media)])
    return float(out.decode().strip())


def silences(media, floor=-35, min_len=0.12):
    """[(start, end)] where the take is quieter than floor dB for at least min_len s."""
    r = subprocess.run(["ffmpeg", "-v", "info", "-nostats", "-i", str(media), "-vn", "-af",
                        f"silencedetect=noise={floor}dB:d={min_len}", "-f", "null", "-"], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    out, start = [], None
    for ln in r.stderr.splitlines():
        m = re.search(r"silence_start: (-?[\d.]+)", ln)
        if m:
            start = max(0.0, float(m.group(1)))
        m = re.search(r"silence_end: ([\d.]+)", ln)
        if m and start is not None:
            out.append((start, float(m.group(1))))
            start = None
    if start is not None:
        out.append((start, 1e9))
    merged = []   # one pause the detector split in two (a click in the middle) is one pause
    for a, b in out:
        if merged and a - merged[-1][1] < 0.06:
            merged[-1] = (merged[-1][0], b)
        else:
            merged.append((a, b))
    return merged


def resolve(spans, words):
    """spans.json -> (set of removed word numbers, [hook word numbers], set of repeat_ok word numbers). Errors name
    what to fix."""
    toks = [norm(w["text"]) for w in words]

    def rng(s, what):
        if "from" in s:
            a, b = int(s["from"]), int(s.get("to", s["from"]))
            if not (0 <= a <= b < len(words)):
                sys.exit(f"ERROR: {what} {a}-{b} is outside the take's words 0-{len(words) - 1}")
            return range(a, b + 1)
        want = [norm(x) for x in str(s.get("text", "")).split() if norm(x)]
        if not want:
            sys.exit(f"ERROR: {what} has neither from/to nor text: {s}")
        hits = [i for i in range(len(toks) - len(want) + 1) if toks[i:i + len(want)] == want]
        if "after" in s:
            hits = [i for i in hits if words[i]["start"] >= float(s["after"])][:1]
        if not hits:
            sys.exit(f"ERROR: {what} \"{s['text']}\" is not in the transcript" + (" after that time" if "after" in s else ""))
        if len(hits) > 1:
            sys.exit(f"ERROR: {what} \"{s['text']}\" is said {len(hits)} times (at " +
                     ", ".join(f"{words[i]['start']:.1f}s" for i in hits) + "): add \"after\" or use from/to")
        return range(hits[0], hits[0] + len(want))

    gone = set()
    for s in spans.get("remove", []):
        gone.update(rng(s, "remove"))
    hook = list(rng(spans["hook"], "hook")) if spans.get("hook") else []
    ok = set()
    for s in spans.get("repeat_ok", []):
        ok.update(rng(s, "repeat_ok"))
    return gone, hook, ok


def cut_restarts(cut_words, gone, hook, ok):
    """Restarts left in a cut, as take word numbers to remove: [(from, to, said, again_at)]. Never inside the hook
    (moved first, so its words sit apart from the rest)."""
    rw = [w for w in cut_words if w["text"] != UNHEARD]
    out = []
    okc = {n for n, w in enumerate(rw) if w["src"] in ok}
    for i, j, k in restarts(rw, okc):
        a, b = rw[i]["src"], rw[j]["src"]
        if b <= a or any(x in hook for x in range(a, rw[j + k - 1]["src"] + 1)):
            continue
        out.append((a, b - 1, " ".join(w["text"] for w in rw[i:i + k]), rw[j]["start"]))
    return out


def runs(idx):
    """Consecutive word numbers grouped: [3,4,5,9,10] -> [[3,4,5],[9,10]]."""
    out = []
    for i in idx:
        if out and i == out[-1][-1] + 1:
            out[-1].append(i)
        else:
            out.append([i])
    return out


def ranges_for(run, words, sil, max_pause, dur, quiet=None):
    """Source ranges for one run of kept words: air around the edges that never reaches a removed word, and every
    silence over max_pause inside it tightened to max_pause."""
    a, b = run[0], run[-1]
    lo = words[a - 1]["end"] if a > 0 else 0.0
    hi = words[b + 1]["start"] if b + 1 < len(words) else dur
    start = max(lo, words[a]["start"] - PRE, 0.0)
    end = words[b]["end"] + POST
    if quiet is not None:   # Whisper times a word's end early: run on to where the sound dies (TAIL_DB under the floor)
        died = next((min(q0, words[b]["end"] + TAIL_MAX) for q0, q1 in quiet if q1 > words[b]["end"]),
                    words[b]["end"] + TAIL_MAX)
        died = max(died, words[b]["end"])
        # a breath after a line's last word; the take's last word gets none here (in a skit the other speaker comes
        # next: the user cut "goals." right where its sound died), the video's very end gets its beat in write
        line_end = words[b]["text"][-1:] in ".?!" and b + 1 < len(words)
        end = max(end, died + (BREATH if line_end else 0.04))
        # the next real speech (above the floor) after the sound died: the piece stops short of it
        onset = next((s1 for s0, s1 in sil if s0 <= died + 0.05 and s1 > died), None)
        if onset is not None:
            end = min(end, max(onset - 0.08, died + 0.04))
            hi = max(hi, min(end, onset - 0.08))   # a cut word's onset Whisper dragged back is not where sound starts
    if b + 1 < len(words):   # the next word is cut: Whisper drags a false start's onset back over the pause, so
        # keep the whole pause up to where the cut speech really begins (the user lengthened every such clip by hand)
        for s0, s1 in sil:
            if s0 >= words[b]["end"] - 0.05:
                if s0 < words[b]["end"] + TAIL_MAX:
                    air = min(s1 - 0.08, s0 + max_pause, words[b]["end"] + CUT_AIR)
                    hi, end = max(hi, air), max(end, air)
                break
    end = min(hi, end, dur)
    out, cur = [], start
    for s0, s1 in sil:
        s0, s1 = max(s0, start), min(s1, end)
        if s1 - s0 <= max_pause + 0.05 or s0 <= cur:
            continue
        keep = max_pause / 2
        left = s0 + keep
        if quiet is not None:   # the pause starts at the floor, a soft ending runs on under it: keep to where it
            died = next((q0 for q0, q1 in quiet if q1 > s0), s1)   # dies, and a breath after a line's last word
            died = min(max(died, s0), s0 + TAIL_MAX)
            before = [w for w in words[a:b + 1] if w["end"] <= s0 + 0.15]
            line_end = bool(before) and before[-1]["text"][-1:] in ".?!"
            left = min(max(left, died + (BREATH if line_end else 0.04)), s1 - keep)
        if s1 >= end - 0.01:   # the pause runs to the piece's end: end there (no sliver of quiet after it)
            end = min(end, left)
            break
        out.append([cur, left])
        cur = s1 - keep
    out.append([cur, end])
    return out


def snap(rs):
    """Frame grid: starts floored, ends ceiled; overlapping or touching ranges of the same source merged; a range
    under two frames dropped."""
    f = 1 / FPS
    out = []
    for a, b in rs:
        a, b = int(a / f) * f, -int(-b / f) * f
        if b - a < 2 * f - 1e-6:
            continue
        if out and a <= out[-1][1] + 1e-6 and a >= out[-1][0]:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return [[round(a, 6), round(b, 6)] for a, b in out]


def build(edit, take, max_pause=0.3, floor=-35):
    ed = Path(edit)
    words = words_of(ed)
    spans = load(ed / "spans.json", {"remove": []})
    if isinstance(spans, list):
        spans = {"remove": spans}
    gone, hook, ok = resolve(spans, words)
    dur = duration(take)
    keeps, cut_words, pos = cut_at(words, gone, hook, take, dur, max_pause, floor)
    caught = []
    for _ in range(3):   # a cut restart can leave the next one back to back: look again, three times at most
        more = cut_restarts(cut_words, gone, set(hook), ok)
        if not more:
            break
        caught += more
        for a, b, _, _ in more:
            gone.update(range(a, b + 1))
        keeps, cut_words, pos = cut_at(words, gone, hook, take, dur, max_pause, floor)
    save(ed / "decisions.json", keeps)
    save(ed / "words.json", [w for w in cut_words if w["text"] != UNHEARD])   # captions and cues: real words only
    # the paper edit: the cut as text on its own clock, then what went and why
    lines = [f"# Paper edit: {dur:.1f}s -> {pos:.1f}s ({len(keeps)} pieces)", ""]
    if hook:
        lines += [f"Hook first: [{hook[0]}-{hook[-1]}] \"{' '.join(words[i]['text'] for i in hook)}\"", ""]
    cw = cut_words
    for a, b in phrases(cw):
        lines.append(f"{clock(cw[a]['start'])}  " + " ".join(w["text"] for w in cw[a:b + 1]))
    lines += ["", "## Cut", ""]
    for s in spans.get("remove", []):
        what = f"[{s['from']}-{s.get('to', s['from'])}] " + " ".join(words[i]["text"] for i in range(int(s["from"]), int(s.get("to", s["from"])) + 1)) \
            if "from" in s else f"\"{s.get('text')}\""
        lines.append(f"- {what}" + (f"  ({s['why']})" if s.get("why") else ""))
    for a, b, said, at in caught:
        lines.append(f"- [{a}-{b}] " + " ".join(words[i]["text"] for i in range(a, b + 1)) + "  (restart, cut by build)")
    (ed / "paper-edit.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    gaps = gaps_of(cw)
    print(f"cut {dur:.1f}s -> {pos:.1f}s, {len(keeps)} pieces, {len(gaps)} gaps over 0.3 s -> decisions.json, words.json, paper-edit.md")
    for a, b, said, at in caught:
        print(f"  restart cut: [{a}-{b}] \"{said}\", said again at {clock(at)} (said twice on purpose: add "
              f"{{\"from\": {a}, \"to\": {b}}} to spans.json \"repeat_ok\")")
    for at, g, x, y in gaps:
        print(f"  gap {g:.2f}s at {clock(at)}  \"{x}\" | \"{y}\"" + ("   <- dead air?" if dead_air(x, y) else ""))
    if any(dead_air(x, y) for _, _, x, y in gaps):
        # the room is louder than the floor: what each higher floor would leave, measured now, so one more build
        # at the right floor replaces trying them one by one (nothing is written for these)
        # the floor to build at is where trying them in turn would stop: the first that clears them, else the last
        higher, clear = [f for f in FLOORS if f > floor], None
        for f in higher:
            left = [(at, x, y) for at, _, x, y in gaps_of(cut_at(words, gone, hook, take, dur, max_pause, f)[1])
                    if dead_air(x, y)]
            print(f"  at --floor {f}: " + (", ".join(f"{clock(at)} \"{x}\" | \"{y}\"" for at, x, y in left)
                                           + " still dead air?" if left else "no dead air left"))
            if not left and clear is None:
                clear = f
        if higher:
            print(f"  -> build again with --floor {clear if clear is not None else higher[-1]}"
                  + ("" if clear is not None else " (none clears them: they may be real pauses)"))
    return 0


FLOORS = (-35, -30, -25)   # the silence floors build tries, quietest room first


def dead_air(x, y):
    """A gap after a word that ends no sentence or clause, with no number around it: quiet the floor did not hear."""
    return not (x[-1:] in ".?!,:" or re.search(r"\d", x + y))


def gaps_of(cw):
    return [(cw[k]["end"], cw[k + 1]["start"] - cw[k]["end"], cw[k]["text"], cw[k + 1]["text"])
            for k in range(len(cw) - 1) if cw[k + 1]["start"] - cw[k]["end"] > 0.3]


def cut_at(words, gone, hook, take, dur, max_pause, floor):
    """(keeps, cut words, cut length) for one silence floor."""
    sil = silences(take, floor)
    quiet = silences(take, floor - TAIL_DB)
    order = [hook] if hook else []
    order += runs([i for i in range(len(words)) if i not in gone and i not in set(hook)])
    src = []
    for r in order:
        src += [(r, x) for x in snap(ranges_for(r, words, sil, max_pause, dur, quiet))]
    keeps, placed, pos = [], {}, 0.0
    for r, (a, b) in src:
        keeps.append({"start": a, "end": b})
        for i in r:   # each word goes where most of it was kept (a word timed across a tightened pause too)
            w = words[i]
            got = min(b, w["end"]) - max(a, w["start"])
            if got > 0 and got > placed.get(i, (0,))[0]:
                placed[i] = (got, {"text": w["text"], "start": round(max(a, w["start"]) - a + pos, 3),
                                   "end": round(min(b, w["end"]) - a + pos, 3), "type": "word", "src": i})
        pos += b - a
    cut_words = sorted((x for _, x in placed.values()), key=lambda x: x["start"])
    return keeps, cut_words, pos


# ---------------------------------------------------------------- the script panel

def script_map(edit):
    """[{"n", "text", "status": "kept" | "cut" | "partly" | "not said", "popup", "broll"}] for each script line.
    A line is matched to its keeper take in the raw transcript, then checked against what the cut kept."""
    ed = Path(edit)
    lines = script_lines(ed)
    if not lines:
        return []
    try:
        raw = words_of(ed)
    except (OSError, ValueError):
        return [{"n": n, "text": t, "status": "not cut yet", "popup": None, "broll": False} for n, t in enumerate(lines, 1)]
    cut = load(ed / "words.json", [])
    kept = {w.get("src") for w in cut if "src" in w}
    plan = load(ed / "capcut.json", {})
    src_to_cut = {w["src"]: w for w in cut if "src" in w}
    toks = [norm(w["text"]) for w in raw]
    out = []
    for n, t in enumerate(lines, 1):
        hits = match_line(t, raw, toks)
        row = {"n": n, "text": t, "status": "not said", "popup": None, "broll": False}
        if hits:
            if kept:
                best = max(hits, key=lambda h: sum(i in kept for i in range(h[1], h[2] + 1)) + h[0])
            else:
                best = hits[-1]
            span = range(best[1], best[2] + 1)
            k = sum(i in kept for i in span)
            row["status"] = "not cut yet" if not cut else ("kept" if k >= 0.8 * len(span) else "cut" if k == 0 else "partly")
            times = [src_to_cut[i] for i in span if i in src_to_cut]
            if times:
                a, b = times[0]["start"], times[-1]["end"]
                cues = {norm(w["text"]) for w in times}
                for p in plan.get("popups", []) + ([plan["cta"]] if plan.get("cta") else []):
                    if (p.get("word") and norm(p["word"]) in cues) or (p.get("at") is not None and a <= p["at"] <= b):
                        row["popup"] = p.get("text", "").replace("\n", " ")
                row["broll"] = any(r.get("start", -1) < b and r.get("end", r.get("start", 0) + 2) > a for r in plan.get("broll", []))
        out.append(row)
    return out


# ---------------------------------------------------------------- demo

def demo():
    import shutil
    import tempfile
    if not shutil.which("ffmpeg"):
        print("demo skipped: no ffmpeg")
        return 0
    with tempfile.TemporaryDirectory() as t:
        ed = Path(t)
        take = ed / "take.wav"
        # 10 s: tone (speech) 0-2, quiet 2-4, tone 4-10 with a quiet 6.5-7.5 inside a kept phrase
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                        "aevalsrc='if(lt(t,2)+between(t,4,6.5)+gt(t,7.5),0.5*sin(440*2*PI*t),0)':d=10:s=16000",
                        "-y", str(take)], check=True)
        W = [("Una,", 0.1, 0.5), ("ito", 0.6, 0.8), ("ay", 0.85, 1.0), ("ang", 1.05, 1.2), ("mali", 1.3, 1.9),
             ("Una,", 4.0, 4.3), ("ito", 4.35, 4.6), ("ay", 4.65, 4.8), ("ang", 4.85, 5.0), ("tama.", 5.2, 6.4),
             ("um", 7.6, 7.9), ("Pangalawa,", 8.0, 8.6), ("follow", 8.7, 9.1), ("me.", 9.2, 9.8)]
        save(ed / "words.raw.json", [{"text": a, "start": b, "end": c, "type": "word"} for a, b, c in W])
        words = words_of(ed)
        assert repeats(words)[0][:2] == (0, 5), repeats(words)
        assert "[10] um" in candidates(words, ed)
        assert transcript_text(words).startswith("[0-4] 0.10-1.90  Una, ito ay ang mali")
        (ed / "script.md").write_text("Una, ito ay tama.\nPangalawa, follow me.\nWala ito.\n", encoding="utf-8")
        save(ed / "spans.json", {"remove": [{"from": 0, "to": 4, "why": "retake"}, {"text": "um"}],
                                 "hook": {"from": 11, "to": 13}})
        assert build(ed, take) == 0
        keeps = load(ed / "decisions.json")
        cw = load(ed / "words.json")
        assert [w["text"] for w in cw] == ["Pangalawa,", "follow", "me.", "Una,", "ito", "ay", "ang", "tama."], cw
        assert keeps[0]["start"] >= 7.9 - 1e-6, "the hook never reaches into the removed um"
        total = sum(k["end"] - k["start"] for k in keeps)
        assert total < 5.1, f"the 1 s quiet after tama. (before the cut um) kept to --max-pause ({total:.2f}s)"
        for k in keeps:
            assert abs(k["start"] * FPS - round(k["start"] * FPS)) < 1e-3, "frame grid"
        save(ed / "capcut.json", {"popups": [{"word": "Una,", "text": "ONE"}], "broll": [{"start": 0.1, "end": 1.0}]})
        m = script_map(ed)
        assert [r["status"] for r in m] == ["kept", "kept", "not said"], m
        assert m[0]["popup"] == "ONE" and m[1]["broll"] and not m[0]["broll"], m
        save(ed / "spans.json", {"remove": [{"text": "Una, ito"}]})
        try:
            build(ed, take)
            raise AssertionError("a phrase said twice was guessed")
        except SystemExit as e:
            assert "said 2 times" in str(e)
        # a restart left in by the spans: build cuts the first try; repeat_ok keeps both
        save(ed / "spans.json", {"remove": [{"text": "um"}]})
        assert build(ed, take) == 0
        assert [w["text"] for w in load(ed / "words.json")][:5] == ["Una,", "ito", "ay", "ang", "tama."], \
            "the first try (Una, ito ay ang mali) went: its 4 words come again 2 s later"
        assert "(restart, cut by build)" in (ed / "paper-edit.md").read_text(encoding="utf-8")
        save(ed / "spans.json", {"remove": [{"text": "um"}], "repeat_ok": [{"from": 0, "to": 4}]})
        assert build(ed, take) == 0 and load(ed / "words.json")[0]["text"] == "Una," and len(load(ed / "words.json")) == 13
        save(ed / "spans.json", {"remove": [{"from": 0, "to": 4, "why": "retake"}, {"text": "um"}],
                                 "hook": {"from": 11, "to": 13}})
        assert build(ed, take) == 0
        got = words_list(ed, [(0, 1.0)], ["follow me", "nope"])   # the cut's clock: the hook plays first
        assert got[0] == "0-1:" and got[1].startswith("[0-") and "Pangalawa,@0." in got[1], got
        assert got[-3] == '"follow me": 1 time(s)' and ">follow me.< Una, ito" in got[-2], got
        assert got[-1] == '"nope": not said', got
        got = words_list(ed, [(4.0, 4.7)], ["Una ito"], raw=True)
        assert got[1] == "[5-7] 4.00-4.80  Una,@4.00 ito@4.35 ay@4.65", got
        assert got[2] == '"Una ito": 2 time(s)' and got[3].startswith("[0-1] 0.10-0.80  >Una, ito< ay"), got
        assert words_list(ed, [(99, 100)], [])[0] == "99-100: no words"
    # hear: a word stretched over a false start, speech no word covers, a skipped opening; all on a made-up sound
    W2 = [{"text": t, "start": x, "end": y, "type": "word"} for t, x, y in
          [("managers", 3.0, 3.5), ("48.4", 3.5, 5.3), ("yung", 5.3, 5.5), ("condition.", 5.6, 6.0),
           ("Bumaba", 7.0, 7.4), ("pa.", 7.4, 7.6)]]
    sil = [(0.0, 0.2), (2.2, 3.0), (3.55, 3.6), (3.85, 4.6), (6.1, 6.4), (6.7, 7.0), (7.7, 9.0)]
    #  speech: 0.2-2.2 (no words: a skipped opening), 3.6-3.85 "for-", 4.6-5.3 "48.4", 6.4-6.7 "Bum-"
    sus = suspects(W2, sil, 9.0)
    assert sus == [("hear", 0, 2, 0.2, 5.3), ("gap", 4, 4, 6.4, 6.7)], sus   # the skip and the stretch heard as one
    heard = {"0.2-5.3": [{"text": t, "start": x, "end": y, "type": "word"}
                         for t, x, y in [("Humihina", 0.3, 2.1), ("managers", 3.0, 3.5)]]}   # 48.4 not heard again
    got = splice(W2, sus, heard, sil)
    txt = [w["text"] for w in got]
    assert txt == ["Humihina", "managers", UNHEARD, "48.4", "yung", "condition.", UNHEARD, "Bumaba", "pa."], txt
    assert got[3]["start"] == 4.6, "a missed word lands on the burst it ends in, the false start is a [?]"
    assert all(w.get("heard") for w in got[:4] + got[6:7]) and not got[4].get("heard")
    assert suspects(got, sil, 9.0) == [], "nothing left to hear"
    # a short burst straight into the next word is that word's first syllable, not a [?]
    assert suspects([W2[3], dict(W2[4], start=6.7)], [(0.0, 5.6), (6.1, 6.4), (7.7, 9.0)], 9.0) == []
    # the tail: a piece runs on to where the sound dies, never into the next word
    w3 = [{"text": "contents.", "start": 1.0, "end": 1.6}, {"text": "next", "start": 3.0, "end": 3.4}]
    assert abs(ranges_for([0], w3, [], 0.3, 5.0, [(1.9, 2.5)])[-1][1] - 2.2) < 1e-6, "a line end: sound, then BREATH"
    assert abs(ranges_for([0], w3, [(1.9, 2.1)], 0.3, 5.0, [(1.9, 2.5)])[-1][1] - 2.02) < 1e-6, "short of the next sound"
    w4 = [dict(w3[0], text="contents,"), w3[1]]
    assert abs(ranges_for([0], w4, [], 0.3, 5.0, [(1.9, 2.5)])[-1][1] - 1.94) < 1e-6, "mid-line: no breath"
    assert abs(ranges_for([0], w3, [], 0.3, 5.0, [])[-1][1] - 2.9) < 1e-6, "no quiet: TAIL_MAX on"
    assert abs(ranges_for([0], w3[:1], [], 0.3, 1.8, [])[-1][1] - 1.8) < 1e-6, "never past the take"
    assert abs(ranges_for([0], w3, [], 0.3, 5.0)[-1][1] - 1.7) < 1e-6, "no tail data: POST as before"
    # restarts: back to back, trailed off, three tries, and what is said twice on purpose
    ws = lambda t, gap=0.3: [{"text": x, "start": n * gap, "end": n * gap + 0.25} for n, x in enumerate(t.split())]  # noqa: E731
    assert restarts(ws("Hi guys mag -isa lang ako mag -isa lang ako and")) == [(2, 6, 4)]
    assert restarts(ws("Limang push -ups? Limang push -ups, yun lang?")) == [(0, 3, 3)]
    assert restarts(ws("ito ay ang tama um ito ay ang tama.")) == [(0, 5, 4)], "the trailed-off um goes with it"
    assert restarts(ws("limang pushups limang pushups lang")) == [(0, 2, 2)]
    assert restarts(ws("a b c a b c a b c")) == [], "under 3 letters: no word to go by"
    assert restarts(ws("kain tayo kain tayo kain tayo na")) == [(0, 2, 2), (2, 4, 2)], "three tries: the last stays"
    assert restarts(ws("Grabe talaga. Grabe talaga.")) == [], "two words, a sentence between: on purpose"
    assert restarts(ws("Not bad, not bad, sakto")) == [], "two words, a comma between: on purpose"
    assert restarts(ws("go go go go")) == [], "the same word over and over"
    assert restarts(ws("punta ko dito punta ko doon")) == [], "two words with words between: a pattern, not a restart"
    assert restarts(ws("mag -isa lang ako mag -isa lang ako", 5.0)) == [], "seconds apart: not a restart"
    assert restarts(ws("mag -isa lang ako mag -isa lang ako"), ok={5}) == []
    print("cut demo ok")
    return 0


def main(argv):
    if argv[:1] == ["demo"]:
        return demo()
    opt = lambda k, d: type(d)(argv.pop(argv.index(k) + 1)) if k in argv else d   # noqa: E731
    lang = argv.pop(argv.index("--lang") + 1) if "--lang" in argv else None
    finds = []
    while "--find" in argv:
        finds.append(argv.pop(argv.index("--find") + 1))
        argv.remove("--find")
    raw = "--raw" in argv
    max_pause, floor = opt("--max-pause", 0.3), opt("--floor", -35)
    argv = [a for a in argv if not a.startswith("--")]
    if argv[:1] == ["prep"] and len(argv) == 3:
        return prep(argv[1], argv[2], lang)
    if argv[:1] == ["build"] and len(argv) == 3:
        return build(argv[1], argv[2], max_pause, floor)
    if argv[:1] == ["words"] and len(argv) >= 2:
        print("\n".join(words_list(argv[1], [tuple(float(x) for x in w.split("-")) for w in argv[2:]], finds, raw)))
        return 0
    if argv[:1] == ["scriptmap"] and len(argv) == 2:
        print(json.dumps(script_map(argv[1]), indent=1, ensure_ascii=False))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]) or 0)

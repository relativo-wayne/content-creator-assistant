#!/usr/bin/env python3
"""The cut, on paper: code finds where a cut could go and does the timing; Claude decides what goes.

    py cut.py prep <edit_dir> <take> [--lang tl]   transcribe the take (words.raw.json), then transcript.txt and
                                                   candidates.md: what Claude reads to decide the cut
    py cut.py build <edit_dir> <take> [--max-pause 0.3] [--floor -35]
                                                   spans.json -> decisions.json, words.json, paper-edit.md, and the
                                                   gaps left over 0.3 s (each must be a sentence end or a number)
    py cut.py scriptmap <edit_dir>                 script.md line by line: kept, cut or partly cut, and which lines
                                                   carry a pop-up or b-roll (the job page's script panel)
    py cut.py demo                                 self-check on a made-up take

transcript.txt: the take as phrases, each with its word numbers and seconds:
    [12-20] 3.20-5.10  so the thing about the bank is
Claude writes spans.json from it, by word number (or quoting, when that is easier):
    {"remove": [{"from": 12, "to": 20, "why": "retake, said again at 8.1"},
                {"text": "teka ulit", "after": 30.0, "why": "talking to self"}],
     "hook":   {"from": 140, "to": 152}}
"remove" ranges are inclusive word numbers. "hook" (optional) plays first: those words move to the start of the
cut. A quoted phrase said more than once needs "after" (seconds) to say which one: the first match is never guessed.

build keeps every other word, back to back, with a little air around each word (PRE before, POST after) that never
reaches into a removed word. Pauses inside what is kept are measured from the audio (ffmpeg silencedetect at the
noise floor, -35 dB by default: a room hum hides pauses from a higher floor) and any silence over --max-pause is
tightened to it. Every edge snaps to the 30 fps frame grid.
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
PHRASE_GAP = 0.45             # a pause this long starts a new transcript line
REPEAT_WINDOW = 40.0          # words said again within this many seconds: a restart or a retake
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
    words = words_of(ed)
    (ed / "transcript.txt").write_text(transcript_text(words), encoding="utf-8")
    (ed / "candidates.md").write_text(candidates(words, ed), encoding="utf-8")
    print(f"{len(words)} words, {words[-1]['end'] if words else 0:.1f}s -> transcript.txt, candidates.md")
    return 0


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
    """spans.json -> (set of removed word numbers, [hook word numbers]). Errors name what to fix."""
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
    return gone, hook


def runs(idx):
    """Consecutive word numbers grouped: [3,4,5,9,10] -> [[3,4,5],[9,10]]."""
    out = []
    for i in idx:
        if out and i == out[-1][-1] + 1:
            out[-1].append(i)
        else:
            out.append([i])
    return out


def ranges_for(run, words, sil, max_pause, dur):
    """Source ranges for one run of kept words: air around the edges that never reaches a removed word, and every
    silence over max_pause inside it tightened to max_pause."""
    a, b = run[0], run[-1]
    lo = words[a - 1]["end"] if a > 0 else 0.0
    hi = words[b + 1]["start"] if b + 1 < len(words) else dur
    start = max(lo, words[a]["start"] - PRE, 0.0)
    end = min(hi, words[b]["end"] + POST, dur)
    out, cur = [], start
    for s0, s1 in sil:
        s0, s1 = max(s0, start), min(s1, end)
        if s1 - s0 <= max_pause + 0.05 or s0 <= cur:
            continue
        keep = max_pause / 2
        out.append([cur, s0 + keep])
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
    gone, hook = resolve(spans, words)
    dur = duration(take)
    sil = silences(take, floor)
    order = [hook] if hook else []
    order += runs([i for i in range(len(words)) if i not in gone and i not in set(hook)])
    src = []
    for r in order:
        src += [(r, x) for x in snap(ranges_for(r, words, sil, max_pause, dur))]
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
    save(ed / "decisions.json", keeps)
    save(ed / "words.json", cut_words)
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
    (ed / "paper-edit.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    gaps = [(cw[k]["end"], cw[k + 1]["start"] - cw[k]["end"], cw[k]["text"], cw[k + 1]["text"])
            for k in range(len(cw) - 1) if cw[k + 1]["start"] - cw[k]["end"] > 0.3]
    print(f"cut {dur:.1f}s -> {pos:.1f}s, {len(keeps)} pieces, {len(gaps)} gaps over 0.3 s -> decisions.json, words.json, paper-edit.md")
    for at, g, x, y in gaps:
        print(f"  gap {g:.2f}s at {clock(at)}  \"{x}\" | \"{y}\"" + ("" if x[-1:] in ".?!,:" or re.search(r"\d", x + y)
                                                                  else "   <- dead air? raise --floor and build again"))
    return 0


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
        assert total < 5.0, f"the 1 s quiet after tama. tightened ({total:.2f}s)"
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
    print("cut demo ok")
    return 0


def main(argv):
    if argv[:1] == ["demo"]:
        return demo()
    opt = lambda k, d: type(d)(argv.pop(argv.index(k) + 1)) if k in argv else d   # noqa: E731
    lang = argv.pop(argv.index("--lang") + 1) if "--lang" in argv else None
    max_pause, floor = opt("--max-pause", 0.3), opt("--floor", -35)
    argv = [a for a in argv if not a.startswith("--")]
    if argv[:1] == ["prep"] and len(argv) == 3:
        return prep(argv[1], argv[2], lang)
    if argv[:1] == ["build"] and len(argv) == 3:
        return build(argv[1], argv[2], max_pause, floor)
    if argv[:1] == ["scriptmap"] and len(argv) == 2:
        print(json.dumps(script_map(argv[1]), indent=1, ensure_ascii=False))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]) or 0)

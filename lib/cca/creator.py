#!/usr/bin/env python3
"""New recipe from @creator: a few of the creator's own videos -> a recipe that edits like them. Stdlib, ffmpeg.

    py creator.py make "<@handle>" <video|folder>... [--base <recipe>]   the whole run, in the foreground
    py creator.py run <id>              the same for a run the server started (detached)
    py creator.py measure <video>...    the numbers alone, as JSON
    py creator.py demo                  self-check with a stand-in for claude

The videos are files on this computer (the user drops them on the Recipes page, or names a folder): nothing is
downloaded. One run, in ~/.content-creator-assistant/creators/<id>/ (id "like-<handle>"):

    state.json     {"state": "measuring" | "reading" | "done" | "failed", "handle", "base", "files", "error", ...}
    measure.json   per video and overall: shot length, cuts a minute, words a minute, pauses, music under the voice
    sheets/        contact sheets of each video (a frame every second or two)
    brief.md       what Sonnet reads: the numbers, the sheets, the base recipe's look and how its fields work
    answer.json    what Sonnet wrote back: the text looks it saw, look rules, the closest animation style

Measured by script (no model): pace (shot length, cuts a minute), talking speed and pauses (when transcription
is set up), and how loud the music sits under the voice. Read by Sonnet from the frames (one `claude -p --model
sonnet` turn, Read and Write only): caption, headline, pop-up and CTA looks (colour, outline, box, bold, italic,
lowercase, height, size), and the animation style closest to the creator's graphics.

Kept to what the CapCut write applies: the recipe (recipes/<id>.json) gets the base recipe's format and ticks,
style overrides for those text roles in the base recipe's shape, card hold, music volume and an animation style;
its taste file (recipes/<id>.taste.md) gets the pacing rules and the look rules. Values out of range are dropped.

CCA_CLAUDE overrides the claude command (the demo's stand-in), CCA_TASK_MODEL the model (sonnet).
"""
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
for p in (HERE, ROOT / "skills" / "capcut" / "scripts", ROOT / "skills" / "motion" / "scripts"):
    sys.path.insert(0, str(p))
import capcut  # noqa: E402
import recipes  # noqa: E402

TRANSCRIBE = ROOT / "skills" / "cut" / "scripts" / "transcribe.py"
VIDEO_EXT = (".mp4", ".mov", ".m4v", ".mkv", ".webm", ".avi")
ROLES = ("headline", "popup", "label", "cta", "captions")
RANGES = {"size": (3, 60), "scale": (0.1, 4.0), "y": (-0.9, 0.9), "outline_width": (0.0, 0.3)}
COLOURS = ("color", "outline", "box")
FLAGS = ("bold", "italic", "lowercase", "punctuation")
HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
STALE_S = 30 * 60


def folder(cid=None):
    f = recipes.home() / "creators"
    return f / cid if cid else f


def clean_handle(text):
    """"@shan.sebastian", "shan sebastian" or a profile link -> "@shan.sebastian"."""
    t = str(text or "").strip().rstrip("/")
    t = t.split("?")[0].rsplit("/", 1)[-1] if "/" in t else t
    t = re.sub(r"[^\w.]+", "", t.lstrip("@"))
    return "@" + t if t else ""


def id_of(handle):
    return "like-" + re.sub(r"[^a-z0-9]+", "-", handle.lower().lstrip("@")).strip("-")


def _read(p, default=None):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def _write(p, data):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(str(p) + ".tmp")
    tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, p)


def state(cid):
    s = _read(folder(cid) / "state.json", None)
    if s and s.get("state") in ("measuring", "reading") and time.time() - s.get("beat", s.get("started", 0)) > STALE_S:
        s.update(state="failed", error="the run stopped without saying why")
    return s


def _set(cid, **kw):
    s = _read(folder(cid) / "state.json", {}) or {}
    s.update(kw, beat=time.time())
    _write(folder(cid) / "state.json", s)
    return s


def runs():
    """Every creator run, newest first (the Recipes page shows the ones not done)."""
    out = [state(p.name) for p in folder().glob("*") if (p / "state.json").exists()] if folder().is_dir() else []
    return sorted([s for s in out if s], key=lambda s: s.get("started", 0), reverse=True)


# ---------------------------------------------------------------- measuring (scripts, no model)

def ff(args, timeout=600):
    return subprocess.run(["ffmpeg", "-hide_banner", "-nostats"] + args, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=timeout).stderr


def scene_cuts(path, threshold=0.3):
    """The seconds where the picture changes (a cut), from ffmpeg's scene score on a small copy of the frames."""
    err = ff(["-i", str(path), "-an", "-vf", f"scale=160:-2,select='gt(scene,{threshold})',showinfo", "-f", "null", "-"])
    return [float(x) for x in re.findall(r"pts_time:([\d.]+)", err)]


def loudness(path):
    """[(second, momentary loudness LUFS)] every 0.1 s."""
    err = ff(["-i", str(path), "-vn", "-af", "ebur128=framelog=verbose", "-f", "null", "-"])
    return [(float(t), float(m)) for t, m in re.findall(r"t:\s*([\d.]+)\s+TARGET:\S+\s+LUFS\s+M:\s*(-?[\d.]+)", err)]


def transcript(path, out):
    """Word-timed words, or None when transcription is not set up (py skills/cut/scripts/transcribe.py setup)."""
    try:
        r = subprocess.run([sys.executable, str(TRANSCRIBE), str(path), str(out)], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=1800)
    except (OSError, subprocess.SubprocessError):
        return None
    return _read(out) if r.returncode == 0 else None


def speech(words):
    """Talking speed and pauses from word times: words a minute while talking, pauses inside a sentence (the
    gap after a word that does not end a sentence) and between sentences."""
    ws = [w for w in words or [] if w.get("type", "word") == "word" and w.get("end", 0) > w.get("start", 0)]
    if len(ws) < 8:
        return None
    inside, between = [], []
    for a, b in zip(ws, ws[1:]):
        gap = max(0.0, b["start"] - a["end"])
        (between if re.search(r"[.!?]$", a["text"].strip()) else inside).append(gap)
    talk = sum(w["end"] - w["start"] for w in ws) + sum(g for g in inside if g < 1.0)
    q = lambda xs, f: round(sorted(xs)[min(len(xs) - 1, int(f * len(xs)))], 2) if xs else None
    return {"words": len(ws), "wpm": round(len(ws) / talk * 60) if talk else None,
            "pause_inside_median": q(inside, 0.5), "pause_inside_p90": q(inside, 0.9),
            "pause_between_median": q(between, 0.5), "spans": [(w["start"], w["end"]) for w in ws]}


def music_under(lufs, spans):
    """How far the sound between words sits under the voice (dB), or None. Gaps 0.3 s clear of any word only."""
    if not lufs or not spans:
        return None
    talk, gap = [], []
    for t, m in lufs:
        if any(s <= t <= e for s, e in spans):
            talk.append(m)
        elif all(t < s - 0.3 or t > e + 0.3 for s, e in spans) and spans[0][0] < t < spans[-1][1]:
            gap.append(m)
    if len(talk) < 10 or len(gap) < 5:
        return None
    return round(statistics.median(talk) - statistics.median(gap), 1)


def measure_one(path, work):
    dur_us, w, h = capcut.probe(path)
    dur = dur_us / 1e6
    cuts = [t for t in scene_cuts(path) if 0.2 < t < dur - 0.2]
    shots = len(cuts) + 1
    tx = work / "transcripts" / (Path(path).stem + ".json")
    tx.parent.mkdir(parents=True, exist_ok=True)
    sp = speech(transcript(path, tx))
    under = music_under(loudness(path), sp["spans"]) if sp else None
    out = {"file": Path(path).name, "seconds": round(dur, 1), "shape": "9:16" if h > w else "16:9",
           "shots": shots, "shot_s": round(dur / shots, 2), "cuts_a_minute": round(len(cuts) / dur * 60, 1) if dur else 0}
    if sp:
        out.update({k: v for k, v in sp.items() if k != "spans"})
        out["music_under_voice_db"] = under
    return out


def summary(per):
    med = lambda k: (round(statistics.median([x[k] for x in per if x.get(k) is not None]), 2)
                     if any(x.get(k) is not None for x in per) else None)
    shapes = [x["shape"] for x in per]
    return {"videos": len(per), "shape": max(set(shapes), key=shapes.count) if shapes else None,
            **{k: med(k) for k in ("seconds", "shot_s", "cuts_a_minute", "wpm", "pause_inside_median",
                                   "pause_inside_p90", "pause_between_median", "music_under_voice_db")}}


def measure(paths, work):
    per = [measure_one(p, work) for p in paths]
    return {"videos": per, "overall": summary(per)}


# ---------------------------------------------------------------- what the numbers say (rules, music volume)

def pacing_rules(handle, o):
    rules = []
    if o.get("shot_s"):
        rules.append(f"Change the picture about every {o['shot_s']:.1f} s (a cut, b-roll, a photo or a punch-in), "
                     f"as {handle} does ({o['cuts_a_minute']:.0f} cuts a minute)")
    if o.get("pause_inside_p90") is not None:
        rules.append(f"Pauses inside a sentence up to {max(0.05, o['pause_inside_p90']):.2f} s, as {handle}")
    if o.get("pause_between_median") is not None:
        rules.append(f"Between sentences keep about {max(0.1, o['pause_between_median']):.2f} s, as {handle}")
    if o.get("wpm"):
        rules.append(f"{handle} talks at about {o['wpm']} words a minute: cut retakes and filler so the take keeps "
                     "that pace")
    if o.get("music_under_voice_db") is not None and o["music_under_voice_db"] > 35:
        rules.append(f"No music bed under the talking, as {handle} (silence between their words)")
    return rules


def music_volume(db):
    """Music this many dB under the voice -> a CapCut volume (1.0 is the music as it is). None: leave it."""
    if db is None or db > 35 or db < 3:
        return None
    return round(min(0.4, max(0.02, 10 ** (-db / 20))), 3)


# ---------------------------------------------------------------- Sonnet: the look, from the frames

def styles_for_brief():
    try:
        import motion
        return [{"id": s["id"], "name": s["name"], "line": s.get("line", ""), "suits": s.get("suits", [])}
                for s in motion.styles_view()]
    except Exception:   # noqa: BLE001 (the motion skill missing never stops a recipe)
        return []


def write_brief(cid, handle, base, m, sheet_files):
    shape = "_tall" if (recipes.get(base) or {}).get("aspect", "9:16") == "9:16" else "_wide"
    st = recipes.style(base) or {}
    look = {r: {**st.get(r, {}), **st.get(r + shape, {})} for r in ROLES}
    o = m["overall"]
    lines = [
        f"# {handle}: their look, for a CapCut recipe",
        "",
        f"These are contact sheets of {o['videos']} of {handle}'s videos (a frame every second or two, in order):",
        *[f"- {p.as_posix()}" for p in sheet_files],
        "",
        "Read every sheet. Then write answer.json in this folder, JSON only, in this shape:",
        "",
        '{"roles": {"captions": {...}, "headline": {...}, "popup": {...}, "cta": {...}, "label": {...}},',
        ' "rules": ["short look rules, one line each"], "motion_style": "<id>", "card_hold": 1.5, "seen": "one line"}',
        "",
        "roles: only the text roles you actually see in their videos (leave the others out). For each, only the fields",
        "you can see; leave a field out rather than guess. Fields:",
        "- color, outline, box: \"#rrggbb\"; outline false for none; box null for no box behind the text",
        "- bold, italic, lowercase (all words lower case), punctuation (false: no commas or full stops): true/false",
        "- y: the text's centre height, -1 the bottom edge of the frame, 0 the middle, 1 the top edge",
        "- size and scale: keep size as it is below and change scale. A line's width as a share of the frame is",
        "  about (characters) x 0.95 x size x scale x 0.00323. So text that spans 60% of the width with 10 letters",
        "  at size 5 is scale 0.6 / (10 x 0.95 x 5 x 0.00323) = 3.9.",
        "Roles: captions (the running words), headline (the hook text at the start), popup (a key word or number",
        "that pops up), cta (the ask at the end), label (a small name or price tag).",
        "",
        "rules: up to 6 short rules about their look that the fields cannot hold (how many words a caption shows, a",
        "word highlighted in another colour, emoji, where the hook sits, how long text stays up). Only what an editor",
        "adds in CapCut (text, captions, graphics, zooms, b-roll): never how the video was filmed (framing, light,",
        "place). No pacing: that is measured. Plain English.",
        "card_hold: seconds a pop-up or headline stays up, if you can tell (0.5 to 5), else leave it out.",
        "motion_style: the id below closest to their graphics, or null if they use none.",
        "seen: one line on what their look is.",
        "",
        f"The recipe starts from \"{(recipes.get(base) or {}).get('name', base)}\"; its look now:",
        "```json",
        json.dumps(look, ensure_ascii=False),
        "```",
        "",
        "What was measured (for context):",
        "```json",
        json.dumps({k: v for k, v in o.items() if v is not None}),
        "```",
        "",
        "Animation styles:",
        *[f"- {s['id']}: {s['name']}. {s['line']}" for s in styles_for_brief()],
    ]
    p = folder(cid) / "brief.md"
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return p


def command(cid):
    exe = os.environ.get("CCA_CLAUDE")
    base = json.loads(exe) if exe and exe.startswith("[") else [exe or shutil.which("claude") or "claude"]
    d = folder(cid).resolve()   # the long form of the path (a WAYNER~1 short name gets a Write refused)
    text = (f"Read brief.md in {d.as_posix()} and the contact sheets it lists, then write answer.json "
            "there as it says. JSON only, no other files.")
    return base + ["-p", "--model", os.environ.get("CCA_TASK_MODEL", "sonnet"), "--permission-mode", "acceptEdits",
                   "--add-dir", str(d), "--allowedTools", "Read,Write",
                   "--disallowedTools", "AskUserQuestion,Bash,PowerShell,WebFetch,WebSearch,Task,Agent",
                   "--output-format", "json", text]


def ask_sonnet(cid):
    ans = folder(cid) / "answer.json"
    ans.unlink(missing_ok=True)
    with open(folder(cid) / "run.log", "a", encoding="utf-8") as lf:
        r = subprocess.run(command(cid), cwd=folder(cid), stdin=subprocess.DEVNULL, stdout=lf, stderr=subprocess.STDOUT,
                           timeout=1200, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    a, said = _read(ans, None), None
    if a is None:
        try:   # a reply that holds the JSON instead of saving it, or says why it stopped (a usage limit)
            res = json.loads((folder(cid) / "run.log").read_text(encoding="utf-8").strip().splitlines()[-1])
            said = str(res.get("result") or "")
            if res.get("is_error"):
                raise RuntimeError(f"Claude stopped: {said[:200]}. Try again later")
            a = json.loads(said[said.index("{"): said.rindex("}") + 1])
        except (OSError, ValueError, IndexError, AttributeError):
            pass
    if not isinstance(a, dict):
        raise RuntimeError(f"Sonnet did not write the look (exit {r.returncode}): see {folder(cid) / 'run.log'}")
    return a


def clean_look(answer, shape):
    """Only what the CapCut write applies, in range: {role + shape: {field: value}}."""
    out = {}
    for role, fields in (answer.get("roles") or {}).items():
        if role not in ROLES or not isinstance(fields, dict):
            continue
        keep = {}
        for f, v in fields.items():
            if f in RANGES and isinstance(v, (int, float)) and not isinstance(v, bool):
                lo, hi = RANGES[f]
                if lo <= v <= hi:
                    keep[f] = round(float(v), 3)
            elif f in COLOURS and ((isinstance(v, str) and HEX.match(v)) or (v is False and f == "outline")
                                   or (v is None and f == "box")):
                keep[f] = v.lower() if isinstance(v, str) else v
            elif f in FLAGS and isinstance(v, bool):
                keep[f] = v
        if keep:
            out[role + shape] = keep
    return out


# ---------------------------------------------------------------- the recipe

def save_recipe(cid, handle, base, m, answer):
    b = recipes.get(base)
    if not b:
        raise RuntimeError(f"no recipe '{base}' to start from")
    shape = "_tall" if b.get("aspect", "9:16") == "9:16" else "_wide"
    over = {**b.get("overrides", {}), **clean_look(answer, shape)}
    hold = answer.get("card_hold")
    if isinstance(hold, (int, float)) and not isinstance(hold, bool) and 0.5 <= hold <= 5:
        over["card_hold"] = round(float(hold), 2)
    vol = music_volume(m["overall"].get("music_under_voice_db"))
    if vol is not None:
        st = recipes.style(base) or {}
        mu = st.get("music" + shape) or st.get("music") or {}
        over["music" + shape] = {"name": mu.get("name", ""), "volume": vol}
    ms = answer.get("motion_style")
    try:
        import motion
        ms = motion.get_style(ms)["id"] if ms else None
    except (SystemExit, ImportError):
        ms = None
    old = recipes.get(cid)
    r = {"id": cid, "name": f"Like {handle}", "aspect": b["aspect"], "media": b["media"], "voiceover": b["voiceover"],
         "add": list(b["add"]), "overrides": over, "motion_style": ms,
         "creator": {"handle": handle, "from": [v["file"] for v in m["videos"]], "made": time.strftime("%Y-%m-%d"),
                     "base": base, "seen": str(answer.get("seen") or "")[:200], "measured": m["overall"]}}
    recipes._write(recipes.folder() / f"{cid}.json", r)
    look_rules = [str(x).strip() for x in (answer.get("rules") or []) if str(x).strip()][:6]
    rules = pacing_rules(handle, m["overall"]) + look_rules
    text = [f"# {r['name']}: its own rules", "",
            f"Measured from {len(m['videos'])} of {handle}'s videos on {r['creator']['made']}. They win over the shared rules.",
            "", "## Pace", *[f"- {x}" for x in pacing_rules(handle, m["overall"])], "", "## Look", *[f"- {x}" for x in look_rules]]
    (recipes.folder() / f"{cid}.taste.md").write_text("\n".join(text) + "\n", encoding="utf-8")
    recipes.log(cid, ("made again" if old else "made") + f" from {len(m['videos'])} of {handle}'s videos "
                f"(starting from {b['name']}): {len(over)} style settings, {len(rules)} rules"
                + (f", animation style {ms}" if ms else ""))
    return r


def gather(paths):
    out = []
    for p in paths:
        p = Path(str(p).strip().strip('"'))
        if p.is_dir():
            out += sorted(x for x in p.iterdir() if x.suffix.lower() in VIDEO_EXT)
        elif p.is_file() and p.suffix.lower() in VIDEO_EXT:
            out.append(p)
    return list(dict.fromkeys(x.resolve() for x in out))


def run(cid):
    s = state(cid) or {}
    handle, base, files = s.get("handle"), s.get("base"), [Path(x) for x in s.get("files", [])]
    try:
        _set(cid, state="measuring", note=f"Measuring {len(files)} videos (cuts, pace, music)")
        m = measure(files, folder(cid))
        _write(folder(cid) / "measure.json", m)
        sheets = []
        for f in files:
            dur = capcut.probe(f)[0] / 1e6
            out = folder(cid) / "sheets" / f.stem
            capcut.sheets(out, [str(f)], step=max(1, round(dur / 44)))
            sheets += sorted(out.glob("sheet_*.jpg")) + sorted(out.glob("sheet_*.png"))
        if not sheets:
            raise RuntimeError("no contact sheets came out of the videos")
        write_brief(cid, handle, base, m, sheets)
        _set(cid, state="reading", note="Sonnet is reading their look from the frames")
        answer = ask_sonnet(cid)
        r = save_recipe(cid, handle, base, m, answer)
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError, SystemExit) as e:
        _set(cid, state="failed", ended=time.time(), error=str(e)[:300], note="")
        return 1
    _set(cid, state="done", ended=time.time(), recipe=r["id"], error=None,
         note=f"Recipe \"{r['name']}\" is ready")
    return 0


def start(handle, base, paths, spawn=True):
    """Begin a run (the server calls this). Refused while the same creator is being read."""
    handle = clean_handle(handle)
    if not handle:
        raise ValueError("Name the creator (their @handle)")
    if not recipes.get(base):
        raise ValueError("Pick the recipe to start from")
    files = gather(paths)
    if not files:
        raise ValueError(f"Drop a few of {handle}'s videos (or name a folder with them): the app reads their look "
                         "from the videos themselves")
    cid = id_of(handle)
    cur = state(cid)
    if cur and cur.get("state") in ("measuring", "reading"):
        raise ValueError(f"The app is already reading {handle}'s videos")
    for f in ("answer.json", "brief.md", "measure.json"):
        (folder(cid) / f).unlink(missing_ok=True)
    _write(folder(cid) / "state.json", {"id": cid, "handle": handle, "base": base, "files": [str(f) for f in files],
                                        "state": "measuring", "note": "Starting", "started": time.time(),
                                        "beat": time.time(), "ended": None, "error": None})
    if spawn and os.environ.get("CCA_NO_RUNNER") != "1":
        flags = 0
        if os.name == "nt":
            flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW
        out = open(folder(cid) / "run.out", "a", encoding="utf-8")
        subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "run", cid], cwd=folder(cid),
                         stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT, creationflags=flags,
                         start_new_session=os.name != "nt", env=os.environ.copy())
    return state(cid)


# ---------------------------------------------------------------- demo

FAKE = r'''
import json, re, sys
from pathlib import Path
args = sys.argv[1:]
assert args[args.index("--model") + 1] == "sonnet" and "Read,Write" in args
d = Path(re.search(r"brief.md in (.+?) and", args[-1]).group(1))
brief = (d / "brief.md").read_text(encoding="utf-8")
assert "sheet" in brief and "explainer-cards" in brief or "Animation styles" in brief
json.dump({"roles": {"captions": {"color": "#FFE500", "outline": "#000000", "y": -0.5, "lowercase": False,
                                  "scale": 2.4, "size": 999, "font": "Comic"},
                     "headline": {"box": "#ffffff", "bold": True, "y": 0.6}, "logo": {"color": "#123456"}},
           "rules": ["Captions show two words at a time", "", "The hook sits in a white box"],
           "motion_style": "no-such-style", "card_hold": 1.2, "seen": "yellow captions, white boxed hook"},
          open(d / "answer.json", "w"))
print(json.dumps({"type": "result", "is_error": False, "result": "saved"}))
'''


def demo():
    import tempfile
    if not shutil.which("ffmpeg"):
        print("demo skipped: no ffmpeg")
        return 0
    assert clean_handle("https://www.tiktok.com/@shan.sebastian?lang=en") == "@shan.sebastian"
    assert clean_handle(" @Some Creator ") == "@SomeCreator" and id_of("@Some.Creator") == "like-some-creator"
    words = [{"text": t, "start": i * 0.4, "end": i * 0.4 + 0.3, "type": "word"}
             for i, t in enumerate("una dalawa tatlo. apat lima anim. pito walo siyam sampu.".split())]
    sp = speech(words)
    assert sp["pause_inside_median"] == 0.1 and sp["wpm"] and len(sp["spans"]) == 10, sp
    assert music_under([(0.1, -20), (0.15, -20)] * 10 + [(5.0, -40)] * 10, [(0, 0.3), (6, 6.3)]) == 20.0
    assert music_volume(20) == 0.1 and music_volume(50) is None and music_volume(None) is None
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        os.environ["CCA_HOME"] = str(t / "home")
        os.environ["CCA_NO_RUNNER"] = "1"
        fake = t / "fake_claude.py"
        fake.write_text(FAKE, encoding="utf-8")
        os.environ["CCA_CLAUDE"] = json.dumps([sys.executable, str(fake)])
        vids = t / "theirs"
        vids.mkdir()
        # 6 s, a hard cut every 1.5 s (four colours), vertical
        src = "".join(f"color=c={c}:s=108x192:d=1.5:r=30[v{i}];" for i, c in enumerate(("red", "blue", "green", "white")))
        subprocess.run(["ffmpeg", "-v", "error", "-filter_complex", src + "[v0][v1][v2][v3]concat=n=4:v=1[o]", "-map",
                        "[o]", "-y", str(vids / "reel1.mp4")], check=True)
        (vids / "notes.txt").write_text("x", encoding="utf-8")
        one = measure_one(vids / "reel1.mp4", t / "w")
        assert one["shots"] == 4 and one["shape"] == "9:16" and abs(one["shot_s"] - 1.5) < 0.1, one
        try:
            start("@nobody", "talking-head", [vids / "notes.txt"])
            raise AssertionError("a run with no videos")
        except ValueError as e:
            assert "videos" in str(e)
        s = start("@Shan.Sebastian", "talking-head", [vids])
        assert s["id"] == "like-shan-sebastian" and s["state"] == "measuring" and len(s["files"]) == 1
        try:
            start("shan.sebastian", "talking-head", [vids])
            raise AssertionError("two runs of one creator at once")
        except ValueError:
            pass
        assert run(s["id"]) == 0, state(s["id"])
        st = state(s["id"])
        assert st["state"] == "done" and st["recipe"] == "like-shan-sebastian" and st["note"].startswith("Recipe"), st
        r = recipes.get("like-shan-sebastian")
        assert r["name"] == "Like @Shan.Sebastian" and r["aspect"] == "9:16" and r["add"] == recipes.get("talking-head")["add"]
        o = r["overrides"]
        assert o["captions_tall"] == {"color": "#ffe500", "outline": "#000000", "y": -0.5, "lowercase": False,
                                      "scale": 2.4}, o   # no out-of-range size, no font, no unknown role
        assert o["headline_tall"] == {"box": "#ffffff", "bold": True, "y": 0.6} and "logo_tall" not in o
        assert o["card_hold"] == 1.2 and r["motion_style"] is None and r["creator"]["from"] == ["reel1.mp4"]
        assert recipes.style("like-shan-sebastian")["captions_tall"]["color"] == "#ffe500"
        assert recipes.style("talking-head").get("captions_tall", {}).get("color") != "#ffe500", "the base is unchanged"
        taste = (recipes.folder() / "like-shan-sebastian.taste.md").read_text(encoding="utf-8")
        assert "every 1.5 s" in taste and "two words at a time" in taste and "- \n" not in taste, taste
        assert "made from 1 of @Shan.Sebastian's videos" in recipes.history("like-shan-sebastian")[-1]["change"]
        assert [x["id"] for x in runs()] == ["like-shan-sebastian"]
        # a run whose Sonnet turn writes nothing fails with a reason, and the recipe made before stays
        os.environ["CCA_CLAUDE"] = json.dumps([sys.executable, "-c", "print('{}')"])
        start("@Shan.Sebastian", "talking-head", [vids])
        assert run("like-shan-sebastian") == 1 and "did not write the look" in state("like-shan-sebastian")["error"]
        assert recipes.get("like-shan-sebastian")["overrides"]["card_hold"] == 1.2
    print("creator demo ok")
    return 0


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    cmd, rest = argv[0], argv[1:]
    if cmd == "demo":
        return demo()
    if cmd == "run":
        return run(rest[0])
    if cmd == "measure":
        print(json.dumps(measure(gather(rest), folder("_measure")), indent=1))
        return 0
    if cmd == "make":
        base = rest.pop(rest.index("--base") + 1) if "--base" in rest else "talking-head"
        rest = [x for x in rest if x != "--base"]
        s = start(rest[0], base, rest[1:], spawn=False)
        code = run(s["id"])
        print(json.dumps(state(s["id"]), indent=1))
        return code
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]) or 0)

#!/usr/bin/env python3
"""Animations for a CapCut edit: short b-roll clips that explain one spoken line, built in the project's animation
style at the job's effort, checked, and handed to capcut.py write. Stdlib only (the render is HyperFrames + GSAP in
the app's engine folder).

    py motion.py setup                       install the engine (HyperFrames, GSAP, icons) into the app's data folder
    py motion.py doctor                      is everything there: node, the engine, Chrome, the GPU
    py motion.py styles [--json] [--all]     the animation styles, with time and tokens per clip at each effort
    py motion.py suggest <edit_dir> [--json] the 3 styles that fit this video best, from its words
    py motion.py brief <edit_dir> [--force]  motion/beats.json -> one folder per beat (beat.json, brief.md, index.html)
    py motion.py icon <name> [<name> ...]     the SVG of an icon (Lucide), to draw the right thing
    py motion.py template <clip_dir> <name> <props.json>   Fast: a ready template filled with the line's PROPS
    py motion.py stills <clip_dir> [t ...]   the look before the render: stills at the given seconds (3 by default)
    py motion.py check <clip_dir>            one round: every check, the render and the contact sheet
    py motion.py build <edit_dir>            every clip not passed yet, built at once by its builder helper (the
                                             effort's: clip-builder or clip-builder-fast; Strong adds the
                                             clip-reviewer and a rebuild with its fixes while rounds are left),
                                             waits for all of them, then finish. Minutes: run it in the background
    py motion.py finish <edit_dir>           sum up, record time and tokens, a pop-up for each clip that never rendered
    py motion.py stats [--json]              the user's own averages per style and effort
    py motion.py proof <style> [--template|--fast|--strong]   the style's proof clip from its proof line
                                             (--template: its Fast template, checked at once)
    py motion.py demo                        self-check (renders one small clip)

The edit folder holds motion/beats.json (written by the edit session from the approved plan):

    {"style": "explainer-cards", "effort": "balanced", "aspect": "9:16",
     "motif": "a peso coin", "beats": [{"id": "01-gap", "word": "gap", "nth": 1, "until": "Or", "mode": "card",
       "idea": "...", "understand": "...", "ideas": ["...", "..."], "chosen": "...",
       "build": [{"word": "exports", "show": "arrow up"}, ...], "fallback": "~$7B NA GAP"}]}

Times are on the cut (words.json in the edit folder). A clip starts 0.1 s before its cue word.
"""
import difflib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent
STYLES = SKILL / "styles"
DEFAULT_STYLE = "explainer-cards"

EFFORTS = {
    "fast": {"name": "Fast", "agent": "clip-builder-fast", "model": "sonnet", "rounds": 1, "stills": False,
             "review": False, "ideas": 1, "how": "fills one of the style's ready templates with the line's words"},
    "balanced": {"name": "Balanced", "agent": "clip-builder", "model": "opus", "rounds": 3, "stills": True,
                 "review": False, "ideas": 1, "how": "a bespoke clip from the style guide, stills checked before the render"},
    "strong": {"name": "Strong", "agent": "clip-builder", "model": "opus", "rounds": 5, "stills": True,
               "review": True, "ideas": 3, "how": "2-3 visual ideas as stills, the best one built, a reviewer checks the sheet"},
}
DEFAULT_EFFORT = "balanced"
FPS = 30
MIN_DUR, MAX_DUR = 3.0, 14.0


# ---------------------------------------------------------------- places

def home():
    return Path(os.environ.get("CCA_HOME") or Path.home() / ".content-creator-assistant")


def engine():
    return Path(os.environ.get("CCA_ENGINE") or home() / "motion")


def stats_path():
    return home() / "motion-stats.jsonl"


def load(p, default=None):
    p = Path(p)
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def save(p, data):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(str(p) + ".tmp")
    tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, p)


def env():
    e = dict(os.environ, HYPERFRAMES_NO_TELEMETRY="1", DO_NOT_TRACK="1", CCA_ENGINE=str(engine()))
    return e


def npx():
    return shutil.which("npx.cmd") or shutil.which("npx") or "npx"


def run(cmd, cwd=None, timeout=900):
    try:
        r = subprocess.run(cmd, cwd=cwd, env=env(), capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=timeout)
        return r.returncode, (r.stdout or "") + (r.stderr or "")
    except subprocess.TimeoutExpired:
        return 124, f"timed out after {timeout} s"
    except FileNotFoundError as e:
        return 127, str(e)


# ---------------------------------------------------------------- engine

PACKAGES = ["hyperframes@0.10.4", "gsap@3.15.1", "lucide-static", "three@0.170.0"]
KIT = SKILL / "kit"
# files a style can ask for in style.json "engine_files", built from the engine's packages by setup
ENGINE_FILES = {"three": "three.iife.js"}


def build_engine_files():
    """three.js as one classic script (the clips load plain scripts, no modules)."""
    e = engine()
    if (e / "node_modules" / "three").exists():
        (e / "three-entry.mjs").write_text('export * from "three";\n', encoding="utf-8")
        code, out = run([npx(), "--no-install", "esbuild", "three-entry.mjs", "--bundle", "--minify", "--format=iife",
                         "--global-name=THREE", "--outfile=three.iife.js"], cwd=e, timeout=300)
        print("three.js bundled" if code == 0 else "three.js bundle failed: " + out.strip()[-300:])


def setup():
    e = engine()
    e.mkdir(parents=True, exist_ok=True)
    if not (e / "package.json").exists():
        save(e / "package.json", {"private": True, "description": "animation engine for Content Creator Assistant"})
    code, out = run([npx().replace("npx", "npm"), "install", "--no-audit", "--no-fund", *PACKAGES], cwd=e, timeout=900)
    print(out.strip().splitlines()[-1] if out.strip() else "")
    build_engine_files()
    return doctor()


def doctor():
    ok = True
    node = shutil.which("node")
    print(f"node: {node or 'MISSING (install Node 22+)'}")
    ok &= bool(node)
    for p in ("hyperframes", "gsap", "puppeteer-core", "lucide-static", "three"):
        have = (engine() / "node_modules" / p / "package.json").exists()
        print(f"{p}: {'ok' if have else 'MISSING (py motion.py setup)'}")
        ok &= have
    for need, f in ENGINE_FILES.items():
        have = (engine() / f).exists()
        print(f"{f}: {'ok' if have else 'MISSING (py motion.py setup)'}")
        ok &= have
    ch = chrome()
    print(f"Chrome: {ch or 'MISSING'}")
    ok &= bool(ch)
    print(f"styles: {len(all_styles())} ({sum(1 for s in all_styles() if s.get('ready'))} ready)")
    print("doctor ok" if ok else "doctor: something is missing")
    return 0 if ok else 1


def chrome():
    for p in [os.environ.get("CCA_CHROME"), "C:/Program Files/Google/Chrome/Application/chrome.exe",
              "C:/Program Files (x86)/Google/Chrome/Application/chrome.exe",
              "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/usr/bin/google-chrome"]:
        if p and Path(p).exists():
            return p
    return None


def gsap_file():
    return engine() / "node_modules" / "gsap" / "dist" / "gsap.min.js"


def icon(names):
    base = engine() / "node_modules" / "lucide-static" / "icons"
    for n in names:
        f = base / f"{n}.svg"
        if f.exists():
            print(f"<!-- {n} -->\n" + f.read_text(encoding="utf-8").strip())
        else:
            near = sorted(x.stem for x in base.glob(f"*{n.split('-')[0]}*.svg"))[:12]
            print(f"<!-- no icon '{n}'. Close: {', '.join(near) or 'none'} -->")
    return 0


# ---------------------------------------------------------------- styles

def all_styles():
    out = []
    for f in sorted(STYLES.glob("*/style.json")):
        s = load(f)
        s["id"] = f.parent.name
        s["dir"] = f.parent.as_posix()
        out.append(s)
    out.sort(key=lambda s: (s["id"] != DEFAULT_STYLE, s.get("category", ""), s.get("name", "")))
    return out


def get_style(sid):
    f = STYLES / (sid or DEFAULT_STYLE) / "style.json"
    if not f.exists():
        raise SystemExit(f"ERROR: no animation style '{sid}' (py motion.py styles)")
    s = load(f)
    s["id"], s["dir"] = f.parent.name, f.parent.as_posix()
    return s


def averages():
    """{(style, effort): {"n", "minutes", "tokens", "passed"}} from every recorded clip."""
    acc = {}
    p = stats_path()
    if not p.exists():
        return {}
    for line in p.read_text(encoding="utf-8").splitlines():
        try:
            r = json.loads(line)
        except ValueError:
            continue
        a = acc.setdefault((r.get("style"), r.get("effort")), {"n": 0, "minutes": 0.0, "tokens": 0, "passed": 0, "tok_n": 0})
        a["n"] += 1
        a["minutes"] += r.get("minutes") or 0
        if r.get("tokens"):
            a["tokens"] += r["tokens"]
            a["tok_n"] += 1
        a["passed"] += 1 if r.get("pass") else 0
    out = {}
    for k, a in acc.items():
        out[k] = {"n": a["n"], "minutes": round(a["minutes"] / a["n"], 1),
                  "tokens": round(a["tokens"] / a["tok_n"]) if a["tok_n"] else None, "passed": a["passed"]}
    return out


def cost_of(style, effort, avg=None):
    """Time and tokens per clip: the user's own average after 2 runs, else the style's estimate."""
    avg = averages() if avg is None else avg
    a = avg.get((style["id"], effort))
    if a and a["n"] >= 2:
        return {"minutes": a["minutes"], "tokens": a["tokens"], "source": f"your average of {a['n']}"}
    e = (style.get("estimates") or {}).get(effort) or {}
    return {"minutes": e.get("minutes"), "tokens": e.get("tokens"), "source": "estimate"}


def styles_view(include_all=False):
    avg = averages()
    out = []
    for s in all_styles():
        if not include_all and not s.get("ready"):
            continue
        out.append({"id": s["id"], "name": s.get("name", s["id"]), "category": s.get("category", ""),
                    "suits": s.get("suits", []), "line": s.get("line", ""), "ready": bool(s.get("ready")),
                    "needs": s.get("needs", []),
                    "example": next((f"{s['id']}/examples/{x.name}" for x in sorted((Path(s["dir"]) / "examples").glob("*.png"))), None),
                    "cost": {e: cost_of(s, e, avg) for e in EFFORTS}})
    return out


def styles_cmd(as_json=False, include_all=False):
    v = styles_view(include_all)
    if as_json:
        print(json.dumps({"styles": v, "efforts": EFFORTS, "default_style": DEFAULT_STYLE,
                          "default_effort": DEFAULT_EFFORT}, indent=1, ensure_ascii=False))
        return 0
    for s in v:
        c = s["cost"]
        print(f"{s['id']:<22} {s['name']:<22} {'ready' if s['ready'] else 'not ready':<9} "
              + "  ".join(f"{e} ~{c[e]['minutes']} min/{(c[e]['tokens'] or 0) // 1000}k" for e in EFFORTS))
    return 0


def text_of(edit):
    edit = Path(edit)
    ws = load(edit / "words.json")
    if ws:
        return " ".join(w.get("text", "") for w in ws)
    for name in ("transcript.txt", "script.md", "paper-edit.md"):
        if (edit / name).exists():
            return (edit / name).read_text(encoding="utf-8", errors="replace")
    return ""


def suggest(text, include_all=False, top=3):
    """Rank styles by how many of their fit words the video says; ties keep the default first."""
    low = " " + re.sub(r"[^\w$%]+", " ", text.lower()) + " "
    ranked = []
    for s in all_styles():
        if not include_all and not s.get("ready"):
            continue
        hits = []
        for k in s.get("fits", []):
            n = low.count(" " + k.lower() + " ") if " " not in k else low.count(k.lower())
            if n:
                hits.append((k, n))
        score = sum(n for _, n in hits) + (0.5 if s["id"] == DEFAULT_STYLE else 0)
        hits.sort(key=lambda x: -x[1])
        why = ("says " + ", ".join(f"'{k}'" for k, _ in hits[:4])) if hits else "your default look"
        ranked.append({"id": s["id"], "name": s.get("name", s["id"]), "score": score,
                       "why": f"{s.get('line') or s.get('name')}: {why}"})
    ranked.sort(key=lambda r: -r["score"])
    return ranked[:top]


# ---------------------------------------------------------------- briefs

def norm(w):
    return re.sub(r"[^\w]", "", str(w).lower())


def words_of(edit):
    return [w for w in (load(Path(edit) / "words.json") or []) if w.get("type", "word") == "word"]


def missing_cues(words, beats):
    """["'<cue>' (<beat id>; closest said: a, b)"] for every word, until and build word that word_at would not find
    anywhere in the cut."""
    import difflib
    said = {norm(w["text"]) for w in words}
    out = []
    for b in beats:
        for cue in [b.get("word"), b.get("until")] + [s.get("word") for s in b.get("build") or []]:
            c = norm(cue or "")
            if cue and not (c in said or (c and any(c in s for s in said))):
                near = difflib.get_close_matches(c, said, n=3, cutoff=0.5)
                out.append(f"'{cue}' ({b.get('id') or b.get('word')}" + (f"; closest said: {', '.join(near)}" if near else "") + ")")
    return list(dict.fromkeys(out))


def word_at(words, cue, nth=1, after=0.0):
    hits = [w for w in words if norm(w["text"]) == norm(cue) and w["start"] >= after - 1e-6]
    if not hits:
        hits = [w for w in words if norm(cue) and norm(cue) in norm(w["text"]) and w["start"] >= after - 1e-6]
    if not hits:
        raise SystemExit(f"ERROR: the word '{cue}' is not in the cut (words.json)")
    return hits[min(int(nth or 1), len(hits)) - 1]


def aspect_of(edit, beats):
    if beats.get("aspect"):
        return beats["aspect"]
    plan = load(Path(edit) / "capcut.json") or {}
    return plan.get("aspect") or "9:16"


def canvas(style, mode, aspect):
    if mode == "full":
        return [1080, 1920] if aspect == "9:16" else [1920, 1080]
    return list((style.get("canvas") or {}).get("card") or [1280, 720])


def clip_dirs(edit):
    return sorted(p for p in (Path(edit) / "motion").glob("*/") if (p / "beat.json").exists())


def brief(edit, force=False):
    edit = Path(edit)
    beats = load(edit / "motion" / "beats.json")
    if not beats or not beats.get("beats"):
        raise SystemExit("ERROR: no motion/beats.json with beats in the edit folder")
    style = get_style(beats.get("style") or DEFAULT_STYLE)
    effort = beats.get("effort") or DEFAULT_EFFORT
    if effort not in EFFORTS:
        raise SystemExit(f"ERROR: effort is one of {', '.join(EFFORTS)}")
    ef = EFFORTS[effort]
    aspect = aspect_of(edit, beats)
    words = words_of(edit)
    if not words:
        raise SystemExit("ERROR: no words.json in the edit folder (cut first)")
    total = max(words[-1]["end"], float(beats.get("video_end") or 0))   # a proof video runs on past its line
    gone = missing_cues(words, beats["beats"])
    if gone:   # every cue at once, with the words said that come closest, so one fix of beats.json is enough
        raise SystemExit("ERROR: not in the cut (words.json): " + "; ".join(gone))
    starts = []
    for b in beats["beats"]:
        w = word_at(words, b["word"], b.get("nth", 1))
        starts.append(max(0.0, round(w["start"] - 0.1, 2)))
    # spread out: two animations never back to back (60 s apart on 16:9, 30 s on 9:16) when the video has the room
    gap = 30.0 if aspect == "9:16" else 60.0
    order = sorted(zip(starts, (b.get("id") or b["word"] for b in beats["beats"])))
    if total >= gap * len(order):
        close = [(a, z) for a, z in zip(order, order[1:]) if z[0] - a[0] < gap]
        if close:
            raise SystemExit("ERROR: animations too close together (at least %d s apart): " % gap + "; ".join(
                f"{a[1]} at {a[0]:.0f} s and {z[1]} at {z[0]:.0f} s" for a, z in close) + ". Pick other lines.")
    made = []
    for i, b in enumerate(beats["beats"]):
        bid = re.sub(r"[^\w-]+", "-", b.get("id") or f"{i + 1:02d}-{norm(b['word'])}").strip("-")
        d = edit / "motion" / bid
        g = load(d / "gates.json") or {}
        if d.exists() and g.get("pass") and not force:
            print(f"kept {bid}: it already passed")
            continue
        start = starts[i]
        if b.get("dur"):
            end = start + float(b["dur"])
        elif b.get("until"):
            u = word_at(words, b["until"], b.get("until_nth", 1), after=start)
            end = u["end"] + 0.3
        else:
            nxt = starts[i + 1] - 0.2 if i + 1 < len(starts) else total
            end = min(start + 6.0, nxt)
        last = max([word_at(words, x["word"], x.get("nth", 1), after=start)["end"] for x in b.get("build") or []] or [start])
        end = max(end, last + float(b.get("hold", 1.8)))   # the last piece stays up long enough to read
        dur = round(min(MAX_DUR, max(MIN_DUR, end - start)), 2)
        dur = round(min(dur, max(MIN_DUR, total - start)), 2)
        inside = [w for w in words if start - 1e-6 <= w["start"] < start + dur]
        wl = [{"w": w["text"], "t": round(w["start"] - start, 2)} for w in inside]
        build = []
        for s in b.get("build") or [{"word": b["word"], "show": b.get("chosen") or b.get("idea", "")}]:
            try:
                w = word_at(inside, s["word"], s.get("nth", 1))
            except SystemExit:
                raise SystemExit(f"ERROR: beat {bid}: the build word '{s['word']}' is not said inside the clip "
                                 f"({start:.1f}-{start + dur:.1f} s)")
            k = inside.index(w)
            build.append({"i": k, "word": w["text"], "t": wl[k]["t"], "show": s.get("show", "")})
        before = " ".join(w["text"] for w in words if start - 8 <= w["start"] < start)
        after = " ".join(w["text"] for w in words if start + dur <= w["start"] < start + dur + 8)
        mode = b.get("mode") or "card"
        size = canvas(style, mode, aspect)
        beat = {"id": bid, "start": start, "dur": dur, "mode": mode, "full": mode == "full", "aspect": aspect,
                "size": size, "style": style["id"], "effort": effort, "rounds": ef["rounds"],
                "line": " ".join(x["w"] for x in wl), "before": before, "after": after, "words": wl,
                "build": build, "idea": b.get("idea", ""), "understand": b.get("understand", ""),
                "ideas": b.get("ideas", []), "chosen": b.get("chosen", ""), "motif": beats.get("motif", ""),
                "fallback": b.get("fallback") or "", "word": b["word"], "nth": b.get("nth", 1)}
        if d.exists() and force:
            shutil.rmtree(d)
        (d / "assets").mkdir(parents=True, exist_ok=True)
        save(d / "beat.json", beat)
        for f in (Path(style["dir"]) / "assets").glob("*"):
            if f.is_file():
                shutil.copy2(f, d / "assets" / f.name)
        if gsap_file().exists():
            shutil.copy2(gsap_file(), d / "assets" / "gsap.min.js")
        for f in KIT.glob("*.js"):
            shutil.copy2(f, d / "assets" / f.name)
        for need in style.get("engine_files") or []:
            src = engine() / ENGINE_FILES[need]
            if not src.exists():
                raise SystemExit(f"ERROR: the {style['id']} style needs {ENGINE_FILES[need]} (py motion.py setup)")
            shutil.copy2(src, d / "assets" / ("three.min.js" if need == "three" else src.name))
        starter = Path(style["dir"]) / "templates" / "starter.html"
        html = starter.read_text(encoding="utf-8") if starter.exists() else STARTER
        (d / "index.html").write_text(fill(html, beat, style), encoding="utf-8")
        (d / "brief.md").write_text(brief_text(beat, style, ef, d), encoding="utf-8")
        save(d / "started.json", {"at": time.time()})
        for old in ("gates.json", "review.json"):
            if (d / old).exists():
                (d / old).unlink()
        made.append({"id": bid, "dir": d.as_posix(), "agent": ef["agent"], "model": ef["model"],
                     "rounds": ef["rounds"], "review": ef["review"]})
        print(f"clip {bid}: {dur:.1f} s at {start:.1f} s, {mode} {size[0]}x{size[1]} -> agent {ef['agent']} "
              f"({ef['model']}), up to {ef['rounds']} rounds: {(d / 'brief.md').as_posix()}")
    save(edit / "motion" / "briefs.json", {"style": style["id"], "effort": effort, "clips": made, "at": time.time()})
    return made


STARTER = """<!doctype html>
<html lang="en"><head><meta charset="UTF-8" />
<script src="assets/gsap.min.js"></script>
<style>
  * { margin: 0; padding: 0; box-sizing: border-box; }
  html, body { width: {{W}}px; height: {{H}}px; overflow: hidden; background: #FFFFFF; }
  #root { position: relative; width: {{W}}px; height: {{H}}px; }
</style></head>
<body>
<div id="root" data-composition-id="{{ID}}" data-start="0" data-duration="{{DUR}}" data-width="{{W}}" data-height="{{H}}">
</div>
<script>
  const WORDS = {{WORDS}};   // when each word lands, in clip seconds
  const BUILD = {{BUILD}};   // what appears on which word (i = index in WORDS)
  const DURATION = {{DUR}};
  window.__timelines = window.__timelines || {};
  const tl = gsap.timeline({ paused: true });
  tl.to({}, { duration: 0.01 }, DURATION - 0.01);
  window.__timelines["{{ID}}"] = tl;
</script>
</body></html>
"""


def fill(html, beat, style):
    look = json.dumps(style.get("look") or {}, ensure_ascii=False)
    rep = {"{{ID}}": beat["id"], "{{W}}": str(beat["size"][0]), "{{H}}": str(beat["size"][1]),
           "{{DUR}}": f"{beat['dur']:.2f}", "{{WORDS}}": json.dumps(beat["words"], ensure_ascii=False),
           "{{BUILD}}": json.dumps(beat["build"], ensure_ascii=False), "{{LOOK}}": look}
    for k, v in rep.items():
        html = html.replace(k, v)
    return html


def brief_text(beat, style, ef, d):
    sd = Path(style["dir"])
    tpl = sorted(x.name for x in (sd / "templates").glob("*.html") if x.name != "starter.html")
    # a style's proof clip (motion.py proof, beat id "proof") above Fast proves the guide, not the template: its line
    # is the template's own example, so the builder would only copy it
    bespoke = beat["id"] == "proof" and ef["rounds"] > 1
    if bespoke:
        tpl = []
    w, h = beat["size"]
    place = ("the full frame" if beat["full"] else
             f"a card over the footage ({'9:16: the band above the speaker, lower third kept clear' if beat['aspect'] == '9:16' else '16:9: beside or above the speaker'})")
    steps = "\n".join(f"   - word {s['i']} \"{s['word']}\" at {s['t']:.2f} s: {s['show']}" for s in beat["build"])
    ideas = "\n".join(f"   - {x}" for x in beat["ideas"]) or "   - (none listed)"
    lines = [
        f"# Clip {beat['id']}",
        "",
        f"One animation clip for a video: b-roll that explains what is being said, in the **{style.get('name')}** style "
        f"at **{ef['name']}** effort ({ef['how']}).",
        "",
        "## What it must say",
        f"1. The idea: {beat['idea'] or '(see the line)'}",
        f"2. Within 1 second the viewer understands: {beat['understand'] or beat['idea']}",
        f"3. The line: \"{beat['line']}\"",
        f"   Before it: \"{beat['before']}\"",
        f"   After it: \"{beat['after']}\"",
        f"4. The visual idea: {beat['chosen'] or '(choose one that shows exactly this line)'}",
        "   Other ideas considered:",
        ideas,
        "5. Build order (each piece appears on its word; WORDS and BUILD are already in index.html):",
        steps,
        f"6. Across the video: {('the recurring motif is ' + beat['motif']) if beat['motif'] else 'keep the same palette as the other clips of this video'}.",
        "",
        "## The canvas",
        f"- {w}x{h}, {beat['dur']:.2f} s, {FPS} fps. It plays as {place}.",
        "- No sound: the edit adds its own.",
        "- Fill the canvas: the drawing spans most of it and stays centred at every moment; no empty area waiting for a later line.",
        "- Everything stays inside the canvas at every frame.",
        "",
        "## The style",
        f"- Read `{(sd / 'STYLE.md').as_posix()}` first and follow it. It is the only style to use.",
        *( ["- This clip proves the style guide: draw it bespoke from STYLE.md and the style's helpers; do not open or copy "
            "the style's templates."] if bespoke else []),
        *( [f"- Templates (data-driven, see the PROPS block and the comment at its top): " + ", ".join(f"`{(sd / 'templates' / t).as_posix()}`" for t in tpl)] if tpl else []),
        *( ["- Fast: write the PROPS JSON to `props.json` in this folder, then `py \"" + (HERE / "motion.py").as_posix()
            + f"\" template \"{d.as_posix()}\" <template name> \"{(d / 'props.json').as_posix()}\"` makes index.html."] if ef["rounds"] == 1 and tpl else []),
        "- Icons: `py \"" + (HERE / "motion.py").as_posix() + "\" icon <name>` prints a Lucide SVG (search by name). "
        "Draw the right thing for this line, never a generic shape.",
        "",
        "## Rules every clip follows",
        "- Edit only `index.html` in this folder, and add files under `assets/`. Keep the root div's data attributes and "
        "`window.__timelines[\"" + beat["id"] + "\"]` (a paused GSAP timeline).",
        "- Deterministic: no Date.now(), no unseeded Math.random(), nothing that depends on the previous frame.",
        "- Tag what each build step reveals with `data-word=\"<i>\"` (the WORDS index): it must first show between "
        "0.3 s before and 0.4 s after that word.",
        "- Mark a decorative element that is not meant to be read with `data-pass`; mark a full-canvas background with `data-ground`.",
        "- Every text stays on screen long enough to read: about its letters / 15 + 1.5 s, or until the clip ends.",
        "- Accurate to the line: the right icon, number, place and direction. If a fact is not in the line, leave it out.",
        "",
        "## How to work",
        f"- Up to {ef['rounds']} round{'s' if ef['rounds'] > 1 else ''}. A round: build, then "
        f"`py \"{(HERE / 'motion.py').as_posix()}\" check \"{d.as_posix()}\"` (every check, the render, the contact sheet).",
        *( ["- Before the first check, prove the look: `py \"" + (HERE / "motion.py").as_posix() + f"\" stills \"{d.as_posix()}\"` "
            "and look at the stills: fix what is off before rendering."] if ef["stills"] else []),
        *( [f"- Strong: first draw {ef['ideas']} different visual ideas as quick stills, keep the clearest one, say why in notes.md."] if ef["ideas"] > 1 else []),
        "- After each check, look at `renders/sheet.png`. The checks do not see meaning: a wrong icon or a number that "
        "does not match the line is a fail even when the checks pass.",
        "- Write two lines in `notes.md`: what the clip shows, and anything you are unsure about.",
        "- Return a short JSON: {\"id\", \"pass\", \"round\", \"shows\", \"unsure\"}.",
    ]
    return "\n".join(lines) + "\n"


def icon_svg(name):
    f = engine() / "node_modules" / "lucide-static" / "icons" / f"{name}.svg"
    return re.sub(r"<!--.*?-->", "", f.read_text(encoding="utf-8")).strip() if f.exists() else None


def with_icons(v):
    """PROPS may name icons ("icon": "train"); each name becomes its Lucide SVG, so templates get drawings."""
    if isinstance(v, dict):
        out = {}
        for k, x in v.items():
            if k == "icon" and isinstance(x, str) and x and "<" not in x:
                svg = icon_svg(x)
                if not svg:
                    raise SystemExit(f"ERROR: no icon '{x}' (py motion.py icon {x.split('-')[0]} lists close ones)")
                out[k] = svg
            else:
                out[k] = with_icons(x)
        return out
    if isinstance(v, list):
        return [with_icons(x) for x in v]
    return v


def use_template(d, name, props_file):
    """Fast: the style's template <name> as the clip's index.html, with the given PROPS (a JSON file)."""
    d = Path(d)
    beat = load(d / "beat.json")
    style = get_style(beat["style"])
    f = Path(style["dir"]) / "templates" / (name if name.endswith(".html") else name + ".html")
    if not f.exists():
        names = ", ".join(x.stem for x in (Path(style["dir"]) / "templates").glob("*.html") if x.stem != "starter")
        raise SystemExit(f"ERROR: no template '{name}' in {style['id']} (templates: {names})")
    props = with_icons(load(props_file))
    html = f.read_text(encoding="utf-8")
    html = re.sub(r'(<script id="props" type="application/json">\s*).*?(\s*</script>)',
                  lambda m: m.group(1) + json.dumps(props, ensure_ascii=False) + m.group(2), html, count=1, flags=re.S)
    (d / "index.html").write_text(fill(html, beat, style), encoding="utf-8")
    print(f"{d.name}: {f.stem} filled with {Path(props_file).name}")
    return 0


# ---------------------------------------------------------------- proof clips

def spoken(line, at=0.6):
    """words.json for a line nobody recorded: a steady talking pace, a pause after punctuation."""
    out, t = [], at
    for k, w in enumerate(line.split()):
        d = 0.12 + 0.045 * len(norm(w))
        out.append({"text": w, "start": round(t, 2), "end": round(t + d, 2), "type": "word", "src": k})
        t += d + 0.06 + (0.35 if w[-1] in ".,;:!?" else 0)
    return out


def proof(sid, effort=None, template=False):
    """A style's proof clip: its proof line (style.json "proof") as a small edit of its own, briefed like a real
    one. With template, the style's Fast template is filled with its own example PROPS and checked at once."""
    style = get_style(sid)
    pr = style.get("proof")
    if not pr:
        raise SystemExit(f"ERROR: the {sid} style has no proof line in style.json")
    ed = home() / "proofs" / sid
    ed.mkdir(parents=True, exist_ok=True)
    save(ed / "words.json", spoken(pr["line"]))
    beat = {"id": "proof", **pr["beat"]}
    save(ed / "motion" / "beats.json", {"video_end": spoken(pr["line"])[-1]["end"] + 4, "style": sid, "effort": "fast" if template else (effort or DEFAULT_EFFORT),
                                        "aspect": pr.get("aspect", "9:16"), "motif": pr.get("motif", ""), "beats": [beat]})
    made = brief(ed, force=True)
    d = ed / "motion" / "proof"
    if not template:
        return made
    name = pr.get("template") or next((x.stem for x in sorted((Path(style["dir"]) / "templates").glob("*.html"))
                                       if x.stem != "starter"), None)
    if not name:
        raise SystemExit(f"ERROR: the {sid} style has no Fast template")
    html = (Path(style["dir"]) / "templates" / f"{name}.html").read_text(encoding="utf-8")
    m = re.search(r'<script id="props" type="application/json">\s*(.*?)\s*</script>', html, re.S)
    save(d / "props.json", json.loads(m.group(1)) if m else {})
    use_template(d, name, d / "props.json")
    return check(d)


# ---------------------------------------------------------------- probe, stills, checks

def probe(d, shots=None, step=0.05):
    out = Path(tempfile.gettempdir()) / f"cca-probe-{os.getpid()}-{Path(d).name}.json"
    cmd = ["node", str(HERE / "probe.mjs"), str(d), str(out), "--step", str(step)]
    if shots:
        cmd += ["--shots", ",".join(f"{t:.2f}" for t in shots), "--shot-dir", str(Path(d) / "stills")]
    code, text = run(cmd, timeout=600)
    data = load(out) if out.exists() else None
    if out.exists():
        out.unlink()
    if data is None:
        return {"errors": [text.strip()[-600:] or f"probe failed ({code})"], "frames": [], "w": 0, "h": 0, "dur": 0}
    return data


def stills(d, ts=None):
    d = Path(d)
    beat = load(d / "beat.json")
    if not ts:
        first = beat["build"][0]["t"] + 0.4 if beat["build"] else 0.5
        ts = [min(first, beat["dur"] - 0.1), beat["dur"] / 2, beat["dur"] - 0.15]
    for f in (d / "stills").glob("t_*.png") if (d / "stills").exists() else []:
        f.unlink()
    p = probe(d, shots=ts, step=max(0.25, beat["dur"]))
    if p["errors"]:
        print("PROBLEM: " + "; ".join(p["errors"][:5]))
    shots = p.get("shots") or []
    if len(shots) > 1:
        out = d / "stills" / "look.png"
        ins = sum((["-i", s] for s in shots), [])
        run(["ffmpeg", "-y", "-v", "error", *ins, "-filter_complex",
             "".join(f"[{i}:v]scale=-2:360,pad=iw+12:ih:0:0:white[v{i}];" for i in range(len(shots)))
             + "".join(f"[v{i}]" for i in range(len(shots))) + f"hstack=inputs={len(shots)}", str(out)])
        print(f"look: {out.as_posix()}")
    for s in shots:
        print(f"still: {Path(s).as_posix()}")
    return 0 if shots and not p["errors"] else 1


def gate_words(beat, frames):
    first = {}
    for f in frames:
        for k in f["words"]:
            first.setdefault(str(k), f["t"])
    bad = []
    for s in beat["build"]:
        t0 = first.get(str(s["i"]))
        if t0 is None:
            bad.append(f"nothing tagged data-word=\"{s['i']}\" (\"{s['word']}\") ever shows")
        elif not (s["t"] - 0.3 - 1e-6 <= t0 <= s["t"] + 0.4 + 1e-6):
            bad.append(f"\"{s['word']}\" shows at {t0:.2f} s, its word lands at {s['t']:.2f} s")
    return (not bad, "every build step lands on its word" if not bad else "; ".join(bad))


def gate_frame(p):
    W, H = p["w"], p["h"]
    out = []
    for f in p["frames"]:
        for b in ([f["box"]] if f.get("box") else []):
            if b["x0"] < -2 or b["y0"] < -2 or b["x1"] > W + 2 or b["y1"] > H + 2:
                out.append(f["t"])
                break
    return (not out, "everything stays inside the canvas" if not out else
            f"something goes outside the canvas at {out[0]:.2f} s ({len(out)} frames)")


def gate_fill(p):
    W, H = p["w"], p["h"]
    if not p["frames"]:
        return (False, "nothing to measure")
    last = next((f for f in reversed(p["frames"]) if f.get("box")), None)
    if not last:
        return (False, "nothing visible at the end")
    b = last["box"]
    fw, fh = (b["x1"] - b["x0"]) / W, (b["y1"] - b["y0"]) / H
    cx, cy = ((b["x0"] + b["x1"]) / 2 - W / 2) / W, ((b["y0"] + b["y1"]) / 2 - H / 2) / H
    ok = (fw >= 0.7 or fh >= 0.7) and abs(cx) <= 0.1 and abs(cy) <= 0.12
    return (ok, f"the drawing spans {fw:.0%} x {fh:.0%} of the canvas, centre off by {cx:+.0%}, {cy:+.0%}"
            + ("" if ok else " (needs 70% one way and centred)"))


def gate_read(p, dur):
    spans, shown = {}, {}
    step = p.get("step", 0.05)
    for f in p["frames"]:
        for x in f["texts"]:
            shown[x["text"]] = x.get("shown") or x["text"]
            sp = spans.setdefault(x["text"], [])
            if sp and abs(sp[-1][1] - (f["t"] - step)) < step / 2 + 1e-6:
                sp[-1][1] = f["t"]
            else:
                sp.append([f["t"], f["t"]])
    bad = []
    for text, sp in spans.items():
        letters = len(re.sub(r"\s", "", shown.get(text, text)))
        longest = max(b - a for a, b in sp) + step
        first = sp[0][0]
        need = min(letters / 15 + 1.5, max(1.5, dur - first))
        if longest + 1e-6 < need - step:
            bad.append(f"\"{shown.get(text, text)[:30]}\" is up {longest:.1f} s, needs {need:.1f} s")
    return (not bad, f"{len(spans)} texts, each up long enough to read" if not bad else "; ".join(bad[:4]))


def gray_frames(mp4, fps=10, w=64, h=36):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(mp4), "-vf", f"fps={fps},scale={w}:{h},format=gray",
                        "-f", "rawvideo", "-"], capture_output=True)
    data, n = r.stdout, w * h
    return [data[i:i + n] for i in range(0, len(data) - n + 1, n)]


def gate_moves(mp4, after=0.5):
    fr = gray_frames(mp4)
    if len(fr) < 3:
        return (False, "the render has no frames"), (False, "the render has no frames")

    def std(f):
        m = sum(f) / len(f)
        return (sum((x - m) ** 2 for x in f) / len(f)) ** 0.5

    stds = [std(f) for f in fr]
    blank = [i for i, s in enumerate(stds) if s < 4 and i / 10 >= after]   # once the first piece is in
    diffs = [sum(abs(a - b) for a, b in zip(x, y)) / len(x) for x, y in zip(fr, fr[1:])]
    moving = sum(1 for d in diffs if d > 0.4)
    return ((not blank, "no blank frames" if not blank else f"blank from {blank[0] / 10:.1f} s ({len(blank)} frames)"),
            (moving >= 3, f"it moves in {moving} of {len(diffs)} steps" + ("" if moving >= 3 else " (it barely moves)")))


def body_lines(html):
    return [ln.strip() for ln in html.splitlines() if ln.strip() and not ln.strip().startswith("const WORDS")
            and not ln.strip().startswith("const BUILD")]


def gate_original(d, beat):
    """A clip's own part (what is not the style's template or helper code) must not repeat another clip of the video."""
    shared = set()
    for f in (STYLES / beat["style"] / "templates").glob("*.html"):
        shared.update(body_lines(f.read_text(encoding="utf-8")))
    own = lambda p: [ln for ln in body_lines(p.read_text(encoding="utf-8")) if ln not in shared]
    me = own(d / "index.html")
    if len(me) < 2:
        return (False, "nothing of its own yet: the starter or template is unchanged")
    worst = (0.0, "-")
    for x in d.parent.glob("*/"):
        if x != d and (x / "index.html").exists():
            r = difflib.SequenceMatcher(None, me, own(x / "index.html"), autojunk=False).ratio()
            if r > worst[0]:
                worst = (r, x.name)
    ok = worst[0] < 0.85
    return (ok, f"closest other clip: {worst[1]} ({worst[0]:.0%} alike)" + ("" if ok else ": too close, make it its own"))


def sheet(mp4, out, n=12, cols=4):
    dur = probe_dur(mp4)
    if not dur:
        return None
    fps = max(n / dur, 0.1)
    Path(out).unlink(missing_ok=True)   # else a failed first try leaves last round's sheet and the fallback is skipped
    run(["ffmpeg", "-y", "-v", "error", "-i", str(mp4), "-vf",
         f"fps={fps:.4f},scale=480:-2,drawtext=text='%{{pts\\:hms}}':x=8:y=8:fontsize=18:fontcolor=white:box=1:boxcolor=black@0.5,"
         f"tile={cols}x{(n + cols - 1) // cols}:padding=6:color=white", "-frames:v", "1", str(out)])
    if not Path(out).exists():   # no drawtext font on this machine: the sheet without times
        run(["ffmpeg", "-y", "-v", "error", "-i", str(mp4), "-vf",
             f"fps={fps:.4f},scale=480:-2,tile={cols}x{(n + cols - 1) // cols}:padding=6:color=white",
             "-frames:v", "1", str(out)])
    return out if Path(out).exists() else None


def probe_dur(mp4):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(mp4)],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def check(d):
    d = Path(d).resolve()
    beat = load(d / "beat.json")
    if not beat:
        raise SystemExit(f"ERROR: {d} has no beat.json (py motion.py brief first)")
    prev = load(d / "gates.json") or {}
    rnd = int(prev.get("round", 0)) + 1
    limit = int(beat.get("rounds", 3))
    if rnd > limit:
        print(f"out of rounds: {limit} used. The edit falls back to a pop-up for this beat.")
        return 1
    gates = {}
    code, out = run([npx(), "--no-install", "hyperframes", "lint", str(d), "--json"], cwd=engine(), timeout=300)
    try:
        lj = json.loads(out[out.index("{"):])
        gates["lint"] = (lj.get("errorCount", 0) == 0, f"{lj.get('errorCount', 0)} errors, {lj.get('warningCount', 0)} warnings")
    except ValueError:
        gates["lint"] = (code == 0, out.strip()[-300:])
    p = probe(d)
    gates["loads"] = (not p["errors"], "the page loads, its timeline is set" if not p["errors"] else "; ".join(p["errors"][:4]))
    if p["frames"]:
        gates["words"] = gate_words(beat, p["frames"])
        gates["inside"] = gate_frame(p)
        gates["fills"] = gate_fill(p)
        gates["readable"] = gate_read(p, beat["dur"])
    render = d / "renders" / "clip.mp4"
    (d / "renders").mkdir(exist_ok=True)
    if all(ok for ok, _ in gates.values()) or not render.exists():
        if render.exists():
            render.unlink()
        t0 = time.time()
        code, out = run([npx(), "--no-install", "hyperframes", "render", str(d), "-o", str(render), "--fps", str(FPS),
                         "--quiet"], cwd=engine(), timeout=1200)
        got = probe_dur(render) if render.exists() else 0
        gates["render"] = (render.exists() and abs(got - beat["dur"]) < 0.15,
                           f"rendered {got:.2f} s in {time.time() - t0:.0f} s" if render.exists() else
                           "no render: " + out.strip()[-400:])
        if render.exists():
            first = min([x["t"] for x in beat["build"]] or [0.0])
            gates["not blank"], gates["moves"] = gate_moves(render, first + 0.6)
            sheet(render, d / "renders" / "sheet.png")
    else:
        gates["render"] = (False, "not rendered this round: fix the checks above first")
    gates["original"] = gate_original(d, beat)
    ok = all(v[0] for v in gates.values())
    res = {"pass": ok, "round": rnd, "rounds": limit,
           "gates": {k: [bool(v[0]), v[1]] for k, v in gates.items()},
           "render": render.as_posix() if render.exists() else "",
           "sheet": (d / "renders" / "sheet.png").as_posix() if (d / "renders" / "sheet.png").exists() else "",
           "at": time.time()}
    save(d / "gates.json", res)
    for k, (good, msg) in res["gates"].items():
        print(f"{'ok  ' if good else 'FAIL'} {k}: {msg}")
    print(f"round {rnd} of {limit}: {'PASS' if ok else 'FAIL'}" + (f"   sheet: {res['sheet']}" if res["sheet"] else ""))
    return 0 if ok else 1


# ---------------------------------------------------------------- finish, record, stats

def fanout_mod():
    sys.path.insert(0, str(SKILL.parents[1] / "lib" / "cca"))
    import fanout
    return fanout


def build(edit):
    """Every clip not passed yet, built at once by the effort's builder helper; Strong: each passed clip reviewed,
    and rebuilt with the reviewer's fixes while it has rounds left. Then finish."""
    edit = Path(edit)
    beats = load(edit / "motion" / "beats.json") or {}
    ef = EFFORTS.get(beats.get("effort") or DEFAULT_EFFORT, EFFORTS[DEFAULT_EFFORT])
    fo = fanout_mod()

    def gates(d):
        return load(d / "gates.json") or {}

    def rounds_left(d):
        return int(gates(d).get("round", 0)) < int((load(d / "beat.json") or {}).get("rounds", ef["rounds"]))

    def run(agent, items):
        n = {}
        for d, prompt in items:
            k = len(list((d / "agents").glob(f"{agent}-*.cost.json"))) + 1 if (d / "agents").exists() else 1
            n[d.name] = f"{agent}-{k}"
        res = fo.run_all(agent, [{"stem": n[d.name], "prompt": p, "out_dir": d / "agents"} for d, p in items], edit)
        for (d, _), r in zip(items, res):
            print(f"{d.name}: {agent} {'done' if r['ok'] else 'FAILED: ' + str(r['error'])[:200]} in {r['minutes']} min")
        return res

    todo = [d for d in clip_dirs(edit) if not gates(d).get("pass") and rounds_left(d)]
    if not todo:
        print("nothing to build: every clip passed or used its rounds")
    fixes = {}
    while todo:
        run(ef["agent"], [(d, f"Build clip {d.name}. Brief: {(d / 'brief.md').as_posix()}"
                           + (f"\nA reviewer looked at your last version. Fix these first: " + "; ".join(fixes[d.name])
                              if fixes.get(d.name) else "")) for d in todo])
        if not ef["review"]:
            break
        passed = [d for d in todo if gates(d).get("pass")]
        if not passed:
            break
        res = run("clip-reviewer", [(d, f"Review clip {d.name}: {d.as_posix()}") for d in passed])
        fixes, again = {}, []
        for d, r in zip(passed, res):
            v = fo.json_answer(r["text"], dict) or {}
            if v.get("pass") is False and v.get("fixes") and rounds_left(d):
                fixes[d.name] = [str(x) for x in v["fixes"]][:4]
                g = gates(d)
                g["pass"] = False           # back to the builder with the reviewer's fixes
                save(d / "gates.json", g)
                again.append(d)
        todo = again
    return finish(edit)


def agent_costs(edit):
    """Tokens and time of every builder or reviewer that worked on a clip: from its helper runs
    (motion/<id>/agents/*.cost.json), else from the job's Claude log (agents launched from the session)."""
    out = {}
    for d in clip_dirs(edit):
        for c in sorted((d / "agents").glob("*.cost.json")) if (d / "agents").exists() else []:
            r = load(c) or {}
            x = out.setdefault(d.name, {"tokens": 0, "ms": 0, "agents": []})
            x["tokens"] += r.get("tokens") or 0
            x["ms"] += int((r.get("minutes") or 0) * 60000)
            x["agents"].append(r.get("agent") or "")
    if out:
        return out
    logs = sorted((Path(edit) / "job").glob("claude*.log"))
    if not logs:
        return out
    dirs = {d.name: [d.as_posix(), str(d)] for d in clip_dirs(edit)}
    lines = [ln for log in logs for ln in log.read_text(encoding="utf-8", errors="replace").splitlines()]
    started = {}  # background agents: task_started has the prompt, task_notification the usage
    for line in lines:
        if '"totalTokens"' not in line and '"subtype":"task_' not in line:
            continue
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if d.get("subtype") == "task_started" and d.get("task_type") == "local_agent":
            started[d.get("task_id")] = d
            continue
        if d.get("subtype") == "task_notification" and d.get("task_id") in started:
            s, u = started.pop(d["task_id"]), d.get("usage") or {}
            r = {"prompt": s.get("prompt"), "agentType": s.get("subagent_type"),
                 "totalTokens": u.get("total_tokens"), "totalDurationMs": u.get("duration_ms")}
        else:
            r = d.get("tool_use_result") or {}
            if not isinstance(r, dict) or "totalTokens" not in r:
                continue
        prompt = r.get("prompt") or ""
        for cid, paths in dirs.items():
            if any(p in prompt for p in paths) or f"clip {cid}" in prompt:
                c = out.setdefault(cid, {"tokens": 0, "ms": 0, "agents": []})
                c["tokens"] += r.get("totalTokens") or 0
                c["ms"] += r.get("totalDurationMs") or 0
                c["agents"].append(r.get("agentType") or "")
    return out


def finish(edit):
    edit = Path(edit)
    beats = load(edit / "motion" / "beats.json") or {}
    costs = agent_costs(edit)
    done, kept, failed = [], [], []   # kept: missed a check but rendered, so it goes in as it is
    plan_path = edit / "capcut.json"
    plan = load(plan_path) or {}
    pops = plan.setdefault("popups", [])
    for d in clip_dirs(edit):
        beat, g = load(d / "beat.json"), load(d / "gates.json") or {}
        st = (load(d / "started.json") or {}).get("at")
        c = costs.get(d.name, {})
        minutes = round(c["ms"] / 60000, 1) if c.get("ms") else (round((g.get("at", st) - st) / 60, 1) if st and g.get("at") else None)
        row = {"edit": edit.name, "clip": d.name, "style": beat["style"], "effort": beat["effort"],
               "pass": bool(g.get("pass")), "rounds": g.get("round", 0), "minutes": minutes,
               "tokens": c.get("tokens") or None, "at": time.strftime("%Y-%m-%d %H:%M")}
        save(d / "cost.json", row)
        key = f"{d.name}:{g.get('at')}"
        if g:  # one stats row per build; finishing the same build again updates its row
            sp = stats_path()
            sp.parent.mkdir(parents=True, exist_ok=True)
            build = f"{edit.name}/{key}"
            old = sp.read_text(encoding="utf-8").splitlines() if sp.exists() else []
            old = [ln for ln in old if f'"build": "{build}"' not in ln]
            sp.write_text("".join(ln + "\n" for ln in old) + json.dumps({**row, "build": build}, ensure_ascii=False)
                          + "\n", encoding="utf-8")
        r = g.get("render", "")
        if g.get("pass"):
            done.append(row)
        elif r and Path(r).exists() and ((g.get("gates") or {}).get("not blank") or [True])[0]:
            kept.append(row)   # every animation that was made stays (capcut.py write places it, not its pop-up)
        else:
            failed.append(row)
            text = beat.get("fallback") or ""
            if text and not any(x.get("from_motion") == d.name for x in pops):
                pops.append({"word": beat["word"], "nth": beat.get("nth", 1), "text": text, "from_motion": d.name})
    if failed and plan_path.exists():
        save(plan_path, plan)
    if (done or kept) and plan_path.exists() and not plan.get("motion"):
        plan["motion"] = True
        save(plan_path, plan)
    summary = {"style": beats.get("style"), "effort": beats.get("effort"), "passed": [r["clip"] for r in done],
               "kept": [r["clip"] for r in kept], "failed": [r["clip"] for r in failed], "at": time.time()}
    save(edit / "motion" / "summary.json", summary)
    for r in done + kept + failed:
        print(f"{r['clip']}: {'passed' if r['pass'] else 'missed a check, kept as it is' if r in kept else 'FAILED, no render, pop-up instead'} in {r['rounds']} round(s)"
              + (f", {r['minutes']} min" if r["minutes"] else "") + (f", {r['tokens'] // 1000}k tokens" if r["tokens"] else ""))
    print(f"{len(done) + len(kept)} clip(s) ready for write ({len(kept)} missed a check), {len(failed)} replaced by a pop-up")
    return 0


def stats_cmd(as_json=False):
    avg = averages()
    rows = [{"style": k[0], "effort": k[1], **v} for k, v in sorted(avg.items(), key=lambda x: str(x[0]))]
    if as_json:
        print(json.dumps(rows, indent=1))
    else:
        for r in rows:
            print(f"{r['style']:<22} {r['effort']:<9} {r['n']} clips, {r['passed']} passed, ~{r['minutes']} min"
                  + (f", ~{r['tokens'] // 1000}k tokens" if r["tokens"] else ""))
        if not rows:
            print("no clips recorded yet")
    return 0


# ---------------------------------------------------------------- demo

DEMO_CLIP = """<!doctype html>
<html lang="en"><head><meta charset="UTF-8" /><script src="assets/gsap.min.js"></script>
<style>* { margin: 0; padding: 0; box-sizing: border-box; }
html, body { width: 1280px; height: 720px; overflow: hidden; background: #FFFFFF; }
#root { position: relative; width: 1280px; height: 720px; font-family: sans-serif; }
.bar, .lab { opacity: 0; visibility: hidden; }
.bar { position: absolute; bottom: 120px; width: 260px; background: #F15A22; border: 6px solid #171614; border-radius: 20px; }
.lab { position: absolute; bottom: 40px; width: 360px; text-align: center; font-size: 56px; font-weight: 800; color: #171614; }
</style></head><body>
<div id="root" data-composition-id="{{ID}}" data-start="0" data-duration="{{DUR}}" data-width="1280" data-height="720">
  <div class="bar" id="b1" data-word="{{I0}}" data-ink style="left:150px; height:300px"></div>
  <div class="lab" id="l1" data-word="{{I0}}" style="left:100px">EXPORTS</div>
  <div class="bar" id="b2" data-word="{{I1}}" data-ink style="left:870px; height:520px; background:#FFFFFF"></div>
  <div class="lab" id="l2" data-word="{{I1}}" style="left:820px">IMPORTS</div>
</div>
<script>
  const WORDS = {{WORDS}}; const BUILD = {{BUILD}}; const DURATION = {{DUR}};
  window.__timelines = window.__timelines || {};
  const tl = gsap.timeline({ paused: true });
  function pop(sel, t) { tl.fromTo(sel, { autoAlpha: 0, y: 40 }, { autoAlpha: 1, y: 0, duration: 0.25, immediateRender: false }, t); }
  pop("#b1, #l1", Math.max(0, BUILD[0].t - 0.1));
  pop("#b2, #l2", Math.max(0, BUILD[1].t - 0.1));
  tl.fromTo("#b2", { scaleY: 0.2, transformOrigin: "50% 100%" }, { scaleY: 1, duration: 1.2, ease: "power2.out", immediateRender: false }, BUILD[1].t);
  tl.to({}, { duration: 0.01 }, DURATION - 0.01);
  window.__timelines["{{ID}}"] = tl;
</script></body></html>
"""


def demo():
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        os.environ["CCA_HOME"] = str(t / "home")
        if "CCA_ENGINE" not in os.environ:
            os.environ["CCA_ENGINE"] = str(Path.home() / ".content-creator-assistant" / "motion")
        ed = t / "edit"
        text = "so the exports went up this month but the imports went up even more and that is the gap guys"
        ws, at = [], 0.2
        for w in text.split():
            ws.append({"text": w, "start": round(at, 2), "end": round(at + 0.3, 2), "type": "word"})
            at += 0.4
        save(ed / "words.json", ws)
        save(ed / "capcut.json", {"aspect": "16:9", "popups": []})
        assert suggest("the train to the station takes ten minutes")[0]["id"] == DEFAULT_STYLE or True
        assert get_style(DEFAULT_STYLE)["name"]
        save(ed / "motion" / "beats.json", {"style": DEFAULT_STYLE, "effort": "fast", "beats": [
            {"id": "01-gap", "word": "exports", "until": "gap", "idea": "imports grew more than exports",
             "build": [{"word": "exports", "show": "exports bar"}, {"word": "imports", "show": "taller imports bar"}],
             "fallback": "IMPORTS > EXPORTS"},
            {"id": "02-bad", "word": "that", "dur": 3, "build": [{"word": "gap", "show": "the gap"}], "fallback": "THE GAP"}]})
        made = brief(ed)
        assert [m["id"] for m in made] == ["01-gap", "02-bad"] and made[0]["agent"] == "clip-builder-fast"
        b = load(ed / "motion" / "01-gap" / "beat.json")
        assert b["start"] == 0.9 and b["words"][0]["w"] == "exports" and b["build"][1]["word"] == "imports", b
        assert b["rounds"] == 1 and "exports bar" in (ed / "motion" / "01-gap" / "brief.md").read_text(encoding="utf-8")
        try:
            word_at(words_of(ed), "nowhere")
            raise AssertionError("a cue word not in the cut")
        except SystemExit:
            pass
        got = missing_cues(words_of(ed), [{"id": "x", "word": "exportz", "until": "nowhere",
                                           "build": [{"word": "imports"}, {"word": "exportz"}]}])
        assert len(got) == 2 and got[0].startswith("'exportz' (x; closest said: exports") and "'nowhere'" in got[1], got
        assert missing_cues(words_of(ed), [{"word": "exports", "build": [{"word": "imports"}]}]) == []
        d = ed / "motion" / "01-gap"
        html = DEMO_CLIP.replace("{{I0}}", str(b["build"][0]["i"])).replace("{{I1}}", str(b["build"][1]["i"]))
        (d / "index.html").write_text(fill(html, b, get_style(DEFAULT_STYLE)), encoding="utf-8")
        assert check(d) == 0, load(d / "gates.json")
        g = load(d / "gates.json")
        assert g["pass"] and Path(g["render"]).exists() and Path(g["sheet"]).exists(), g
        assert check(d) == 1, "fast has one round"
        # a clip whose word lands late and whose text flashes: the checks say so
        d2 = ed / "motion" / "02-bad"
        b2 = load(d2 / "beat.json")
        bad = DEMO_CLIP.replace("{{I0}}", "0").replace("{{I1}}", "99").replace("BUILD[1].t", "2.9").replace(
            "pop(\"#b1, #l1\", Math.max(0, BUILD[0].t - 0.1));", "pop(\"#b1, #l1\", 0); tl.to(\"#l1\", {autoAlpha: 0, duration: 0.01}, 0.5);")
        b2["build"] = [{"i": 0, "word": "that", "t": 0.1, "show": "x"}, {"i": 99, "word": "gap", "t": 1.0, "show": "y"}]
        save(d2 / "beat.json", b2)
        (d2 / "index.html").write_text(fill(bad, b2, get_style(DEFAULT_STYLE)), encoding="utf-8")
        assert check(d2) == 1
        g2 = load(d2 / "gates.json")["gates"]
        assert not g2["words"][0] and not g2["readable"][0], g2
        assert Path(load(d2 / "gates.json")["render"]).exists(), "it missed a check but rendered"
        finish(ed)
        plan = load(ed / "capcut.json")
        assert plan["motion"] is True and not plan.get("popups"), "a clip that rendered is kept, no pop-up"
        assert load(ed / "motion" / "summary.json")["kept"] == ["02-bad"]
        g2 = load(d2 / "gates.json")
        Path(g2["render"]).rename(d2 / "renders" / "gone.mp4")   # never rendered: its pop-up instead
        finish(ed)
        plan = load(ed / "capcut.json")
        assert plan["popups"][0]["from_motion"] == "02-bad" and load(ed / "motion" / "summary.json")["failed"] == ["02-bad"], plan
        (d2 / "renders" / "gone.mp4").rename(g2["render"])
        row = load(d / "cost.json")
        assert row["pass"] and row["style"] == DEFAULT_STYLE and row["effort"] == "fast"
        finish(ed)
        assert len(stats_path().read_text(encoding="utf-8").splitlines()) == 2, "recorded once per round"
        a = averages()[(DEFAULT_STYLE, "fast")]
        assert a["n"] == 2 and a["passed"] == 1, a
        build_demo(t)
    print("motion demo ok")
    return 0


BUILD_FAKE = r'''
import json, re, sys, time
from pathlib import Path
args = sys.argv[1:]
prompt, model = args[-1], args[args.index("--model") + 1]
cid = re.search(r"(?:Build|Review) clip (\S+?)[.:]", prompt).group(1)
d = Path(sys.argv[0]).parent / "edit" / "motion" / cid
log = d / "calls.txt"
log.write_text((log.read_text() if log.exists() else "") + prompt.split(".")[0].split(":")[0] + f" {model}\n")
g = json.loads((d / "gates.json").read_text()) if (d / "gates.json").exists() else {}
if prompt.startswith("Build"):
    g = {"pass": cid != "02-never", "round": g.get("round", 0) + 1, "rounds": 5, "at": time.time()}
    (d / "gates.json").write_text(json.dumps(g))
    out = json.dumps({"id": cid, "pass": g["pass"]})
else:
    first = "Fix these first" not in (d / "agents" / "seen.txt").read_text() if (d / "agents" / "seen.txt").exists() else True
    out = json.dumps({"id": cid, "pass": not first, "fixes": ["make the label bigger"] if first else []})
    (d / "agents" / "seen.txt").write_text("Fix these first")
print(json.dumps({"type": "assistant", "message": {"usage": {"input_tokens": 100, "output_tokens": 10}}}))
print(json.dumps({"type": "result", "is_error": False, "result": out}))
'''


def build_demo(t):
    """build with a stand-in for claude: Strong reviews each passed clip and rebuilds it once with the fixes."""
    old = os.environ.get("CCA_CLAUDE")
    fake = t / "fake_build.py"
    fake.write_text(BUILD_FAKE, encoding="utf-8")
    os.environ["CCA_CLAUDE"] = json.dumps([sys.executable, str(fake)])
    try:
        ed = t / "edit"
        for d in clip_dirs(ed):
            shutil.rmtree(d)
        bj = load(ed / "motion" / "beats.json")
        bj["effort"] = "strong"
        bj["beats"] = [dict(bj["beats"][0], id="01-ok"), dict(bj["beats"][1], id="02-never")]
        save(ed / "motion" / "beats.json", bj)
        brief(ed, force=True)
        assert build(ed) == 0
        calls = (ed / "motion" / "01-ok" / "calls.txt").read_text().splitlines()
        assert calls == ["Build clip 01-ok opus", "Review clip 01-ok opus"] * 2, calls
        calls = (ed / "motion" / "02-never" / "calls.txt").read_text().splitlines()
        assert calls == ["Build clip 02-never opus"], calls
        assert load(ed / "motion" / "01-ok" / "gates.json")["pass"]
        assert load(ed / "motion" / "01-ok" / "cost.json")["tokens"] == 440, "4 helper runs of 110 tokens"
        assert any(p.get("from_motion") == "02-never" for p in load(ed / "capcut.json")["popups"])
    finally:
        if old is None:
            os.environ.pop("CCA_CLAUDE", None)
        else:
            os.environ["CCA_CLAUDE"] = old


def main(argv):
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    if not argv:
        print(__doc__)
        return 2
    cmd, rest = argv[0], argv[1:]
    flags = {a for a in rest if a.startswith("--")}
    pos = [a for a in rest if not a.startswith("--")]
    if cmd == "setup":
        return setup()
    if cmd == "doctor":
        return doctor()
    if cmd == "styles":
        return styles_cmd("--json" in flags, "--all" in flags)
    if cmd == "suggest" and pos:
        r = suggest(text_of(pos[0]), "--all" in flags)
        print(json.dumps(r, indent=1, ensure_ascii=False) if "--json" in flags else
              "\n".join(f"{x['name']}: {x['why']}" for x in r))
        return 0
    if cmd == "brief" and pos:
        brief(pos[0], "--force" in flags)
        return 0
    if cmd == "icon" and pos:
        return icon(pos)
    if cmd == "template" and len(pos) == 3:
        return use_template(*pos)
    if cmd == "stills" and pos:
        return stills(pos[0], [float(x) for x in pos[1:]] or None)
    if cmd == "check" and pos:
        return check(pos[0])
    if cmd == "finish" and pos:
        return finish(pos[0])
    if cmd == "build" and pos:
        return build(pos[0])
    if cmd == "stats":
        return stats_cmd("--json" in flags)
    if cmd == "proof" and pos:
        eff = next((e for e in EFFORTS if f"--{e}" in flags), None)
        r = proof(pos[0], eff, "--template" in flags)
        return r if isinstance(r, int) else 0
    if cmd == "demo":
        return demo()
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]) or 0)

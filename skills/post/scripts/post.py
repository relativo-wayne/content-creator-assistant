#!/usr/bin/env python3
"""The brief the voiceover script and the post cards are written from, and the saved post cards. Stdlib only.

    py post.py brief <edit folder>                 edits/<name>/brief.md: the AI edit as the user left it
    py post.py cards <edit folder> <new.json>      merge a cards file Claude wrote into post/cards.json (checked)
    py post.py show <edit folder>                  the saved cards as JSON
    py post.py demo                                self-check

The brief is read from the AI-edit copy the edit wrote (copy.txt), at its newest saved timeline, so a retouch in
CapCut counts: the timeline's length, every main clip (cut seconds, the file, what the file name says it shows),
everything said (the captions on the timeline, on the final clock), the headline, pop-ups and CTA, the
animations and b-roll, the recipe and job notes, and 2-3 captions from earlier posts (the user's own voice).

post/cards.json:
    {"hooks": [{"text", "angle"}] x10, "pick": [i, j],
     "youtube": {"title", "backups": [2], "description", "tags"},
     "tiktok": "...", "facebook": "...", "facts": [{"claim", "status": "ok"|"check"|"wrong", "note"}],
     "at": <time>, "written": {"<card>": <time>}}
A cards file Claude writes holds any of those keys; only the keys it holds are replaced (Write again on one card).
"""
import json
import os
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent.parent
sys.path.insert(0, str(ROOT / "skills" / "capcut" / "scripts"))
import capcut  # noqa: E402

CARDS = ("hooks", "pick", "youtube", "tiktok", "facebook", "facts")
S = 1e6


def load(p, default=None):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def save(p, d):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8")


def clock(sec):
    sec = max(0, int(round(sec)))
    return f"{sec // 60}:{sec % 60:02d}"


def copy_name(ed):
    """The AI-edit copy this edit wrote (copy.txt), else the newest "<project> - AI edit" there is."""
    ed = Path(ed)
    if (ed / "copy.txt").exists():
        return (ed / "copy.txt").read_text(encoding="utf-8").strip()
    job = load(ed / "job" / "job-id.json", {}).get("id")
    proj = (load(capcut.app_home() / "jobs" / f"{job}.json", {}) or {}).get("project") if job else None
    root = capcut.drafts_root()
    cands = [d for d in root.iterdir() if proj and re.match(re.escape(proj) + r" - AI edit( \d+)?$", d.name)] \
        if root.is_dir() else []
    if not cands:
        sys.exit(f"ERROR: no AI edit for {ed.name}: no copy.txt and no '<project> - AI edit' in CapCut")
    return max(cands, key=lambda d: (d / "draft_content.json").stat().st_mtime).name


def newest_timeline(pd):
    """The timeline as the user last saved it: CapCut 9+ keeps a second copy under Timelines/, the newer one wins."""
    files = [f for f in capcut.timeline_files(pd) if f.name == "draft_content.json" and f.exists()]
    return capcut.read_draft(max(files, key=lambda f: f.stat().st_mtime).parent)


def text_of(mat):
    try:
        return json.loads(mat.get("content") or "{}").get("text", "")
    except ValueError:
        return mat.get("content", "")


def what_shows(path):
    """A readable guess of what a clip shows, from its file name ("..._VLOG_Takao-Summit-Lookout-Rain.mp4")."""
    stem = Path(path).stem
    stem = re.sub(r"^\d{8}-\d{6}_", "", stem)
    parts = stem.split("_")
    return " ".join(p.replace("-", " ") for p in parts[1:]) if len(parts) > 1 else stem.replace("-", " ").replace("_", " ")


def timeline(pd):
    d = newest_timeline(pd)
    by_id = {}
    for k, arr in d["materials"].items():
        for x in arr if isinstance(arr, list) else []:
            if isinstance(x, dict) and "id" in x:
                by_id[x["id"]] = (k, x)
    out = {"length": d.get("duration", 0) / S, "main": [], "said": [], "cards": [], "overlays": [], "audio": []}
    for i, t in enumerate(d["tracks"]):
        for s in t.get("segments", []):
            k, m = by_id.get(s["material_id"], ("?", {}))
            a = s["target_timerange"]["start"] / S
            b = a + s["target_timerange"]["duration"] / S
            if t["type"] == "video" and i == 0:
                out["main"].append({"at": a, "to": b, "file": Path(m.get("path", "?")).name,
                                    "shows": what_shows(m.get("path", "")), "volume": round(s.get("volume", 1.0), 2)})
            elif t["type"] == "video":
                kind = "animation" if "/motion/" in m.get("path", "").replace("\\", "/") else "b-roll"
                out["overlays"].append({"at": a, "to": b, "kind": kind, "file": Path(m.get("path", "?")).name})
            elif t["type"] == "text":
                txt = text_of(m).replace("\n", " / ")
                (out["said"] if m.get("type") == "subtitle" else out["cards"]).append({"at": a, "to": b, "text": txt})
            elif t["type"] == "audio":
                out["audio"].append({"at": a, "to": b, "track": t.get("name") or "", "name": m.get("name", "")})
    for v in out.values():
        if isinstance(v, list):
            v.sort(key=lambda x: x["at"])
    return out


def past_captions(ed, n=3):
    """Captions from the user's earlier posts (other edits' post/cards.json), newest first: their own voice."""
    rows = []
    for f in (capcut.app_home() / "edits").glob("*/post/cards.json"):
        if f.parent.parent.resolve() == Path(ed).resolve():
            continue
        c = load(f, {})
        if c.get("posted") and (c.get("tiktok") or c.get("facebook")):
            rows.append((c.get("at", 0), f.parent.parent.name, c))
    rows.sort(reverse=True)
    return [{"edit": name, "youtube_title": (c.get("youtube") or {}).get("title", ""), "tiktok": c.get("tiktok", ""),
             "facebook": c.get("facebook", "")} for _, name, c in rows[:n]]


def brief(ed):
    ed = Path(ed)
    name = copy_name(ed)
    pd = capcut.project_dir(name)
    tl = timeline(pd)
    job = load(capcut.app_home() / "jobs" / f"{load(ed / 'job' / 'job-id.json', {}).get('id')}.json", {}) or {}
    L = [f"# Brief: {name}", "",
         f"- Length: {clock(tl['length'])} ({tl['length']:.1f} s)",
         f"- Recipe: {job.get('recipe') or 'unknown'}; voiceover: {(job.get('choices') or {}).get('voiceover', 'unknown')}",
         f"- The user's notes for the edit: {job.get('notes') or '(none)'}",
         f"- Read from: {pd.as_posix()} (the newest saved timeline: the user's retouch counts)", ""]
    L += ["## Cards on screen (headline, pop-ups, CTA)", ""]
    L += [f"- {clock(c['at'])}-{clock(c['to'])}: {c['text']}" for c in tl["cards"]] or ["- none"]
    L += ["", "## Animations and b-roll", ""]
    L += [f"- {clock(o['at'])}-{clock(o['to'])}: {o['kind']} ({o['file']})" for o in tl["overlays"]] or ["- none"]
    L += ["", "## The timeline, clip by clip", "",
          "Volume 1.0: the clip's own sound plays. Lower: it is already ducked (a voiceover goes there). What each",
          "clip shows is read from its file name. Said: the captions inside the clip, on the final clock.", "",
          "| Time | Shows | Volume | Said |", "|---|---|---|---|"]
    for c in tl["main"]:
        said = " ".join(x["text"] for x in tl["said"] if c["at"] - 0.05 <= x["at"] < c["to"] - 0.05)
        L.append(f"| {clock(c['at'])}-{clock(c['to'])} | {c['shows'] or c['file']} | {c['volume']} | {said or '(quiet)'} |")
    gaps, last = [], 0.0
    for x in tl["said"]:
        if x["at"] - last >= 4:
            gaps.append((last, x["at"]))
        last = max(last, x["to"])
    if tl["length"] - last >= 4:
        gaps.append((last, tl["length"]))
    L += ["", "## Quiet stretches (4 s or more with nothing said: room for a voiceover line)", ""]
    L += [f"- {clock(a)}-{clock(b)} ({b - a:.0f} s)" for a, b in gaps] or ["- none"]
    L += ["", "## Sounds", ""]
    seen = {}
    for a in tl["audio"]:
        seen.setdefault(a["track"] or "audio", set()).add(a["name"])
    L += [f"- {k}: {', '.join(sorted(n for n in v if n))}" for k, v in seen.items()] or ["- none"]
    past = past_captions(ed)
    L += ["", "## The user's earlier captions (their own voice)", ""]
    L += [f"- {p['edit']}: YouTube \"{p['youtube_title']}\"; TikTok \"{p['tiktok']}\"; Facebook \"{p['facebook']}\""
          for p in past] or ["- none yet"]
    if (ed / "vo" / "script.md").exists():
        L += ["", "## The voiceover script (written for this edit)", "", (ed / "vo" / "script.md").read_text(encoding="utf-8")]
    out = ed / "brief.md"
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"brief: {name}, {clock(tl['length'])}, {len(tl['main'])} clips, {len(tl['said'])} caption lines, "
          f"{len(gaps)} quiet stretches -> {out.as_posix()}")
    return out


def check_cards(c):
    """What is wrong with a cards file, in plain words ([] when it is fine)."""
    bad = []
    if "hooks" in c:
        h = c["hooks"]
        if not (isinstance(h, list) and len(h) == 10 and all(isinstance(x, dict) and x.get("text") for x in h)):
            bad.append("hooks: exactly 10, each {\"text\", \"angle\"}")
    if "pick" in c and not (isinstance(c["pick"], list) and all(isinstance(i, int) and 0 <= i < 10 for i in c["pick"])):
        bad.append("pick: the indexes (0-9) of the 2 recommended hooks")
    if "youtube" in c:
        y = c["youtube"]
        if not (isinstance(y, dict) and y.get("title") and y.get("description")):
            bad.append("youtube: {\"title\", \"backups\", \"description\", \"tags\"}")
        elif len(y["title"]) > 100:
            bad.append("youtube.title: 100 characters at most")
    for k in ("tiktok", "facebook"):
        if k in c and not (isinstance(c[k], str) and c[k].strip()):
            bad.append(f"{k}: one caption as text")
    if "facts" in c and not (isinstance(c["facts"], list) and all(isinstance(x, dict) and x.get("claim") for x in c["facts"])):
        bad.append("facts: [{\"claim\", \"status\", \"note\"}]")
    extra = [k for k in c if k not in CARDS]
    if extra:
        bad.append(f"unknown keys: {', '.join(extra)}")
    return bad


def merge_cards(ed, new):
    ed = Path(ed)
    c = load(new, None) if isinstance(new, (str, Path)) else new
    if not isinstance(c, dict):
        sys.exit(f"ERROR: {new} is not a JSON object")
    bad = check_cards(c)
    if bad:
        sys.exit("ERROR: the cards file needs fixing: " + "; ".join(bad))
    p = ed / "post" / "cards.json"
    cur = load(p, {}) or {}
    now = round(time.time(), 2)
    cur.update(c)
    cur["at"] = now
    cur.setdefault("written", {}).update({k: now for k in c})
    save(p, cur)
    print(f"cards: {', '.join(c)} -> {p.as_posix()}")
    return cur


def demo():
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        os.environ["CAPCUT_DRAFTS"], os.environ["CCA_HOME"] = str(t / "drafts"), str(t / "home")
        pd = t / "drafts" / "Trip - AI edit"
        pd.mkdir(parents=True)
        ed = t / "home" / "edits" / "trip"
        (ed / "job").mkdir(parents=True)
        (ed / "copy.txt").write_text("Trip - AI edit", encoding="utf-8")
        cap = lambda i, s: {"id": f"t{i}", "type": "subtitle", "content": json.dumps({"text": s})}
        d = {"duration": 30_000_000, "materials": {
            "videos": [{"id": "v1", "path": "C:/x/20261109-091227_JP-Takao-D8_BROLL_Summit-Rain.mp4"},
                       {"id": "v2", "path": "C:/x/talk.mp4"}, {"id": "m1", "path": "C:/e/motion/01/renders/clip.mp4"}],
            "texts": [cap(1, "ang lamig dito"), cap(2, "worth it ba"), {"id": "h", "type": "text",
                                                                        "content": json.dumps({"text": "MT. TAKAO\nWORTH IT?"})}],
            "audios": [{"id": "a1", "name": "Travel Vlog Chill"}]},
            "tracks": [{"type": "video", "segments": [
                {"material_id": "v1", "target_timerange": {"start": 0, "duration": 12_000_000}, "volume": 1.0},
                {"material_id": "v2", "target_timerange": {"start": 12_000_000, "duration": 18_000_000}, "volume": 0.08}]},
                {"type": "video", "name": "ai-overlays", "segments": [
                    {"material_id": "m1", "target_timerange": {"start": 14_000_000, "duration": 4_000_000}}]},
                {"type": "text", "segments": [
                    {"material_id": "t1", "target_timerange": {"start": 1_000_000, "duration": 2_000_000}},
                    {"material_id": "t2", "target_timerange": {"start": 10_000_000, "duration": 1_500_000}}]},
                {"type": "text", "segments": [{"material_id": "h", "target_timerange": {"start": 0, "duration": 3_000_000}}]},
                {"type": "audio", "name": "ai-music", "segments": [
                    {"material_id": "a1", "target_timerange": {"start": 0, "duration": 30_000_000}}]}]}
        capcut.save(pd / "draft_content.json", d)
        b = brief(ed).read_text(encoding="utf-8")
        assert "0:30" in b and "MT. TAKAO / WORTH IT?" in b and "animation" in b, b
        assert "| 0:00-0:12 | BROLL Summit Rain | 1.0 | ang lamig dito worth it ba |" in b, b
        assert "| 0:12-0:30 | talk | 0.08 | (quiet) |" in b, b
        assert "- 0:03-0:10 (7 s)" in b and "- 0:12-0:30 (18 s)" in b, b
        assert "ai-music: Travel Vlog Chill" in b
        hooks = [{"text": f"HOOK {i}", "angle": "price"} for i in range(10)]
        try:
            merge_cards(ed, {"hooks": hooks[:3]})
            raise AssertionError("3 hooks pass")
        except SystemExit as e:
            assert "exactly 10" in str(e)
        merge_cards(ed, {"hooks": hooks, "pick": [0, 3], "tiktok": "Mt. Takao worth it? #japan",
                         "facebook": "Umakyat kami.\n📍 Mt. Takao", "youtube": {"title": "Mt. Takao", "backups": [],
                                                                               "description": "d", "tags": "x"}})
        first = load(ed / "post" / "cards.json")
        time.sleep(0.02)
        c = merge_cards(ed, {"tiktok": "Bagong caption #japan"})
        assert c["tiktok"] == "Bagong caption #japan" and c["hooks"] == hooks and c["facebook"] == first["facebook"]
        assert c["written"]["tiktok"] > c["written"]["hooks"], "Write again replaces that one card only"
        assert past_captions(ed) == []
        c["posted"] = True
        save(ed / "post" / "cards.json", c)
        other = t / "home" / "edits" / "next"
        other.mkdir(parents=True)
        assert past_captions(other)[0]["tiktok"] == "Bagong caption #japan"
    print("post demo ok")
    return 0


def main(argv):
    if argv[:1] == ["demo"]:
        return demo()
    if argv[:1] == ["brief"] and len(argv) == 2:
        brief(argv[1])
        return 0
    if argv[:1] == ["cards"] and len(argv) == 3:
        merge_cards(argv[1], argv[2])
        return 0
    if argv[:1] == ["show"] and len(argv) == 2:
        print(json.dumps(load(Path(argv[1]) / "post" / "cards.json", {}), indent=1, ensure_ascii=False))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]) or 0)

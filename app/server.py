#!/usr/bin/env python3
"""Content Creator Assistant: the local server and its one page. Stdlib only.

    py app/server.py [--port 8765]   serve the page at http://localhost:8765
    py app/server.py projects        the Projects list as JSON (what the page shows)
    py app/server.py demo            self-check on a throwaway drafts folder (a stand-in for Claude)

The CapCut projects come straight from CapCut's drafts folder (skills/capcut/scripts/capcut.py). The app's own state
lives in its data folder, ~/.content-creator-assistant (CCA_HOME overrides it):

    projects/<slug>/state.json   {"recipe": null, "stages": {"edit": "done", ...}, "needs_you": null}
    jobs/<id>.json               one edit job (lib/cca/jobs.py); its feed and chat are in edits/<slug>/job/
    edits/<slug>/                the project's edit folder (transcript, cut, plan)
    settings.json                {"broll_folder": "...", "clips_folder": "..."} (dropped clips: Videos/Content Creator Assistant)
    thumbs/<slug>.jpg            a first frame, for a project whose CapCut cover is still blank

API (JSON): GET /api/overview, /api/project/<name>, /api/job/<id>, /api/settings;
POST /api/jobs (Edit in CapCut), /api/job/<id>/chat, /api/job/<id>/done, /api/job/<id>/learn[/start], /api/project/<name>/retouched,
/api/job/<id>/voiceover (write the script), /api/job/<id>/insert (put the takes on the timeline),
/api/creator {"handle", "base", "paths"?, "folder"?, "links"?} (New recipe from @creator),
/api/job/<id>/queue/<msg>/(cancel|now|stop), /api/job/<id>/undo,
/api/job/<id>/post {"card"?} (all cards, or Write again on one), /api/job/<id>/facts, /api/job/<id>/posted,
/api/settings, /api/new (New from clips: make the CapCut project, then the edit job), /api/upload?project=&file=
(one dropped file, the raw bytes, saved into the clips folder); GET /api/capcut-open, GET /api/motion?text= (the animation styles before there is a project).
"""
import base64
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

ROOT = Path(__file__).resolve().parent.parent
WEB = Path(__file__).resolve().parent / "web"
sys.path.insert(0, str(ROOT / "skills" / "capcut" / "scripts"))
sys.path.insert(0, str(ROOT / "skills" / "cut" / "scripts"))
sys.path.insert(0, str(ROOT / "lib" / "cca"))
sys.path.insert(0, str(ROOT / "skills" / "motion" / "scripts"))
sys.path.insert(0, str(ROOT / "skills" / "post" / "scripts"))
import capcut  # noqa: E402
import creator  # noqa: E402
import newproject  # noqa: E402
import motion  # noqa: E402
import chatfeed  # noqa: E402
import cut  # noqa: E402
import recipes  # noqa: E402
import jobs  # noqa: E402
import library  # noqa: E402
import runner  # noqa: E402
import tasks  # noqa: E402
import undo  # noqa: E402
import post  # noqa: E402

VERSION = "0.1.0"
STAGES = jobs.STAGES
ADDS = ["cut", "zooms", "popups", "broll", "motion", "music"]


def recipe_rows():
    """The recipes for the page: their defaults and the last change to their style (not the style itself)."""
    out = []
    for r in recipes.all_recipes():
        h = recipes.history(r["id"], 1)
        out.append({k: r[k] for k in ("id", "name", "aspect", "media", "voiceover", "add")} |
                   {"motion_style": r.get("motion_style"), "creator": (r.get("creator") or {}).get("handle"),
                    "description": r.get("description") or "", "built_in": r["id"] in recipes.BUILT_IN,
                    "from_edit": bool(r.get("made_from"))} |
                   {"last_change": h[-1] if h else None})
    return out
COPY_RE = re.compile(r"^(.*) - AI edit(?: \d+)?$")
VIDEO_EXT = (".mp4", ".mov", ".m4v", ".mkv", ".avi")
IMAGE_EXT = (".jpg", ".jpeg", ".png", ".webp")


def home():
    return capcut.app_home()


def slug(name):
    return jobs.slug(name)


def read_json(p, default):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def state(name):
    return jobs.project_state(name)


def settings():
    return read_json(home() / "settings.json", {})


def has_timeline(d):
    """True when the project's timeline holds any video: its CapCut cover is then a real frame, not a blank one."""
    try:
        return any(t.get("segments") for t in capcut.load(d / "draft_content.json")["tracks"] if t["type"] == "video")
    except (OSError, ValueError, KeyError):
        return False


def first_media(d):
    try:
        for v in capcut.media_entries(d):
            p = v["file_Path"]
            if os.path.exists(p) and p.lower().endswith(VIDEO_EXT + IMAGE_EXT):
                return p
    except (OSError, ValueError, KeyError):
        pass
    return None


def thumb_path(name):
    """The best picture for a project's card: its own cover once it has a timeline, else its latest AI edit's cover,
    else a first frame of its first clip (made once with ffmpeg), else its own (blank) cover."""
    g = groups().get(name)
    if not g:
        return None
    if g["original"] and has_timeline(g["original"]) and (g["original"] / "draft_cover.jpg").exists():
        return g["original"] / "draft_cover.jpg"
    for c in g["copies"]:
        if (c / "draft_cover.jpg").exists():
            return c / "draft_cover.jpg"
    src = g["original"] and first_media(g["original"])
    blank = g["original"] / "draft_cover.jpg" if g["original"] and (g["original"] / "draft_cover.jpg").exists() else None
    if not src:
        return blank   # an empty project: CapCut's own cover for it
    out = home() / "thumbs" / f"{slug(name)}.jpg"
    if out.exists() and out.stat().st_mtime >= os.path.getmtime(src):
        return out
    if not shutil.which("ffmpeg"):
        return blank
    out.parent.mkdir(parents=True, exist_ok=True)
    seek = [] if src.lower().endswith(IMAGE_EXT) else ["-ss", "1"]
    r = subprocess.run(["ffmpeg", "-v", "error", *seek, "-i", src, "-frames:v", "1", "-vf", "scale=360:-2", "-y", str(out)],
                       capture_output=True)
    return out if r.returncode == 0 and out.exists() else blank


def groups():
    """{project name: {"original": dir or None, "copies": [dir, newest first]}}. An AI edit copy is never a project
    of its own: it belongs to the project it was copied from (by name), even when that one is gone."""
    out = {}
    root = capcut.drafts_root()
    if not root.is_dir():
        return out
    for d in root.iterdir():
        if not (d / "draft_content.json").exists():
            continue
        m = COPY_RE.match(d.name)
        g = out.setdefault(m.group(1) if m else d.name, {"original": None, "copies": []})
        if m:
            g["copies"].append(d)
        else:
            g["original"] = d
    for g in out.values():
        g["copies"].sort(key=lambda c: os.path.getmtime(c / "draft_content.json"), reverse=True)
    return out


def latest_jobs():
    out = {}
    for j in jobs.all_jobs():   # newest first: the first one seen per project is its latest
        if j["project"] not in out and j["state"] in ("waiting", "done") and not runner.alive(j):
            j = learn_settle(j)   # a review whose changes are all placed no longer needs the user
        out.setdefault(j["project"], j)
    return out


def settled(stages):
    """Posted is the end: a step still open before Post (a voiceover a talking head never needed) was skipped, so
    the bar and the stage line don't say "Next: voiceover" on a posted video. Learn is optional and keeps its state.
    Only the view changes: Not posted (undo) brings the steps back as they were."""
    if stages.get("post") != "done":
        return stages
    return {s: ("skipped" if s not in ("post", "learn") and v in ("todo", "doing") else v) for s, v in stages.items()}


def project_list():
    rows = []
    lj = latest_jobs()
    for name, g in groups().items():
        dirs = ([g["original"]] if g["original"] else []) + g["copies"]
        try:
            entries = capcut.media_entries(dirs[0]) if (dirs[0] / "draft_meta_info.json").exists() else []
        except (OSError, ValueError):
            entries = []
        changed = max(os.path.getmtime(x / "draft_content.json") for x in dirs)
        st = state(name)
        stages = {s: "todo" for s in STAGES}
        if g["copies"]:
            stages["edit"] = "done"
        j = lj.get(name)
        stages = settled(vo_stage(stages | (st.get("stages") or {}), j))
        rows.append({
            "name": name,
            "changed": changed,
            "ai_edit": g["copies"][0].name if g["copies"] else None,
            "original_missing": g["original"] is None,
            "media": len(entries),
            "offline": sum(not os.path.exists(m["file_Path"]) for m in entries),   # moved or deleted since import
            "usable": sum(m.get("metetype") in ("video", "photo") and os.path.exists(m["file_Path"]) for m in entries),
            "bare": bool(g["original"]) and not has_timeline(g["original"]),   # only media imported, empty timeline
            "recipe": st.get("recipe"),
            "stages": stages,
            "needs_you": (j["needs"] if j and j["state"] == "waiting" else None) or st.get("needs_you"),
            "edited": bool(g["copies"]) or stages["edit"] == "done",
            "job": {"id": j["id"], "state": j["state"], "updated": j.get("updated")} if j else None,
            "learn_open": recipes.open_count(j["edit"]) if j else 0,   # Learn changes still to place, as the job page shows
            "checks_open": sum(not c["done"] for c in j.get("checks") or []) if j else 0,   # still to check in CapCut
            **({"post_cards": (ps := post_state(j))["cards"], "facts_open": ps["facts_open"]} if j else {"post_cards": False, "facts_open": 0}),
            "set_aside": bool(st.get("set_aside")),   # the user won't finish it: out of Home's counts, under its own chip
        })
    rows.sort(key=lambda r: r["changed"], reverse=True)
    return rows


def last_step(j):
    return j["steps"][-1]["text"] if j.get("steps") else "Starting"


def overview():
    ps = project_list()
    js = latest_jobs()
    working = [j for j in js.values() if j["state"] in ("working", "queued")]
    working.sort(key=lambda j: j.get("updated", 0), reverse=True)
    live = {"project": working[0]["project"], "step": last_step(working[0]), "job": working[0]["id"]} if working else None
    needs = []
    for p in ps:
        if not p["needs_you"]:
            continue
        j = js.get(p["name"])
        needs.append({"project": p["name"], "action": p["needs_you"],
                      "job": j["id"] if j else None})
    return {"version": VERSION, "drafts": str(capcut.drafts_root()), "recipes": recipe_rows(), "stages": STAGES,
            "live": live, "needs_you": needs, "projects": ps,
            "settings": settings_view(), "creators": creator_runs()}


# ---------------------------------------------------------------- the project panel

def has_recording(d):
    try:
        dc = capcut.load(d / "draft_content.json")
    except (OSError, ValueError):
        return False
    return any(a.get("type") == "record" or "audio_record" in a.get("path", "") for a in dc["materials"].get("audios", []))


def detect(name):
    """What is in the project, in a line ("82 s take, 15 screenshots, no voiceover"), and the recipe it looks like."""
    g = groups().get(name)
    if not g or not g["original"]:
        return {"line": "The original project is not in CapCut any more", "guess": None, "take": None, "tall": None}
    d = g["original"]
    try:
        media = capcut.media_entries(d)
    except (OSError, ValueError):
        media = []
    vids = [m for m in media if m.get("metetype") == "video" and os.path.exists(m["file_Path"])]
    offline = sum(not os.path.exists(m["file_Path"]) for m in media)
    pics = [m for m in media if m.get("metetype") == "photo"]
    shots = sum("screenshot" in Path(m["file_Path"]).name.lower() for m in pics)
    rec = has_recording(d)
    parts = []
    take = max(vids, key=lambda m: m.get("duration", 0)) if vids else None
    rest = sum(m.get("duration", 0) for m in vids if m is not take) / 1e6
    single = take and (len(vids) == 1 or take["duration"] / 1e6 > max(30, 2 * rest))
    if single:
        parts.append(f"{take['duration'] / 1e6:.0f} s take")
        if len(vids) > 1:
            parts.append(f"{len(vids) - 1} other clip{'s' if len(vids) > 2 else ''}")
    elif vids:
        total = sum(m.get("duration", 0) for m in vids) / 1e6
        parts.append(f"{len(vids)} clips ({total / 60:.0f} min)" if total >= 90 else f"{len(vids)} clips ({total:.0f} s)")
    else:
        parts.append("no video")
    if shots:
        parts.append(f"{shots} screenshot{'s' if shots > 1 else ''}")
    if len(pics) - shots:
        parts.append(f"{len(pics) - shots} photo{'s' if len(pics) - shots > 1 else ''}")
    parts.append("voiceover recorded" if rec else "no voiceover")
    tall = None
    if take:
        w, h = take.get("width") or 0, take.get("height") or 0
        tall = h > w if w and h else None
    guess = ("talking-head" if single else ("vo-vlog-tall" if rec or tall else "vo-vlog-wide")) if vids else "free-form"
    return {"line": ", ".join(parts), "guess": guess, "take": take["file_Path"] if single else None,
            "tall": tall, "recorded": rec, "videos": len(vids), "photos": len(pics), "offline": offline}


def project_info(name):
    st = state(name)
    j = jobs.latest_for(name)
    ed = jobs.edit_dir(name)
    script = (ed / "script.md").read_text(encoding="utf-8") if (ed / "script.md").exists() else ""
    g = groups().get(name) or {}
    return {"name": name, "state": st, "detect": detect(name), "script": script,
            "job": {"id": j["id"], "state": j["state"], "needs": j.get("needs")} if j else None,
            "ai_edit": g["copies"][0].name if g.get("copies") else None,
            "settings": settings(), "recipes": recipe_rows(), "motion": motion_info(name, script)}


def motion_info(name, script=""):
    """The animation choices for the panel: the styles with their cost per effort, the project's locked style,
    and the 3 styles that fit this video's words (the take's transcript when there is one, else the script)."""
    st = state(name)
    ed = jobs.edit_dir(name)
    text = motion.text_of(ed) if ed.exists() else ""
    return motion_choices((text + " " + (script or "")).strip()) | {"locked": st.get("motion_style"),
                                                                     "effort": st.get("motion_effort")}


def motion_choices(text=""):
    """The animation styles and efforts with no project yet (New from clips): suggestions from the notes, if any."""
    return {"styles": motion.styles_view(), "efforts": {k: {"name": v["name"], "model": v["model"], "rounds": v["rounds"],
                                                           "how": v["how"]} for k, v in motion.EFFORTS.items()},
            "default_style": motion.DEFAULT_STYLE, "default_effort": motion.DEFAULT_EFFORT,
            "locked": None, "effort": None, "suggest": motion.suggest(text) if text else []}


GATE_WORDS = {"lint": "code errors", "loads": "the page did not load", "words": "off its spoken word",
              "inside": "runs off the frame", "fills": "leaves the frame empty", "readable": "too small or fast to read",
              "render": "not rendered", "not blank": "blank frames", "moves": "does not move",
              "original": "too close to an earlier clip"}   # motion.py's checks, as the page says them


_IN_EDIT = {}   # (draft file, clip names) -> (mtime, the names the draft uses): the draft is read once per change


def clips_in_edit(copy_dir, names):
    """Which animation clips the AI edit's timeline uses (by their folder name in the media paths)."""
    f = Path(copy_dir) / "draft_content.json"
    try:
        m = f.stat().st_mtime
    except OSError:
        return set()
    key = (str(f), tuple(names))
    if key not in _IN_EDIT or _IN_EDIT[key][0] != m:
        t = f.read_text(encoding="utf-8", errors="ignore")
        _IN_EDIT[key] = (m, {n for n in names if n in t})
    return _IN_EDIT[key][1]


def motion_view(j, copy_dir=None):
    """Each animation clip of the job's edit: its line, state (building, passed, kept after a missed check, pop-up instead), whether the AI
    edit uses it, and its sheet."""
    ed = Path(j["edit"])
    out = []
    dirs = motion.clip_dirs(ed)
    used = clips_in_edit(copy_dir, [d.name for d in dirs]) if copy_dir else set()
    for d in dirs:
        beat, g = motion.load(d / "beat.json") or {}, motion.load(d / "gates.json") or {}
        cost = motion.load(d / "cost.json") or {}
        state_ = "passed" if g.get("pass") else ("failed" if g and g.get("round", 0) >= g.get("rounds", 1) else
                                                 "checking" if g else "building")
        r = g.get("render", "")
        if state_ == "failed" and r and Path(r).exists() and ((g.get("gates") or {}).get("not blank") or [True])[0]:
            state_ = "kept"   # missed a check but rendered: write places it as it is, not its pop-up
        out.append({"id": d.name, "line": beat.get("line", ""), "chosen": beat.get("chosen") or beat.get("idea", ""),
                    "start": beat.get("start"), "state": state_, "round": g.get("round", 0), "rounds": beat.get("rounds"),
                    "sheet": f"/clip/{j['id']}/{d.name}/sheet.png" if g.get("sheet") else None,
                    "minutes": cost.get("minutes"), "tokens": cost.get("tokens"), "in_edit": d.name in used,
                    "fails": [GATE_WORDS.get(k, k) for k, v in (g.get("gates") or {}).items() if not v[0]]})
    beats = motion.load(ed / "motion" / "beats.json") or {}
    sid = beats.get("style")
    name = motion.load(motion.STYLES / sid / "style.json", {}).get("name", sid) if sid else None
    return {"style": sid, "style_name": name, "effort": beats.get("effort"), "clips": out}


def start_job(body):
    name = body.get("project") or ""
    g = groups().get(name)
    if not g or not g["original"]:
        raise ValueError("That project is not in CapCut's drafts folder")
    cur = jobs.latest_for(name)
    if cur and cur["state"] in ("queued", "working") and runner.alive(cur):
        raise ValueError("Claude is already editing this project")
    recipe = body.get("recipe") or detect(name)["guess"]
    rs = recipe_rows()
    r = next((x for x in rs if x["id"] == recipe), None) or next(x for x in rs if x["id"] == "free-form")
    c = body.get("choices") or {}
    choices = {
        "media": c.get("media") or r["media"],
        "aspect": c.get("aspect") or r["aspect"],
        "voiceover": c.get("voiceover") if c.get("voiceover") in ("recorded", "after", "none") else r["voiceover"],
        "add": [a for a in (c.get("add") if isinstance(c.get("add"), list) else r["add"]) if a in ADDS],
        "go": bool(c.get("go", True)),
        "take": detect(name)["take"],
        "broll_from": [x for x in (["project media"] + ([settings()["broll_folder"]] if settings().get("broll_folder") else []))],
    }
    if "motion" in choices["add"]:
        # one animation style per project: the first edit sets it, later edits keep it unless the user changes it
        locked = state(name).get("motion_style")
        want = c.get("motion_style") or locked or r.get("motion_style") or motion.DEFAULT_STYLE
        if locked and want != locked and not body.get("change_style"):
            want = locked
        motion.get_style(want)   # an unknown style stops here
        choices["motion_style"] = want
        choices["effort"] = c.get("effort") if c.get("effort") in motion.EFFORTS else motion.DEFAULT_EFFORT
        choices["change_style"] = bool(locked and want != locked)
        jobs.set_project(name, motion_style=want, motion_effort=choices["effort"])
    cat = body.get("catalog") or ""
    if len(cat) > 2_000_000:
        raise ValueError("The clip catalog is over 2 MB: attach only the rows for this project's clips")
    if state(name).get("set_aside"):
        jobs.set_project(name, set_aside=False)
    j = jobs.create(name, recipe=r["id"], choices=choices, script=body.get("script") or "", notes=body.get("notes") or "",
                    catalog=cat, catalog_name=Path(str(body.get("catalog_name") or "")).name)
    if os.environ.get("CCA_NO_RUNNER") != "1":
        runner.spawn(j["id"])
    return j


def job_view(job_id):
    j = jobs.get(job_id)
    if not runner.alive(j):
        j = learn_settle(j)
    feed = chatfeed.read_feed(j["edit"], 400)
    try:
        smap = cut.script_map(j["edit"])
    except Exception:   # a half-written edit folder never breaks the page
        smap = []
    g = groups().get(j["project"]) or {}
    j = {**j, "needs_kind": (j.get("needs_kind") or jobs.needs_kind(j.get("needs"))) if j["state"] == "waiting" else None}
    return {"job": j, "feed": feed, "script": smap, "running": runner.alive(j),
            "ai_edit": g["copies"][0].name if g.get("copies") else None,
            "stages": settled(vo_stage({**{s: "todo" for s in STAGES}, **(state(j["project"]).get("stages") or {})}, j)),
            "learn": learn_view(j), "motion": motion_view(j, g["copies"][0] if g.get("copies") else None),
            "voiceover": voiceover_view(j, g["copies"][0] if g.get("copies") else None), "post": post_view(j),
            "picked": picked_view(j, g["copies"][0] if g.get("copies") else None),
            "queue": chatfeed.queue(j["edit"]), "undo_pending": undo.pending(j["edit"]),
            "stopping": (chatfeed.working(j["edit"]) or "") if runner.stop_asked(j, chatfeed.working(j["edit"])) else ""}


def picked_view(j, copy_dir=None):
    """A library pick's shortlist for the page (library-picks.json, no model): each clip's event folder, file name,
    why it was picked and whether the AI edit uses it. None for a job that didn't start from the library."""
    d = post.load(Path(j["edit"]) / "library-picks.json", None)
    if not isinstance(d, dict) or not d.get("picks"):
        return None
    names = [Path(x.get("path") or "").name for x in d["picks"]]
    used = clips_in_edit(copy_dir, names) if copy_dir else set()
    return {"looked_at": d.get("looked_at"), "events": [e.get("event") for e in d.get("events") or []],
            "picks": [{"event": Path(x.get("path") or "").parent.name, "file": n, "why": x.get("why") or "",
                       "used": n in used} for x, n in zip(d["picks"], names)]}


def queue_act(job_id, mid, act):
    """The page's queue buttons. cancel: a waiting message never reaches Claude. now: it goes into the task Claude
    is on. stop: the request Claude is on ends and is undone (the runner does it; with no runner, it is done here)."""
    j = jobs.get(job_id)
    ed = j["edit"]
    if act == "cancel":
        if not chatfeed.set_state(ed, mid, "cancelled", chatfeed.OPEN):
            raise ValueError("Claude already has that message")
        chatfeed.feed(ed, "tool", "Cancelled a message before Claude saw it")
    elif act == "now":
        if not chatfeed.set_state(ed, mid, "now", ("waiting",)):
            raise ValueError("That message is not waiting")
        if os.environ.get("CCA_NO_RUNNER") != "1":
            runner.spawn(job_id)
    elif act == "stop":
        if chatfeed.working(ed) != mid:
            raise ValueError("Claude is not on that message")
        runner.stop_path(j).write_text(json.dumps({"id": mid, "at": time.time()}), encoding="utf-8")
        if not runner.alive(j):   # nothing to end: undo here
            runner.stopped(job_id, mid)
    return job_view(job_id)


def undo_now(job_id):
    """Undo now: the stopped request's undo that waited for CapCut to close. Then the queue carries on."""
    j = jobs.get(job_id)
    r = undo.restore(j["edit"])
    if r.get("capcut_open"):
        raise ValueError("CapCut is still open. Close it fully, then click Undo now")
    chatfeed.feed(j["edit"], "claude", runner.undone_text(r))
    if jobs.get(job_id)["state"] == "waiting":   # it waited for CapCut to close: back to where the job was
        j = jobs.get(job_id)
        if j.get("done_once"):
            jobs.done(job_id)
        else:
            jobs.wait(job_id, "Reply to Claude")
    if chatfeed.waiting(j["edit"]) and os.environ.get("CCA_NO_RUNNER") != "1":
        runner.spawn(job_id)
    return job_view(job_id)


def vo_after(j):
    """A voiceover to record after the edit: asked for up front, or a script written since (the plan changed in the
    chat, as when a "recorded" voiceover turned out not to be in the project)."""
    return (j.get("choices") or {}).get("voiceover") == "after" or (Path(j["edit"]) / "vo" / "script.md").exists()


def vo_in(j):
    """How the voiceover got into the AI edit: "inserted" (Insert voiceover ran), "recording" (the edit was written
    again around one recording, as when it was done through the chat: capcut.json names the file), or "" (not in)."""
    e = Path(j["edit"])
    if (e / "capcut.before-vo.json").exists():
        return "inserted"
    v = (post.load(e / "capcut.json", {}) or {}).get("voiceover")
    return "recording" if isinstance(v, dict) and v.get("file") else ""


def vo_stage(stages, j):
    """The voiceover stage as it is: a job set to "recorded" or "none" was marked skipped when its edit finished, but
    a script written since means there is a voiceover to record and insert after all. A voiceover already in the
    edit (inserted, or a recording the edit was written around) makes it done. Before settled()."""
    if j and stages.get("voiceover") == "doing" and vo_in(j) == "recording":
        return {**stages, "voiceover": "done"}   # "doing" since the script was written; the recording went in by chat
    if not j or stages.get("voiceover") not in ("skipped", "todo"):
        return stages
    if stages.get("voiceover") == "skipped" and not (Path(j["edit"]) / "vo" / "script.md").exists():
        return stages
    if stages.get("voiceover") == "todo" and not vo_after(j):
        return stages
    return {**stages, "voiceover": "done" if vo_in(j) else "todo"}


def vo_takes(copy):
    """Recorded takes waiting in the AI edit's media: the audio files not on its timeline yet, which is what Insert
    voiceover places. 0 when the copy can't be read."""
    if not copy:
        return 0
    norm = lambda p: os.path.normcase(os.path.normpath(p or ""))
    try:
        mats = capcut.load(copy / "draft_content.json").get("materials") or {}
        used = {norm(m.get("path")) for k in ("audios", "videos") for m in mats.get(k, [])}
        return sum(1 for v in capcut.media_entries(copy) if v.get("metetype") not in ("video", "photo") and norm(v["file_Path"]) not in used)
    except (OSError, ValueError, AttributeError):
        return 0


def voiceover_view(j, copy=None):
    """The voiceover script (markdown, shown on the page), the side run writing it, and the takes waiting to go in."""
    f = Path(j["edit"]) / "vo" / "script.md"
    p = f.with_name("script.prev.md")
    vo = "after" if vo_after(j) else (j.get("choices") or {}).get("voiceover")
    text = f.read_text(encoding="utf-8") if f.exists() else ""
    ticks = post.load(f.with_name("checked.json"), []) or []
    return {"order": vo, "script": text, "checked": [t for t in ticks if isinstance(t, str) and t in text],
            "task": tasks.state(j, "voiceover"), "inserted": vo_in(j) == "inserted", "vo_in": vo_in(j),
            "stale": f.exists() and (Path(j["edit"]) / "capcut.json").exists()
                     and (Path(j["edit"]) / "capcut.json").stat().st_mtime > f.stat().st_mtime + 60,
            "takes": vo_takes(copy) if f.exists() else 0,
            "previous": p.exists() and p.read_text(encoding="utf-8") != text}


def post_state(j):
    """For Home: whether the post cards are written, and how many facts still wait for a check."""
    c = post.load(Path(j["edit"]) / "post" / "cards.json", {}) if j else {}
    c = c or {}
    return {"cards": any(c.get(k) for k in ("hooks", "youtube", "tiktok", "facebook")),
            "facts_open": sum(1 for f in c.get("facts") or [] if (f.get("status") != "ok" or FACT_FIX.search(f.get("note") or ""))
                              and not f.get("checked"))}


# a confirmed fact whose note still asks for a change counts as one to check (the page's factFix)
FACT_FIX = re.compile(r"\bsay ['\"‘“]|\bslightly (low|high|off)\b|\bshould be\b|\binstead of\b|\bconfirm the\b", re.I)


CARD_KEYS = {"hooks": ("hooks", "pick"), "youtube": ("youtube",), "tiktok": ("tiktok",), "facebook": ("facebook",)}


def post_view(j):
    """The saved post cards and the side runs writing them (all, one card, the fact check). previous: the cards
    a rewrite replaced, which Previous version can put back."""
    d = Path(j["edit"]) / "post"
    c = post.load(d / "cards.json", {}) or {}
    prev = post.load(d / "cards.prev.json", {}) or {}
    runs = {k: tasks.state(j, k) for k in ("post", "card", "facts")}
    return {"cards": c, "tasks": {k: v for k, v in runs.items() if v}, "busy": tasks.busy(j),
            "previous": [k for k in CARD_KEYS if prev.get(k) and prev.get(k) != c.get(k)]}


def keep_previous(j):
    """Before a rewrite: the cards as they are now, so the user can put any of them back (they may have pasted it)."""
    d = Path(j["edit"]) / "post"
    if (d / "cards.json").exists() and not tasks.busy(j):
        shutil.copyfile(d / "cards.json", d / "cards.prev.json")


def post_restore(job_id, card):
    """Previous version: swap one card with the version the last rewrite replaced (again swaps it back)."""
    j = jobs.get(job_id)
    if card not in CARD_KEYS:
        raise ValueError("Unknown card")
    d = Path(j["edit"]) / "post"
    c, prev = post.load(d / "cards.json", {}) or {}, post.load(d / "cards.prev.json", {}) or {}
    if not prev.get(card):
        raise ValueError("No earlier version of this card")
    for k in CARD_KEYS[card]:
        c[k], prev[k] = prev.get(k), c.get(k)
    post.save(d / "cards.json", {k: v for k, v in c.items() if v is not None})
    post.save(d / "cards.prev.json", {k: v for k, v in prev.items() if v is not None})
    return post_view(j)


INSERT_ASK = ("I recorded my voiceover takes and added them to the media panel of the AI-edit copy. Use the "
              "content-creator-assistant:voiceover-insert skill to put them on the timeline: the script is "
              "{edit}/vo/script.md, the copy is named in {edit}/copy.txt. Job {job}. Post each step with jobs.py step, "
              "and when you need me (hand edits that would be lost, CapCut open) use jobs.py wait.")


def voiceover_start(job_id, body=None):
    """Write the voiceover script. A script already there is kept as script.prev.md first, so Previous version can
    put it back (you may have recorded from it). body {"restore": true}: swap the two instead of writing."""
    j = jobs.get(job_id)
    if not j.get("done_once"):
        raise ValueError("The edit is not in CapCut yet")
    vo = Path(j["edit"]) / "vo"
    if (body or {}).get("restore"):
        cur, prev = vo / "script.md", vo / "script.prev.md"
        if not prev.exists():
            raise ValueError("No earlier version of the script")
        if tasks.busy(j):
            raise ValueError("Wait for the script being written to finish")
        a, b = cur.read_text(encoding="utf-8") if cur.exists() else "", prev.read_text(encoding="utf-8")
        cur.write_text(b, encoding="utf-8")
        prev.write_text(a, encoding="utf-8")
        return voiceover_view(j)
    if (vo / "script.md").exists() and not tasks.busy(j):
        shutil.copyfile(vo / "script.md", vo / "script.prev.md")
    jobs.set_project(j["project"], stages={"voiceover": "doing"}, needs_you=None)
    return tasks.spawn(job_id, "voiceover")


def insert_start(job_id):
    """Insert voiceover: a fresh session with the voiceover-insert skill (everything it needs is in the edit folder),
    not the edit's own long session."""
    j = jobs.get(job_id)
    if not (Path(j["edit"]) / "vo" / "script.md").exists():
        raise ValueError("Write the voiceover script first")
    if os.environ.get("CCA_NO_RUNNER") != "1":
        runner.fresh(job_id, "insert")
    return chat(job_id, INSERT_ASK.format(edit=Path(j["edit"]).as_posix(), job=job_id), show="Insert my voiceover")


def post_start(job_id, body):
    j = jobs.get(job_id)
    if not j.get("done_once"):
        raise ValueError("The edit is not in CapCut yet")
    if body.get("restore"):
        return post_restore(job_id, body["restore"])
    card = body.get("card")
    if card:
        if card not in tasks.CARD_NAMES:
            raise ValueError("Unknown card")
        keep_previous(j)
        return tasks.spawn(job_id, "card", card)
    keep_previous(j)
    jobs.set_project(j["project"], stages={"post": "doing"}, needs_you=None)
    return tasks.spawn(job_id, "post")


def fact_checked(job_id, n, done=True):
    """Tick a fact the check could not confirm (or flagged) once you have looked at it yourself; done=False unticks.
    The tick lives on the fact, so a new fact check starts the list fresh."""
    j = jobs.get(job_id)
    f = Path(j["edit"]) / "post" / "cards.json"
    c = post.load(f, {}) or {}
    facts = c.get("facts") or []
    if not isinstance(n, int) or not 0 <= n < len(facts):
        raise ValueError("No such fact")
    facts[n]["checked"] = bool(done)
    post.save(f, c)
    return post_view(j)


def vo_checked(job_id, text, done=True):
    """Tick a "Check before recording" note once you have looked; done=False unticks. A tick is kept by the note's
    own words, so a rewritten script (new notes) starts with none ticked."""
    j = jobs.get(job_id)
    f = Path(j["edit"]) / "vo" / "script.md"
    if not isinstance(text, str) or not text.strip() or not f.exists() or text not in f.read_text(encoding="utf-8"):
        raise ValueError("No such check in the script")
    c = f.with_name("checked.json")
    ticks = [t for t in (post.load(c, []) or []) if isinstance(t, str) and t != text]
    post.save(c, ticks + [text] if done else ticks)
    return voiceover_view(j)


def facts_start(job_id):
    j = jobs.get(job_id)
    if not (Path(j["edit"]) / "post" / "cards.json").exists():
        raise ValueError("Write the post cards first")
    return tasks.spawn(job_id, "facts")


def posted(job_id, undo=False):
    """Mark as posted: the bar's last stage is done, with or without captions written here. When there are cards,
    they are stamped too and become the user's voice for the next post. undo: not posted after all."""
    j = jobs.get(job_id)
    p = Path(j["edit"]) / "post" / "cards.json"
    c = post.load(p, {}) or {}
    if c:
        if undo:
            c.pop("posted", None)
        else:
            c["posted"] = round(time.time(), 2)
        post.save(p, c)
    jobs.set_project(j["project"], stages={"post": ("doing" if c else "todo") if undo else "done"}, needs_you=None)
    return post_view(j)


def learn_view(j):
    """What the last learn found, each change waiting for the user's pick: every video, some recipes, or skip."""
    p = recipes.proposals(j["edit"])
    return {"recipe": p.get("recipe") or j.get("recipe"), "from": p.get("from"),
            "recipes": [{"id": r["id"], "name": r["name"]} for r in recipes.all_recipes()],
            "items": [{**x, "label": recipes.label_of(x["key"], x.get("field"), x.get("old"), x.get("new"))}
                      if x.get("kind") == "style" else x for x in p["items"]],
            "open": sum(1 for x in p["items"] if not x.get("done")),
            "checked": jobs.project_state(j["project"]).get("learn_checked")}   # {"at", "found"}: the last Learn run


LEARN_ASK = ("I retouched the AI edit in CapCut. Learn from my changes: run capcut.py learn on the AI-edit copy "
             "(it writes proposals, not the style). For each new rule you see in what I changed, run "
             "recipes.py propose <edit folder> rule \"<rule>\" (a line marked as a tick proposal needs no rule; a rule "
             "that contradicts one of my rules, from recipes.py taste <recipe>, adds --replaces \"<that rule>\"). "
             "Do not save anything to the style or taste yourself: "
             "I pick where each change goes on the job page. Then tell me in plain words what you found and run "
             "jobs.py wait <job> \"Review what I learned\".")


LEARN_FOUND = ("I retouched the AI edit in CapCut. The app already ran capcut.py learn on the copy ({copy}): every "
               "setting I changed is a proposal in {edit}/learn.json, and it printed this:\n\n{out}\n\nDo not run "
               "learn again. For each new rule you see in what I changed (a `removed` or `added by hand` line, "
               "anything no setting covers), run recipes.py propose {edit} rule \"<rule in my words>\". A line marked "
               "as a tick proposal needs no rule. Read my rules once (the files recipes.py taste {recipe} lists): a new "
               "rule that contradicts one adds --replaces \"<that rule, word for word>\". Do not save "
               "anything to the style or taste yourself: I pick where each change goes on the job page. Then tell me "
               "in plain words what you found and run jobs.py wait {job} \"Review what I learned\".")


def run_learn(j):
    """capcut.py learn on the job's copy, no model: (exit code, what it printed, the copy's name) or None with no
    copy.txt."""
    cp = Path(j["edit"]) / "copy.txt"
    if not cp.exists():
        return None
    copy = cp.read_text(encoding="utf-8").strip()
    r = subprocess.run([sys.executable, str(ROOT / "skills" / "capcut" / "scripts" / "capcut.py"), "learn", copy,
                        j["edit"]], capture_output=True, text=True, encoding="utf-8", errors="replace",
                       env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    return r.returncode, (r.stdout + r.stderr).strip(), copy


def learn_start(job_id):
    """Learn from my changes. The comparison is a script: it runs here first. Nothing changed by hand: say so, no
    model at all. Something changed: a fresh, small session turns it into rule proposals for the user to place."""
    j = jobs.get(job_id)
    jobs.set_project(j["project"], stages={"learn": "doing", "retouch": "done"}, needs_you=None)
    ed = Path(j["edit"]).as_posix()
    got = None if runner.alive(j) else run_learn(j)
    if got and got[0] == 0:
        code, out, copy = got
        items = [x for x in recipes.proposals(j["edit"])["items"] if not x.get("done")]
        by_hand = any(ln.startswith(("removed", "added by hand")) for ln in out.splitlines())
        if not items and not by_hand:
            chatfeed.feed(j["edit"], "tool", f"Reading your changes in {copy}")
            chatfeed.feed(j["edit"], "claude", f"I compared **{copy}** with what I wrote and found nothing you "
                          "changed by hand, so there is nothing to learn: no rules proposed, and nothing saved to "
                          "your style or taste.")
            jobs.set_project(j["project"], stages={"learn": "done"}, needs_you=None,
                             learn_checked={"at": round(time.time(), 2), "found": 0})
            return jobs.get(job_id)
        jobs.set_project(j["project"], learn_checked={"at": round(time.time(), 2), "found": len(items) or None})
        if os.environ.get("CCA_NO_RUNNER") != "1":
            runner.fresh(job_id, "learn")
        return chat(job_id, LEARN_FOUND.format(copy=copy, edit=ed, out=out[-3000:], job=job_id,
                                               recipe=j.get("recipe") or "free-form"), show="Learn my changes")
    return chat(job_id, LEARN_ASK.format(edit=ed, job=job_id), show="Learn my changes")


def learn_settle(j):
    """A job waiting on "Review what I learned" with every change placed: the review is over, so the job is done
    again (not waiting on the user). Returns the job as it now is."""
    if j["state"] == "waiting" and "learned" in (j.get("needs") or "").lower() and recipes.open_count(j["edit"]) == 0:
        jobs.set_project(j["project"], stages={"learn": "done"}, needs_you=None)
        return jobs.done(j["id"])
    if j["state"] == "done" and (jobs.project_state(j["project"]).get("stages") or {}).get("learn") == "doing"             and recipes.open_count(j["edit"]) == 0:   # Learn's session ended with nothing left to place
        jobs.set_project(j["project"], stages={"learn": "done"})
    return j


def learn_decide(job_id, body):
    """The user's pick for one learned change: targets ["all"], recipe ids, or [] to skip."""
    j = jobs.get(job_id)
    it = recipes.decide(j["edit"], body.get("n"), list(body.get("targets") or []))
    if recipes.open_count(j["edit"]) == 0:
        jobs.set_project(j["project"], stages={"learn": "done"}, needs_you=None)
        learn_settle(jobs.get(job_id))
        learn_note(j)
    return {"item": it, "learn": learn_view(jobs.get(job_id))}


def learn_note(j):
    """The chat's last word on a Learn round once every change is decided, so the feed never ends on Claude's "pick
    where each one goes" after they were all placed. Counts this round only (decided since the last Learn run)."""
    since = (jobs.project_state(j["project"]).get("learn_checked") or {}).get("at") or 0
    floor = time.strftime("%Y-%m-%d %H:%M", time.localtime(since))
    got = [x for x in recipes.proposals(j["edit"])["items"] if x.get("done") and (x.get("at") or "") >= floor]
    if not got:
        return
    skipped = sum(1 for x in got if x.get("applied_to") == "skipped")
    placed = len(got) - skipped
    chatfeed.feed(j["edit"], "app", "Learn is settled: " + ", ".join(
        s for s in (f"{placed} change{'s' if placed != 1 else ''} placed" if placed else "",
                    f"{skipped} skipped" if skipped else "") if s) + ". Nothing else waits in Learn.")


def learn_undecide(job_id, body):
    """Take a placed or skipped Learn change back: it waits in Learn again."""
    j = jobs.get(job_id)
    it = recipes.undecide(j["edit"], body.get("n"))
    jobs.set_project(j["project"], stages={"learn": "todo"})
    return {"item": it, "learn": learn_view(jobs.get(job_id))}


def recipe_view(rid):
    """One recipe for the Recipes page: its detail, and the projects whose last edit used it."""
    d = recipes.detail(rid)
    d["projects"] = [p["name"] for p in project_list() if p.get("recipe") == rid]
    return d


def recipe_from_job(job_id, body):
    """Save this edit as a new recipe (no model): its recipe, its choices and every hand change found by Learn."""
    j = jobs.get(job_id)
    c = j.get("choices") or {}
    cp = Path(j["edit"]) / "copy.txt"
    made = recipes.from_edit(j["edit"], body.get("name"), base=j.get("recipe"),
                             settings={k: c.get(k) for k in ("aspect", "media", "voiceover", "add", "motion_style")},
                             learned_from=cp.read_text(encoding="utf-8").strip() if cp.exists() else j["project"])
    n = lambda k, w: f"{k} {w}" + ("" if k == 1 else "s")
    chatfeed.feed(j["edit"], "app", f"Saved this edit as the recipe {made['name']} ({n(made['looks'], 'look change')}, "
                  f"{n(made['rules'], 'rule')} from your hand edits).")
    return {"recipe": made, "recipes": recipe_rows()}


IMG_TYPES = {"image/png": ".png", "image/jpeg": ".jpg", "image/webp": ".webp", "image/gif": ".gif"}


def save_chat_images(j, images):
    """Pasted or attached images (data: URLs) into <edit>/job/images/: their file names. At most 8, 15 MB each."""
    if len(images) > 8:
        raise ValueError("Attach 8 images at most")
    d = Path(j["edit"]) / "job" / "images"
    names = []
    for k, u in enumerate(images):
        m = re.match(r"^data:(image/[\w+.-]+);base64,(.+)$", str(u), re.S)
        if not m or m.group(1) not in IMG_TYPES:
            raise ValueError("Only PNG, JPG, WebP or GIF images")
        raw = base64.b64decode(m.group(2))
        if len(raw) > 15 << 20:
            raise ValueError("An image is over 15 MB")
        d.mkdir(parents=True, exist_ok=True)
        n = f"{time.strftime('%Y%m%d-%H%M%S')}-{os.urandom(3).hex()}-{k + 1}{IMG_TYPES[m.group(1)]}"
        (d / n).write_bytes(raw)
        names.append(n)
    return names


def chat(job_id, text, images=(), show=None):
    """A chat message joins the queue. Claude idle: it starts on it now. Claude busy: it waits its turn.
    show: the short label the page shows for a message the app wrote for the user."""
    j = jobs.get(job_id)
    if not chatfeed.say_user(j["edit"], text, save_chat_images(j, list(images or [])), show=show):
        raise ValueError("Type a message first")
    if runner.alive(j) or undo.pending(j["edit"]):
        return jobs.get(job_id)
    jobs.reopen(job_id)
    if os.environ.get("CCA_NO_RUNNER") != "1":
        runner.spawn(job_id)
    return jobs.get(job_id)


def retouched(name, undo=False):
    """I'm done retouching: the Retouch stage is done. Learn is optional (the user's call), so nothing waits on it.
    undo: ticked by mistake, Retouch is back to the user's turn."""
    if undo:
        jobs.set_project(name, stages={"retouch": "doing"})
    else:
        jobs.set_project(name, stages={"retouch": "done", "edit": "done"}, needs_you=None)
    return state(name)


def set_aside(name, undo=False):
    """Set aside: a project the user won't finish leaves Home's counts and waits under its own chip. undo: back."""
    jobs.set_project(name, set_aside=not undo)
    return state(name)


_libinfo = {}


def library_view():
    """The video library for the page: its CSV, rows, files on disk and events, or why it can't be read.
    Counted at most once a minute (Home asks every 5 s; the files on disk are looked up one by one)."""
    f = settings().get("library_csv") or ""
    if not f:
        return None
    if _libinfo.get("f") == f and time.time() - _libinfo.get("at", 0) < 60:
        return _libinfo["v"]
    try:
        v = {"csv": f, "name": Path(f).name} | library.info(f)
    except (OSError, ValueError) as e:
        v = {"csv": f, "name": Path(f).name, "error": str(e)}
    _libinfo.update(f=f, at=time.time(), v=v)
    return v


def settings_view():
    """Settings for the page: the clips folder in use, and whether it is the default (none chosen); the video library."""
    s = settings()
    return s | {"clips_folder": str(clips_folder()), "clips_default": not s.get("clips_folder"), "library": library_view()}


def save_settings(body):
    s = settings()
    if "broll_folder" in body:
        f = (body.get("broll_folder") or "").strip().strip('"')
        if f and not Path(f).is_dir():
            raise ValueError(f"No folder at {f}. Check the path, or choose it with Browse.")
        s["broll_folder"] = f
    if "clips_folder" in body:
        f = (body.get("clips_folder") or "").strip().strip('"')
        if f and not Path(f).parent.is_dir():
            raise ValueError(f"{Path(f).parent} doesn't exist, so {f} can't be made there. Check the path, or choose it with Browse.")
        s["clips_folder"] = f
    if "library_csv" in body:   # the clip master list New from clips picks from: a CSV, or a folder holding one
        f = (body.get("library_csv") or "").strip().strip('"')
        if f:
            found = library.find_csv(f)
            if not found:
                raise ValueError(f"No clip list at {f}. Choose the library's CSV (one row per clip, with its folder and file name)."
                                 if not Path(f).is_dir() else f"{f} has no single CSV named master list, library or catalog. Choose the CSV itself.")
            library.load(found)   # a CSV without file names stops here, with what is missing
            f = str(found)
        s["library_csv"] = f
        _libinfo.clear()
    home().mkdir(parents=True, exist_ok=True)
    (home() / "settings.json").write_text(json.dumps(s, indent=1), encoding="utf-8")
    return settings_view()


def known_folder(which):
    """One of the folders Settings shows (and only those: the page can't open any path it likes)."""
    lib = settings().get("library_csv") or ""
    f = {"drafts": str(capcut.drafts_root()), "broll": settings().get("broll_folder") or "", "clips": str(clips_folder()),
         "library": str(Path(lib).parent) if lib else ""}.get(which)
    if not f:
        raise ValueError("No such folder")
    return Path(f)


def open_folder(which):
    """Show the folder in File Explorer. The clips folder is made first when it isn't there yet."""
    f = known_folder(which)
    if which == "clips":
        f.mkdir(parents=True, exist_ok=True)
    if not f.is_dir():
        raise ValueError(f"No folder at {f}")
    if os.environ.get("CCA_DEMO"):
        return {"opened": str(f)}
    if sys.platform == "win32":
        os.startfile(str(f))
    else:
        subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", str(f)])
    return {"opened": str(f)}


PICK = """import sys, tkinter as tk
from tkinter import filedialog
r = tk.Tk(); r.withdraw(); r.attributes("-topmost", True)
if sys.argv[3] == "csv":
    print(filedialog.askopenfilename(parent=r, initialdir=sys.argv[1] or None, title=sys.argv[2], filetypes=[("Clip list", "*.csv")]) or "")
else:
    print(filedialog.askdirectory(parent=r, initialdir=sys.argv[1] or None, title=sys.argv[2], mustexist=True) or "")"""


def pick_folder(start="", title="Choose a folder", csv_file=False):
    """The system's folder picker (or a CSV file picker), in front of the browser. "" when cancelled."""
    if os.environ.get("CCA_DEMO"):
        return {"path": ""}
    if start and Path(start).is_file():
        start = str(Path(start).parent)
    start = start if start and Path(start).is_dir() else str(Path.home())
    r = subprocess.run([sys.executable, "-c", PICK, start, title, "csv" if csv_file else "dir"], capture_output=True, text=True, timeout=600)
    return {"path": str(Path(r.stdout.strip())) if r.stdout.strip() else ""}


# ---------------------------------------------------------------- New from clips

def clips_folder():
    """Where dropped clips are kept (CapCut reads them from here for good): Settings, else Videos."""
    f = settings().get("clips_folder") or os.environ.get("CCA_CLIPS")
    return Path(f) if f else Path.home() / "Videos" / "Content Creator Assistant"


def upload(name, fname, stream, size, handle=None):
    """One dropped file into <clips folder>/<project name>/ (or, with a creator's handle, into that creator's run
    folder). The same file again (same name and size) is kept, not copied twice; another file with that name gets
    a number."""
    folder = newproject.clean_name(name) if not handle else creator.clean_handle(handle)
    raw = Path(fname or "").name   # a long name is shortened, never its extension (a camera's 100-letter .MOV name)
    ext = Path(raw).suffix if re.fullmatch(r"\.[A-Za-z0-9]{1,5}", Path(raw).suffix) else ""
    fname = (newproject.clean_name(Path(raw).stem if ext else raw) + ext) if raw else ""
    if not folder or not fname:
        raise ValueError("A name and a file name are needed")
    allowed = creator.VIDEO_EXT if handle else newproject.VIDEO_EXT + newproject.IMAGE_EXT
    if Path(fname).suffix.lower() not in allowed:
        raise ValueError(f"{fname} is not a {'video' if handle else 'video or photo'}")
    d = creator.folder(creator.id_of(folder)) / "videos" if handle else clips_folder() / folder
    d.mkdir(parents=True, exist_ok=True)
    out, n = d / fname, 2
    while out.exists() and out.stat().st_size != size:
        out, n = d / f"{Path(fname).stem} ({n}){Path(fname).suffix}", n + 1
    if out.exists():   # already here: read the bytes off the wire and keep the file
        for i in range(0, size, 1 << 20):
            stream.read(min(1 << 20, size - i))
        return {"path": str(out), "kept": True}
    part = out.with_name(out.name + ".part")
    left = size
    with open(part, "wb") as f:
        while left > 0:
            chunk = stream.read(min(1 << 20, left))
            if not chunk:
                break
            f.write(chunk)
            left -= len(chunk)
    if left:
        part.unlink(missing_ok=True)
        raise ValueError(f"{fname} did not arrive whole")
    os.replace(part, out)
    return {"path": str(out)}


def folder_catalog(folder):
    """A clip catalog in a clips folder: clip_catalog.csv, else the one .csv with "catalog" in its name."""
    if not folder.is_dir():
        return None
    if (folder / "clip_catalog.csv").is_file():
        return folder / "clip_catalog.csv"
    hits = [p for p in folder.glob("*.csv") if "catalog" in p.name.lower()]
    return hits[0] if len(hits) == 1 else None


def new_from_clips(body):
    """Make the CapCut project from the dropped files (and/or a folder), then start the usual edit job on it."""
    if capcut.capcut_running():
        return {"capcut_open": True}
    name = newproject.clean_name(body.get("name"))
    if not name:
        raise ValueError("Give the project a name")
    if body.get("library"):
        return new_from_library(body, name)
    paths = [p for p in (body.get("paths") or []) if p] + ([body["folder"]] if body.get("folder") else [])
    if body.get("folder") and not Path(str(body["folder"]).strip().strip('"')).is_dir():
        raise ValueError(f"No folder at {body['folder']}")
    files = newproject.gather(paths)
    if not files:
        raise ValueError("No videos or photos to put in the project")
    rs = recipe_rows()
    r = next((x for x in rs if x["id"] == body.get("recipe")), None) or next(x for x in rs if x["id"] == "free-form")
    c = dict(body.get("choices") or {})
    aspect = c.get("aspect") if c.get("aspect") in ("9:16", "16:9") else r["aspect"]
    try:
        made = newproject.new_project(name, files, aspect=aspect)
    except SystemExit as e:
        raise ValueError(str(e).replace("ERROR: ", ""))
    c["aspect"] = aspect
    cat, cat_name = body.get("catalog") or "", body.get("catalog_name") or ""
    if not cat and body.get("folder"):   # a library folder often has its clip_catalog.csv beside the clips
        found = folder_catalog(Path(str(body["folder"]).strip().strip('"')))
        if found:
            cat, cat_name = found.read_text(encoding="utf-8-sig", errors="replace"), found.name
    j = start_job({"project": made, "recipe": r["id"], "choices": c, "script": body.get("script") or "",
                   "notes": body.get("notes") or "", "catalog": cat, "catalog_name": cat_name})
    return {"project": made, "job": j}


def new_from_library(body, name):
    """Pick from my video library: Sonnet reads the master list's text (never the videos) and shortlists the clips the
    notes and script call for; the project is made from those files where they are, nothing copied; the job's clip
    catalog is the picked rows with why each one was picked, and its chat says what was picked from where."""
    lib = settings().get("library_csv") or ""
    if not lib or not Path(lib).is_file():
        raise ValueError("Set your Video library in Settings first: the CSV that lists your clips")
    notes, script = body.get("notes") or "", body.get("script") or ""
    if not (notes.strip() or script.strip()):
        raise ValueError("Say in the notes what the video is about, so Claude knows which clips to pick")
    rs = recipe_rows()
    r = next((x for x in rs if x["id"] == body.get("recipe")), None) or next(x for x in rs if x["id"] == "free-form")
    c = dict(body.get("choices") or {})
    aspect = c.get("aspect") if c.get("aspect") in ("9:16", "16:9") else r["aspect"]
    log = home() / "library" / f"{newproject.clean_name(name)}.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    try:
        sl = library.pick(lib, notes=notes, script=script, aspect=aspect, log=log)
    except RuntimeError as e:
        raise ValueError(str(e))
    if capcut.capcut_running():   # opened while Sonnet read: ask, and the picks are made again on carry on
        return {"capcut_open": True}
    try:
        made = newproject.new_project(name, [x["path"] for x in sl["picks"]], aspect=aspect)
    except SystemExit as e:
        raise ValueError(str(e).replace("ERROR: ", ""))
    c["aspect"] = aspect
    c["media"] = "all"   # picked clips, no one take: "Every video in the project"
    j = start_job({"project": made, "recipe": r["id"], "choices": c, "script": script, "notes": notes,
                   "catalog": library.picks_csv(sl["picks"]), "catalog_name": f"{Path(lib).stem} (picked {len(sl['picks'])})"})
    (Path(j["edit"]) / "library-picks.json").write_text(json.dumps(
        {"library": lib, "events": sl["events"], "target": sl["target"], "looked_at": sl["looked_at"],
         "picks": [{"id": x["id"], "path": x["path"], "why": x["why"]} for x in sl["picks"]]}, indent=1, ensure_ascii=False), encoding="utf-8")
    chatfeed.feed(j["edit"], "claude", library.summary(sl, library.event_key(sl["picks"])))
    return {"project": made, "job": j, "picked": len(sl["picks"])}


# ---------------------------------------------------------------- New recipe from @creator

def creator_runs():
    """Creator runs still going or failed, and the ones that finished in the last hour, for the Recipes page."""
    return [{k: r.get(k) for k in ("id", "handle", "state", "note", "error", "recipe", "base")} | {"videos": len(r.get("files", []))}
            for r in creator.runs() if not r.get("dismissed") and (r.get("state") != "done" or time.time() - (r.get("ended") or 0) < 3600)]


def creator_start(body):
    paths = [p for p in (body.get("paths") or []) if p] + ([body["folder"]] if body.get("folder") else [])
    if body.get("folder") and not Path(str(body["folder"]).strip().strip('"')).is_dir():
        raise ValueError(f"No folder at {body['folder']}")
    links = [x for x in re.split(r"\s+", body.get("links") or "") if x] if isinstance(body.get("links"), str) else (body.get("links") or [])
    return creator.start(body.get("handle"), body.get("base") or "talking-head", paths, links=links)


# ---------------------------------------------------------------- HTTP

class Counted:
    """A request body that counts what was read, so a refused upload can read the rest before answering."""
    def __init__(self, f):
        self.f, self.got = f, 0

    def read(self, k):
        b = self.f.read(k)
        self.got += len(b)
        return b

    def drain(self, size):
        while self.got < size and self.read(min(1 << 20, size - self.got)):
            pass


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, code, body, ctype, cache="no-store"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", cache)
        self.end_headers()
        self.wfile.write(body)

    def js(self, data, code=200):
        return self.send(code, json.dumps(data, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def do_GET(self):
        path = unquote(urlparse(self.path).path)
        try:
            if path in ("/", "/index.html"):
                return self.send(200, (WEB / "index.html").read_bytes(), "text/html; charset=utf-8")
            if path == "/api/overview":
                return self.js(overview())
            if path == "/api/settings":
                return self.js(settings_view())
            if path == "/api/motion":
                return self.js(motion_choices((parse_qs(urlparse(self.path).query).get("text") or [""])[0][:4000]))
            if path == "/api/capcut-open":
                return self.js({"open": capcut.capcut_running()})
            if path.startswith("/api/project/"):
                return self.js(project_info(path[len("/api/project/"):]))
            if path.startswith("/api/job/"):
                return self.js(job_view(path[len("/api/job/"):]))
            m = re.match(r"^/api/recipe/([\w-]+)$", path)
            if m:
                return self.js(recipe_view(m.group(1)))
            m = re.match(r"^/clip/([^/]+)/([\w-]+)/sheet\.png$", path)
            if m:   # an animation clip's contact sheet, from the job's own edit folder only
                f = Path(jobs.get(m.group(1))["edit"]) / "motion" / m.group(2) / "renders" / "sheet.png"
                if f.exists():
                    return self.send(200, f.read_bytes(), "image/png", "max-age=5")
                return self.send(404, b"", "text/plain")
            m = re.match(r"^/chatimg/([^/]+)/([\w-]+\.(png|jpg|webp|gif))$", path)
            if m:   # an image the user put in the job's chat
                f = Path(jobs.get(m.group(1))["edit"]) / "job" / "images" / m.group(2)
                if f.exists():
                    ct = {"jpg": "image/jpeg"}.get(m.group(3), "image/" + m.group(3))
                    return self.send(200, f.read_bytes(), ct, "max-age=3600")
                return self.send(404, b"", "text/plain")
            m = re.match(r"^/motion-style/([\w-]+)/examples/([\w.-]+\.png)$", path)
            if m:   # a style's example still for the picker
                f = motion.STYLES / m.group(1) / "examples" / m.group(2)
                if f.exists():
                    return self.send(200, f.read_bytes(), "image/png", "max-age=300")
                return self.send(404, b"", "text/plain")
            if path.startswith("/thumb/"):
                p = thumb_path(path[len("/thumb/"):])
                if p:
                    return self.send(200, p.read_bytes(), "image/jpeg", "max-age=300")
                return self.send(404, b"", "text/plain")
        except SystemExit as e:   # jobs.get on an unknown id
            return self.js({"error": str(e)}, 404)
        self.send(404, b"not found", "text/plain")

    def do_POST(self):
        path = unquote(urlparse(self.path).path)
        if self.headers.get("Origin") and not re.match(r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$", self.headers["Origin"]):
            return self.js({"error": "not from this page"}, 403)   # another site cannot start jobs here
        try:
            n = int(self.headers.get("Content-Length") or 0)
            if path == "/api/upload":   # raw bytes, not JSON
                q = parse_qs(urlparse(self.path).query)
                body = Counted(self.rfile)
                try:
                    return self.js(upload((q.get("project") or [""])[0], (q.get("file") or [""])[0], body, n,
                                          handle=(q.get("creator") or [None])[0]))
                except ValueError:   # read the rest first: an answer while the browser still sends the file reads
                    body.drain(n)    # there as "Failed to fetch", not the reason
                    raise
            body = json.loads(self.rfile.read(n).decode("utf-8") or "{}") if n else {}
            if path == "/api/jobs":
                return self.js(start_job(body))
            if path == "/api/settings":
                return self.js(save_settings(body))
            if path == "/api/open-folder":
                return self.js(open_folder(body.get("which")))
            if path == "/api/pick-folder":
                return self.js(pick_folder(body.get("start") or "", body.get("title") or "Choose a folder", bool(body.get("csv"))))
            if path == "/api/new":
                return self.js(new_from_clips(body))
            if path == "/api/creator":
                return self.js(creator_start(body))
            m = re.match(r"^/api/creator/([\w.@-]+)/dismiss$", path)
            if m:
                creator._set(m.group(1), dismissed=True)
                return self.js({"ok": True})
            m = re.match(r"^/api/recipe/([\w-]+)(?:/(delete|duplicate|unlook|unrule|revert))?$", path)
            if m:
                rid, act = m.groups()
                if act in ("unlook", "unrule", "revert"):
                    {"unlook": lambda: recipes.remove_look(rid, body.get("key"), body.get("field")),
                     "unrule": lambda: recipes.remove_rule(rid, body.get("rule") or ""),
                     "revert": lambda: recipes.revert(rid, body.get("i", -1))}[act]()
                    return self.js(recipe_view(rid))
                if act == "delete":
                    return self.js(recipes.delete(rid, body.get("confirm")))
                if act == "duplicate":
                    return self.js(recipes.duplicate(rid, body.get("name")))
                recipes.update(rid, body)
                return self.js(recipe_view(rid))
            m = re.match(r"^/api/job/([^/]+)/(chat|done)$", path)
            if m:
                return self.js(chat(m.group(1), body.get("text", ""), body.get("images")) if m.group(2) == "chat"
                               else jobs.mark_done(m.group(1)))
            m = re.match(r"^/api/job/([^/]+)/queue/([\w-]+)/(cancel|now|stop)$", path)
            if m:
                return self.js(queue_act(*m.groups()))
            if re.match(r"^/api/job/[^/]+/undo$", path):
                return self.js(undo_now(path.split("/")[3]))
            m = re.match(r"^/api/job/([^/]+)/recipe$", path)
            if m:
                return self.js(recipe_from_job(m.group(1), body))
            m = re.match(r"^/api/job/([^/]+)/checked$", path)
            if m:
                return self.js(jobs.checked(m.group(1), body.get("n"), body.get("done", True)))
            m = re.match(r"^/api/job/([^/]+)/vocheck$", path)
            if m:
                return self.js(vo_checked(m.group(1), body.get("text"), body.get("done", True)))
            m = re.match(r"^/api/job/([^/]+)/fact$", path)
            if m:
                return self.js(fact_checked(m.group(1), body.get("n"), body.get("done", True)))
            m = re.match(r"^/api/job/([^/]+)/learn(/start|/undo)?$", path)
            if m:
                return self.js(learn_start(m.group(1)) if m.group(2) == "/start" else
                               learn_undecide(m.group(1), body) if m.group(2) else learn_decide(m.group(1), body))
            m = re.match(r"^/api/job/([^/]+)/(voiceover|insert|post|facts|posted)$", path)
            if m:
                jid, act = m.groups()
                return self.js({"voiceover": lambda: voiceover_start(jid, body), "insert": lambda: insert_start(jid),
                                "post": lambda: post_start(jid, body), "facts": lambda: facts_start(jid),
                                "posted": lambda: posted(jid, bool(body.get("undo")))}[act]())
            m = re.match(r"^/api/project/(.+)/aside$", path)
            if m:
                return self.js(set_aside(m.group(1), bool(body.get("undo"))))
            m = re.match(r"^/api/project/(.+)/retouched$", path)
            if m:
                return self.js(retouched(m.group(1), bool(body.get("undo"))))
        except ValueError as e:
            return self.js({"error": str(e)}, 400)
        except SystemExit as e:
            return self.js({"error": str(e)}, 404)
        self.js({"error": "not found"}, 404)


def serve(port):
    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"Content Creator Assistant {VERSION} on http://localhost:{port}", flush=True)
    srv.serve_forever()


def demo():
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        os.environ["CAPCUT_DRAFTS"], os.environ["CCA_HOME"] = str(t / "drafts"), str(t / "home")
        os.environ["CCA_NO_RUNNER"] = "1"
        for n in ("Trip", "Trip - AI edit", "Trip - AI edit 2", "Talk", "Gone - AI edit 3"):
            (t / "drafts" / n).mkdir(parents=True)
            capcut.save(t / "drafts" / n / "draft_content.json", {"tracks": [], "materials": {"audios": []}})
            (t / "drafts" / n / "draft_cover.jpg").write_bytes(b"jpg-" + n.encode())
        take = t / "talk.mov"
        take.write_bytes(b"x")
        capcut.save(t / "drafts" / "Talk" / "draft_meta_info.json", {"draft_materials": [{"type": 0, "value": [
            {"file_Path": take.as_posix(), "metetype": "video", "duration": 82_000_000, "width": 1080, "height": 1920},
            {"file_Path": "C:/x/Screenshot 1.png", "metetype": "photo", "duration": 5_000_000}]}]})
        rows = {r["name"]: r for r in project_list()}
        assert sorted(rows) == ["Gone", "Talk", "Trip"], rows
        assert rows["Trip"]["ai_edit"] and rows["Trip"]["stages"]["edit"] == "done" and rows["Trip"]["edited"]
        assert not rows["Talk"]["edited"] and rows["Talk"]["stages"]["edit"] == "todo"
        assert rows["Gone"]["original_missing"] and rows["Talk"]["bare"] and not rows["Gone"]["bare"]
        assert rows["Talk"]["media"] == 2 and rows["Talk"]["offline"] == 1 and rows["Talk"]["usable"] == 1   # the screenshot is not on disk
        assert thumb_path("Trip").read_bytes().startswith(b"jpg-Trip - AI edit")   # blank original: the copy's cover
        dt = detect("Talk")
        assert dt["line"] == "82 s take, 1 screenshot, no voiceover" and dt["guess"] == "talking-head", dt
        # Edit in CapCut: a job, the stage bar, the live strip; then Claude waits, then finishes, then a follow-up
        j = start_job({"project": "Talk", "choices": {"go": True}, "script": "Una.\nPangalawa.", "notes": "short"})
        assert j["recipe"] == "talking-head" and j["choices"]["add"] == ["cut", "popups", "broll", "motion", "music"]
        mc = motion_choices("three steps to file your taxes")
        assert mc["styles"] and mc["locked"] is None and mc["suggest"], mc["suggest"]
        assert j["choices"]["take"] == take.as_posix()
        # animations: the first edit sets the project's style; a later edit keeps it unless the user changes it
        assert j["choices"]["motion_style"] == motion.DEFAULT_STYLE and j["choices"]["effort"] == "balanced"
        mi = project_info("Talk")["motion"]
        assert mi["locked"] == motion.DEFAULT_STYLE and mi["styles"] and set(mi["efforts"]) == {"fast", "balanced", "strong"}
        assert mi["suggest"] and mi["suggest"][0]["id"], mi["suggest"]
        assert job_view(j["id"])["motion"]["clips"] == []
        ov = overview()
        assert ov["live"]["project"] == "Talk" and ov["live"]["step"] == "Starting"
        assert next(r for r in ov["projects"] if r["name"] == "Talk")["stages"]["edit"] == "doing"
        jobs.step(j["id"], "Transcribing the take")
        jobs.wait(j["id"], "Close CapCut")
        ov = overview()
        assert ov["live"] is None and ov["needs_you"] == [{"project": "Talk", "action": "Close CapCut", "job": j["id"]}]
        v = chat(j["id"], "CapCut is closed")
        assert v["state"] == "working" and job_view(j["id"])["feed"][-1]["text"] == "CapCut is closed"
        jobs.done(j["id"])
        jv = job_view(j["id"])
        assert jv["job"]["state"] == "done" and jv["stages"]["retouch"] == "doing"
        assert [r["text"] for r in jv["script"]] == ["Una.", "Pangalawa."]
        chat(j["id"], "make the hook shorter")
        assert jobs.get(j["id"])["steps"][-1]["text"] == "Working on your message"
        jobs.done(j["id"])
        retouched("Talk")
        ov = overview()
        assert not ov["needs_you"], "Learn is optional: nothing needs the user"
        assert settled({"edit": "done", "voiceover": "todo", "learn": "todo", "post": "done"}) ==             {"edit": "done", "voiceover": "skipped", "learn": "todo", "post": "done"}, "posted: open steps were skipped"
        set_aside("Talk")   # won't finish it: out of the counts; Bring back undoes it
        assert next(r for r in overview()["projects"] if r["name"] == "Talk")["set_aside"]
        set_aside("Talk", undo=True)
        assert not next(r for r in overview()["projects"] if r["name"] == "Talk")["set_aside"]
        assert next(r for r in ov["projects"] if r["name"] == "Talk")["stages"]["retouch"] == "done"
        retouched("Talk", undo=True)   # ticked by mistake: back to the user's turn, and ticked again
        assert next(r for r in overview()["projects"] if r["name"] == "Talk")["stages"]["retouch"] == "doing"
        retouched("Talk")
        try:
            start_job({"project": "Gone"})
            raise AssertionError("a job on a project with no original")
        except ValueError:
            pass
        # Learn: the proposals Claude leaves wait on the job page; the user sends each to every video, some recipes, or skips
        jt = next(x for x in jobs.all_jobs() if x["project"] == "Talk")
        recipes.seed()
        recipes.propose_style(jt["edit"], "talking-head", "Talk - AI edit", {"popup_tall": {"size": 9}}, {"popup_tall": {"size": 12}})
        recipes.propose_rule(jt["edit"], "No pop-up in the first 2 seconds")
        lv = job_view(jt["id"])["learn"]
        assert lv["open"] == 2 and lv["items"][0]["suggest"] == ["talking-head"] and len(lv["recipes"]) == 4, lv
        learn_decide(jt["id"], {"n": 1, "targets": ["talking-head", "vo-vlog-tall"]})
        assert recipes.style("vo-vlog-tall")["popup_tall"]["size"] == 12 and "popup_tall" not in recipes.style("vo-vlog-wide")
        jobs.wait(jt["id"], "Review what I learned")
        r = learn_decide(jt["id"], {"n": 2, "targets": ["all"]})
        assert r["learn"]["open"] == 0 and state("Talk")["stages"]["learn"] == "done"
        assert jobs.get(jt["id"])["state"] == "done", "every change placed: the job no longer waits on the user"
        note = chatfeed.read_feed(jt["edit"], 400)[-1]
        assert note["kind"] == "app" and note["text"] == "Learn is settled: 2 changes placed. Nothing else waits in Learn.", note
        assert "No pop-up in the first 2 seconds" in (Path(os.environ["CCA_HOME"]) / "taste.md").read_text(encoding="utf-8")
        try:
            learn_decide(jt["id"], {"n": 2, "targets": []})
            raise AssertionError("a change is decided once")
        except ValueError:
            pass
        assert "Review what I learned" in LEARN_ASK.format(edit="x", job="y")
        # Save as new recipe: the edit's recipe, its choices, and its hand changes (not the skipped ones)
        recipes.propose_rule(jt["edit"], "Skip me")
        learn_decide(jt["id"], {"n": 3, "targets": []})
        made = recipe_from_job(jt["id"], {"name": "Talk style"})["recipe"]
        assert made["id"] == "talk-style" and made["overrides"]["popup_tall"]["size"] == 12, made
        own = (Path(os.environ["CCA_HOME"]) / "recipes" / "talk-style.taste.md").read_text(encoding="utf-8")
        assert "No pop-up in the first 2 seconds" in own and "Skip me" not in own, own
        try:
            recipe_from_job(jt["id"], {"name": "Talk style"})
            raise AssertionError("a name is used once")
        except ValueError:
            pass
        # The Recipes page: detail, rename + describe, copy, delete only with the name typed, never a built-in
        v = recipe_view("talk-style")
        assert v["kind"] == "edit" and any("Pop-up (9:16) font size" in x["label"] for x in v["looks"]) and v["rules"], v
        recipes.update("talk-style", {"name": "Talk 2", "description": "For quick takes", "aspect": "16:9"})
        assert recipes.get("talk-style")["name"] == "Talk 2" and recipes.get("talk-style")["aspect"] == "16:9"
        cp = recipes.duplicate("talk-style", "Talk copy")
        assert cp["rules"] == recipe_view("talk-style")["rules"] and cp["name"] == "Talk copy"
        for rid, conf in (("talk-style", "Talk style"), ("free-form", "Free-form")):
            try:
                recipes.delete(rid, conf)
                raise AssertionError("wrong name or a built-in: not deleted")
            except ValueError:
                pass
        recipes.delete("talk-style", "Talk 2")
        assert not recipes.get("talk-style") and any((Path(os.environ["CCA_HOME"]) / "recipes" / "deleted").iterdir())
        # Learn with nothing changed by hand: the script says so and no Claude runs at all
        global run_learn
        real_run_learn = run_learn
        try:
            jobs.set_project("Talk", stages={"learn": "todo"})
            run_learn = lambda j: (0, "found font: Inter-SB\nno style changes: the edit matches its recipe", "Talk - AI edit")
            n_feed = len(chatfeed.read_feed(jt["edit"], 400))
            learn_start(jt["id"])
            last = chatfeed.read_feed(jt["edit"], 400)[n_feed:]
            assert state("Talk")["stages"]["learn"] == "done" and "nothing to learn" in last[-1]["text"], last
            assert learn_view(jobs.get(jt["id"]))["checked"]["found"] == 0, "the page can say: checked, nothing new"
            assert not any(x["kind"] == "user" for x in last), "no message to Claude"
            run_learn = lambda j: (0, "removed pop-up 'TIP' at 12.0s", "Talk - AI edit")
            learn_start(jt["id"])
            shown = [x for x in chatfeed.read_feed(jt["edit"], 400) if x["kind"] == "user"][-1]["text"]
            assert shown == "Learn my changes", shown   # the page shows the label; Claude gets the instructions
            rows = (Path(jt["edit"]) / "job" / "chat.jsonl").read_text(encoding="utf-8").splitlines()
            asked = json.loads(rows[-1])["text"]
            assert "Do not run learn again" in asked and "removed pop-up" in asked, asked
        finally:
            run_learn = real_run_learn
        # Voiceover and Post: a talking head has no voiceover stage; the cards run on the side, then Mark as posted
        assert state("Talk")["stages"]["voiceover"] == "skipped"
        try:
            insert_start(jt["id"])
            raise AssertionError("insert with no script")
        except ValueError:
            pass
        # a script written since (the plan changed in the chat): the stage is to do again and the page shows Insert
        vf = Path(jt["edit"]) / "vo" / "script.md"
        vf.parent.mkdir(parents=True, exist_ok=True)
        vf.write_text("# Voiceover script\n", encoding="utf-8")
        jv = job_view(jt["id"])
        assert jv["stages"]["voiceover"] == "todo" and jv["voiceover"]["order"] == "after", (jv["stages"], jv["voiceover"]["order"])
        assert jv["voiceover"]["takes"] == 0, "no recorded audio in the copy's media yet"
        assert next(p for p in project_list() if p["name"] == "Talk")["stages"]["voiceover"] == "todo", "Home agrees"
        # Previous version: the script a rewrite replaced swaps back, and again swaps forward
        assert not jv["voiceover"]["previous"]
        vf.with_name("script.prev.md").write_text("# Older\n", encoding="utf-8")
        v2 = voiceover_start(jt["id"], {"restore": True})
        assert v2["script"] == "# Older\n" and v2["previous"], v2["script"]
        assert voiceover_start(jt["id"], {"restore": True})["script"] == "# Voiceover script\n"
        vf.with_name("script.prev.md").unlink()
        # a check before recording is ticked by its words, and unticked; a note not in the script is refused
        vf.write_text("## Check before recording\n\n- The noodle soup (line 6) is lomi?\n", encoding="utf-8")
        assert vo_checked(jt["id"], "The noodle soup (line 6) is lomi?")["checked"] == ["The noodle soup (line 6) is lomi?"]
        assert vo_checked(jt["id"], "The noodle soup (line 6) is lomi?", False)["checked"] == []
        for bad in ("Not a note", "", None, 3):
            try:
                vo_checked(jt["id"], bad)
                raise AssertionError(f"check {bad!r} accepted")
            except ValueError:
                pass
        vf.with_name("checked.json").unlink()
        vf.unlink()
        assert job_view(jt["id"])["stages"]["voiceover"] == "skipped"
        posted(jt["id"])   # posted with no captions written here
        assert state("Talk")["stages"]["post"] == "done"
        posted(jt["id"], undo=True)
        assert state("Talk")["stages"]["post"] == "todo"
        assert post_start(jt["id"], {})["state"] == "running" and job_view(jt["id"])["post"]["busy"]
        assert state("Talk")["stages"]["post"] == "doing"
        try:
            post_start(jt["id"], {"card": "tiktok"})
            raise AssertionError("two side runs at once")
        except ValueError:
            pass
        tasks._set(jt, "post", state="done")
        post.merge_cards(jt["edit"], {"tiktok": "Una #talk"})
        pv = posted(jt["id"])
        assert pv["cards"]["posted"] and state("Talk")["stages"]["post"] == "done" and not pv["busy"]
        pv = posted(jt["id"], undo=True)
        assert "posted" not in pv["cards"] and state("Talk")["stages"]["post"] == "doing"
        # a fact the check could not confirm is ticked once you have looked yourself, and unticked again
        post.merge_cards(jt["edit"], {"facts": [{"claim": "A", "status": "ok"}, {"claim": "B", "status": "check"}]})
        assert fact_checked(jt["id"], 1)["cards"]["facts"][1]["checked"] is True
        assert fact_checked(jt["id"], 1, False)["cards"]["facts"][1]["checked"] is False
        talk = next(p for p in project_list() if p["name"] == "Talk")
        assert talk["post_cards"] and talk["facts_open"] == 1, (talk["post_cards"], talk["facts_open"])
        for bad in (2, -1, "1", None):
            try:
                fact_checked(jt["id"], bad)
                raise AssertionError(f"fact {bad!r} accepted")
            except ValueError:
                pass
        # Write again keeps the card it replaces; Previous version swaps it back, and again swaps forward
        assert post_start(jt["id"], {"card": "tiktok"})["state"] == "running"
        tasks._set(jt, "card", state="done")
        post.merge_cards(jt["edit"], {"tiktok": "Bago #talk"})
        assert job_view(jt["id"])["post"]["previous"] == ["tiktok"]
        assert post_start(jt["id"], {"restore": "tiktok"})["cards"]["tiktok"] == "Una #talk"
        assert post_start(jt["id"], {"restore": "tiktok"})["cards"]["tiktok"] == "Bago #talk"
        # The queue: Cancel a waiting message; Stop the one Claude is on (no runner here: undone right away)
        ed = Path(jt["edit"])
        while (n := chatfeed.take_next(ed)):   # the demo's earlier messages: done
            chatfeed.finish(ed, n[0])
        m1, m2 = chatfeed.say_user(ed, "ten pop-ups"), chatfeed.say_user(ed, "then louder")
        v = queue_act(jt["id"], m2, "cancel")
        assert {x["id"]: x["state"] for x in v["queue"]}[m2] == "cancelled"
        try:
            queue_act(jt["id"], m2, "cancel")
            raise AssertionError("cancelled twice")
        except ValueError:
            pass
        assert chatfeed.take_next(ed)[0] == m1
        (ed / "capcut.json").write_text('{"pops": 1}', encoding="utf-8")
        undo.snapshot(ed, m1, "ten pop-ups")
        (ed / "capcut.json").write_text('{"pops": 10}', encoding="utf-8")
        v = queue_act(jt["id"], m1, "stop")
        assert {x["id"]: x["state"] for x in v["queue"]}[m1] == "stopped" and not v["undo_pending"]
        assert (ed / "capcut.json").read_text() == '{"pops": 1}', "undone"
        assert "Stopped and undone" in v["feed"][-1]["text"]
        (ed / "job" / runner.NOTE).unlink()
        m3 = chatfeed.say_user(ed, "twenty pop-ups")   # CapCut open at Stop: the undo waits for Undo now
        assert chatfeed.take_next(ed)[0] == m3
        undo.snapshot(ed, m3, "twenty pop-ups")
        (ed / "capcut.json").write_text('{"pops": 20}', encoding="utf-8")
        runner.stopped(jt["id"], m3, capcut_open=True)
        v = job_view(jt["id"])
        assert v["undo_pending"] and v["job"]["needs"].startswith("Close CapCut") and (ed / "capcut.json").read_text() == '{"pops": 20}'
        assert v["job"]["needs_kind"] == "undo", "the page shows Undo now, not CapCut is closed"
        chatfeed.say_user(ed, "meanwhile this waits")
        assert chat(jt["id"], "and this") and chatfeed.working(ed) is None, "nothing starts before the undo"
        v = undo_now(jt["id"])
        assert not v["undo_pending"] and (ed / "capcut.json").read_text() == '{"pops": 1}' and v["job"]["state"] == "done"
        (ed / "job" / runner.NOTE).unlink()
        save_settings({"broll_folder": str(t)})
        assert project_info("Talk")["settings"]["broll_folder"] == str(t) and project_info("Talk")["script"]
        assert settings_view()["clips_default"] and known_folder("broll") == Path(str(t))
        try:
            save_settings({"broll_folder": str(t / "nope")})
            raise AssertionError("saved a missing folder")
        except ValueError as e:
            assert "Browse" in str(e)
        try:
            known_folder("C:/Windows")
            raise AssertionError("opened any path")
        except ValueError:
            pass
        # New from clips: two dropped files land in the clips folder, then a CapCut project and its edit job
        if shutil.which("ffmpeg"):
            import io
            os.environ["CCA_CLIPS"] = str(t / "clips")
            tl = t / "drafts" / "Talk" / "Timelines"
            (tl / "TL").mkdir(parents=True)
            capcut.save(tl / "project.json", {"id": "P", "main_timeline_id": "TL", "timelines": []})
            src = t / "src.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=s=192x108:d=2:r=30", "-y", str(src)], check=True)
            raw = src.read_bytes()
            u = upload("Beach day", "day1.mp4", io.BytesIO(raw), len(raw))
            assert Path(u["path"]) == t / "clips" / "Beach day" / "day1.mp4" and Path(u["path"]).read_bytes() == raw
            assert upload("Beach day", "day1.mp4", io.BytesIO(raw), len(raw)).get("kept"), "the same file is not copied twice"
            assert Path(upload("Beach day", "day1.mp4", io.BytesIO(raw + b"x"), len(raw) + 1)["path"]).name == "day1 (2).mp4"
            long = "20260227-064613_PH-Batangas-Van-D1_BROLL_Van-Interior-Road-Ahead-Driver-Passenger-Morning.MOV"
            lu = Path(upload("Long names", long, io.BytesIO(raw), len(raw))["path"])
            assert lu.suffix == ".MOV" and lu.stem == long[:80] and lu.read_bytes() == raw, lu   # shortened, still a video
            cb = Counted(io.BytesIO(b"x" * 3_000_000))
            cb.read(10)
            cb.drain(3_000_000)
            assert cb.got == 3_000_000, "a refused upload is read to its end before the answer"
            for bad in (("Beach day", "notes.txt"), ("", "a.mp4")):
                try:
                    upload(*bad, io.BytesIO(b"x"), 1)
                    raise AssertionError(f"uploaded {bad}")
                except ValueError:
                    pass
            r = new_from_clips({"name": "Beach day", "recipe": "vo-vlog-wide", "paths": [u["path"]],
                                "folder": str(t / "clips" / "Beach day"), "notes": "sunset first"})
            assert r["project"] == "Beach day" and r["job"]["recipe"] == "vo-vlog-wide", r
            assert r["job"]["choices"]["aspect"] == "16:9" and r["job"]["notes"] == "sunset first"
            assert [Path(m["file_Path"]).name for m in capcut.media_entries(t / "drafts" / "Beach day")] == ["day1.mp4", "day1 (2).mp4"]
            assert "Beach day" in {x["name"] for x in project_list()}
            try:
                new_from_clips({"name": "Empty", "paths": [str(t / "nothing.mp4")]})
                raise AssertionError("a project with no clips")
            except ValueError:
                pass
            # Pick from my video library: a stand-in Sonnet picks from the list's text; the project links the files
            # where they are (nothing copied), the job's catalog is the picked rows with why, and the chat says so
            lib = t / "Library"
            (lib / "Mentor day").mkdir(parents=True)
            for k in range(3):
                shutil.copy(src, lib / "Mentor day" / f"m{k}.mp4")
            (lib / "Clip Masterlist.csv").write_text(
                "Event / Trip,Description,People,Folder,File Name\n" + "".join(
                    f"Mentor day,Wayne and his mentor {k},\"Wayne, mentor\",Mentor day,m{k}.mp4\n" for k in range(3))
                + "Mentor day,moved away,None,Mentor day,gone.mp4\n", encoding="utf-8")
            try:
                new_from_clips({"name": "Mentored", "library": True, "notes": "me with my mentor"})
                raise AssertionError("a library pick with no library set")
            except ValueError as e:
                assert "Video library" in str(e)
            assert save_settings({"library_csv": str(lib)})["library_csv"] == str(lib / "Clip Masterlist.csv"), "a folder finds its CSV"
            assert settings_view()["library"] | {} == {"csv": str(lib / "Clip Masterlist.csv"), "name": "Clip Masterlist.csv", "rows": 4, "on_disk": 3, "events": 1}
            try:
                save_settings({"library_csv": str(t / "nope.csv")})
                raise AssertionError("a library that isn't there")
            except ValueError:
                pass
            stand = t / "sonnet.py"
            stand.write_text("import sys, json, re\nt = sys.stdin.read()\n"
                             "ids = re.findall(r'^(c[0-9]+) [|]', t, re.M)\n"
                             "print(json.dumps({'result': json.dumps({'picks': [{'id': i, 'why': 'with his mentor'} for i in ids[:2]]})}))\n", encoding="utf-8")
            os.environ["CCA_CLAUDE"] = json.dumps([sys.executable, str(stand)])
            try:
                new_from_clips({"name": "Mentored", "library": True, "notes": " "})
                raise AssertionError("a library pick with no notes")
            except ValueError as e:
                assert "notes" in str(e)
            r = new_from_clips({"name": "Mentored", "recipe": "vo-vlog-tall", "library": True, "notes": "me with my mentor",
                                "paths": [u["path"]], "choices": {"media": "take"}})
            os.environ.pop("CCA_CLAUDE")
            assert r["picked"] == 2 and r["job"]["choices"]["media"] == "all", r
            linked = [m["file_Path"] for m in capcut.media_entries(t / "drafts" / "Mentored")]
            assert [Path(x).resolve() for x in linked] == [(lib / "Mentor day" / f"m{k}.mp4").resolve() for k in (0, 1)], linked   # in place, the dropped file ignored
            assert not (t / "clips" / "Mentored").exists(), "nothing copied"
            ed = Path(r["job"]["edit"])
            assert "Why picked" in (ed / "catalog.csv").read_text(encoding="utf-8").splitlines()[0] and r["job"]["catalog"] == "Clip Masterlist (picked 2)"
            assert json.loads((ed / "library-picks.json").read_text(encoding="utf-8"))["picks"][0]["why"] == "with his mentor"
            said = [x["text"] for x in chatfeed.read_feed(ed) if x["kind"] == "claude"]
            assert said and "picked 2 clips" in said[0] and "Mentor day (2)" in said[0], said
            pv = picked_view(r["job"])   # the page's Picked clips: event folder, file, why
            assert pv and pv["picks"][0] == {"event": "Mentor day", "file": "m0.mp4", "why": "with his mentor", "used": False}, pv
            # a voiceover the edit was written around (done through the chat) counts as in; before it, nothing is
            assert vo_in(r["job"]) == ""
            (ed / "capcut.json").write_text(json.dumps({"voiceover": {"file": "C:/vo/take.mp3"}}), encoding="utf-8")
            assert vo_in(r["job"]) == "recording"
            assert FACT_FIX.search("Most sources give ¥490; say 'mga ₱185'.") and not FACT_FIX.search("Japan Travel gives 599 m.")
        # New recipe from @creator: their videos go to the run's folder; the run waits for the runner (off here)
        if shutil.which("ffmpeg"):
            u = upload("", "reel.mp4", io.BytesIO(raw), len(raw), handle="@shan.sebastian")
            assert Path(u["path"]).parent == creator.folder("like-shan-sebastian") / "videos", u
            try:
                upload("", "pic.png", io.BytesIO(b"x"), 1, handle="@shan.sebastian")
                raise AssertionError("a photo is not a creator video")
            except ValueError:
                pass
            cr = creator_start({"handle": "@shan.sebastian", "base": "vo-vlog-tall", "paths": [u["path"]]})
            assert cr["state"] == "measuring" and overview()["creators"][0]["handle"] == "@shan.sebastian"
            lk = creator_start({"handle": "@linked", "base": "talking-head", "links": "https://www.tiktok.com/@linked\n https://x.com/v/1 "})
            assert lk["links"] == ["https://www.tiktok.com/@linked", "https://x.com/v/1"] and lk["state"] == "downloading", lk
            recipes._write(recipes.folder() / "like-x.json", {"id": "like-x", "name": "Like @x", "aspect": "9:16",
                           "media": "take", "voiceover": "none", "add": ["cut", "motion"], "overrides": {},
                           "motion_style": "explainer-cards", "creator": {"handle": "@x"}})
            row = next(x for x in recipe_rows() if x["id"] == "like-x")
            assert row["creator"] == "@x" and row["motion_style"] == "explainer-cards"
            assert start_job({"project": "Beach day", "recipe": "nope"})["recipe"] == "free-form", "unknown: free-form"
    print("server demo ok")
    return 0


def main(argv):
    if argv[:1] == ["demo"]:
        return demo()
    if argv[:1] == ["projects"]:
        print(json.dumps(project_list(), indent=1))
        return 0
    port = int(argv[argv.index("--port") + 1]) if "--port" in argv else 8765
    serve(port)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]) or 0)

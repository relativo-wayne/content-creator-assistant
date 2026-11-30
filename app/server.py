#!/usr/bin/env python3
"""Content Creator Assistant: the local server and its one page. Stdlib only.

    py app/server.py [--port 8765]   serve the page at http://localhost:8765
    py app/server.py projects        the Projects list as JSON (what the page shows)
    py app/server.py demo            self-check on a throwaway drafts folder

The CapCut projects come straight from CapCut's drafts folder (skills/capcut/scripts/capcut.py). The app's own state
per project (recipe, stage) lives in its data folder, ~/.content-creator-assistant (CCA_HOME overrides it):

    projects/<slug>/state.json   {"recipe": null, "stages": {"edit": "done", ...}, "needs_you": null}
    thumbs/<slug>.jpg            a first frame, for a project whose CapCut cover is still blank
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parent.parent
WEB = Path(__file__).resolve().parent / "web"
sys.path.insert(0, str(ROOT / "skills" / "capcut" / "scripts"))
import capcut  # noqa: E402

VERSION = "0.1.0"
STAGES = ["edit", "retouch", "learn", "voiceover", "post"]
RECIPES = [   # TODO phase 3: the recipes become JSON files of their own
    {"id": "talking-head", "name": "Talking head 9:16"},
    {"id": "vo-vlog-wide", "name": "Voiceover vlog 16:9"},
    {"id": "vo-vlog-tall", "name": "Voiceover vlog 9:16"},
    {"id": "free-form", "name": "Free-form"},
]
COPY_RE = re.compile(r"^(.*) - AI edit(?: \d+)?$")
VIDEO_EXT = (".mp4", ".mov", ".m4v", ".mkv", ".avi")
IMAGE_EXT = (".jpg", ".jpeg", ".png", ".webp")


def home():
    return capcut.app_home()


def slug(name):
    return re.sub(r"[^\w-]+", "-", name.lower()).strip("-") or "project"


def read_json(p, default):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def state(name):
    """The app's state for one project. With nothing stored yet, Edit counts as done when an AI edit copy exists."""
    return read_json(home() / "projects" / slug(name) / "state.json", {})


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


def project_list():
    rows = []
    for name, g in groups().items():
        dirs = ([g["original"]] if g["original"] else []) + g["copies"]
        changed = max(os.path.getmtime(x / "draft_content.json") for x in dirs)
        st = state(name)
        stages = {s: "todo" for s in STAGES}
        if g["copies"]:
            stages["edit"] = "done"
        stages.update(st.get("stages") or {})
        rows.append({
            "name": name,
            "changed": changed,
            "ai_edit": g["copies"][0].name if g["copies"] else None,
            "original_missing": g["original"] is None,
            "media": len(capcut.media_entries(dirs[0])) if (dirs[0] / "draft_meta_info.json").exists() else 0,
            "recipe": st.get("recipe"),
            "stages": stages,
            "needs_you": st.get("needs_you"),
            "edited": bool(g["copies"]) or stages["edit"] == "done",
        })
    rows.sort(key=lambda r: r["changed"], reverse=True)
    return rows


def overview():
    return {"version": VERSION, "drafts": str(capcut.drafts_root()), "recipes": RECIPES, "stages": STAGES,
            "live": None,        # TODO phase 2: the job Claude is working on now
            "needs_you": [],     # TODO phase 2: one card per project waiting on the user
            "projects": project_list()}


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

    def do_GET(self):
        path = unquote(urlparse(self.path).path)
        if path in ("/", "/index.html"):
            return self.send(200, (WEB / "index.html").read_bytes(), "text/html; charset=utf-8")
        if path == "/api/overview":
            return self.send(200, json.dumps(overview()).encode("utf-8"), "application/json")
        if path.startswith("/thumb/"):
            p = thumb_path(path[len("/thumb/"):])
            if p:
                return self.send(200, p.read_bytes(), "image/jpeg", "max-age=300")
            return self.send(404, b"", "text/plain")
        self.send(404, b"not found", "text/plain")


def serve(port):
    srv = HTTPServer(("127.0.0.1", port), Handler)
    print(f"Content Creator Assistant {VERSION} on http://localhost:{port}", flush=True)
    srv.serve_forever()


def demo():
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        os.environ["CAPCUT_DRAFTS"], os.environ["CCA_HOME"] = str(t / "drafts"), str(t / "home")
        for n in ("Trip", "Trip - AI edit", "Trip - AI edit 2", "Talk", "Gone - AI edit 3"):
            (t / "drafts" / n).mkdir(parents=True)
            capcut.save(t / "drafts" / n / "draft_content.json", {"tracks": []})
            (t / "drafts" / n / "draft_cover.jpg").write_bytes(b"jpg-" + n.encode())
        rows = {r["name"]: r for r in project_list()}
        assert sorted(rows) == ["Gone", "Talk", "Trip"], rows
        assert rows["Trip"]["ai_edit"] and rows["Trip"]["stages"]["edit"] == "done" and rows["Trip"]["edited"]
        assert not rows["Talk"]["edited"] and rows["Talk"]["stages"]["edit"] == "todo"
        assert rows["Gone"]["original_missing"]
        assert thumb_path("Trip").read_bytes().startswith(b"jpg-Trip - AI edit")   # blank original: the copy's cover
        p = t / "home" / "projects" / "talk" / "state.json"
        p.parent.mkdir(parents=True)
        p.write_text(json.dumps({"recipe": "talking-head", "stages": {"edit": "done", "retouch": "doing"}}))
        r = next(x for x in project_list() if x["name"] == "Talk")
        assert r["recipe"] == "talking-head" and r["stages"]["retouch"] == "doing" and r["edited"]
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

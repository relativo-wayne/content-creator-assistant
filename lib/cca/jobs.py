#!/usr/bin/env python3
"""The job queue: one job per project edit, one JSON file each. Stdlib only.

    py jobs.py show <job>                     the job as JSON (what Claude reads first)
    py jobs.py step <job> "<text>"            post a step on the job page's steps card (the one before it is done)
    py jobs.py wait <job> "<what you need>"   the job waits for the user ("Approve the plan", "Close CapCut")
    py jobs.py done <job>                     the edit is in CapCut: the card says so, the project moves to Retouch
    py jobs.py check <job> "<what to look at>" a thing still off in the copy, for the user to check in CapCut
    py jobs.py checked <job> <n> [undo]       that check is dealt with (you fixed it), or open again
    py jobs.py stage <job> <stage> <state>    one stage of the project's bar: voiceover done, post doing, ...
    py jobs.py list                           every job, newest first
    py jobs.py demo                           self-check

A job lives in the app's data folder (~/.content-creator-assistant, CCA_HOME overrides it):

    jobs/<id>.json      {"id", "project", "edit", "recipe", "choices", "script", "notes", "state", "steps",
                         "session", "created", "updated", "done_once", "needs", "needs_kind", "checks"}
    edits/<slug>/       the edit folder (decisions.json, words.json, capcut.json, ...); job/ holds the page's feed

state: "queued" (made, no Claude yet), "working" (Claude on it), "waiting" (Claude needs the user: "needs" says
what), "done" ("Your edit is in CapCut"). A chat message on a done job reopens it as "Working on your message".
"""
import json
import os
import re
import sys
import time
import uuid
from pathlib import Path

STAGES = ["edit", "retouch", "learn", "voiceover", "post"]
STATES = ("queued", "working", "waiting", "done")


def home():
    return Path(os.environ.get("CCA_HOME") or Path.home() / ".content-creator-assistant")


def slug(name):
    return re.sub(r"[^\w-]+", "-", name.lower()).strip("-") or "project"


def _read(p, default=None):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def _write(p, data):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
    for _ in range(50):   # Windows: a reader holding the file this instant refuses the replace
        try:
            return os.replace(tmp, p)
        except PermissionError:
            time.sleep(0.02)
    os.replace(tmp, p)


def path(job_id):
    return home() / "jobs" / f"{job_id}.json"


def get(job_id):
    j = _read(path(job_id))
    if not j:
        raise SystemExit(f"ERROR: no job '{job_id}' (jobs.py list shows them)")
    return j


def save(j):
    j["updated"] = round(time.time(), 2)
    _write(path(j["id"]), j)
    return j


def all_jobs():
    out = []
    for p in (home() / "jobs").glob("*.json"):
        j = _read(p)
        if j:
            out.append(j)
    return sorted(out, key=lambda j: j.get("created", 0), reverse=True)


def latest_for(project):
    return next((j for j in all_jobs() if j["project"] == project), None)


def by_session(session_id):
    return next((j for j in all_jobs() if session_id and j.get("session") == session_id), None)


def edit_dir(project):
    return home() / "edits" / slug(project)


# ---------------------------------------------------------------- project state (the stage bar)

def project_state_path(project):
    return home() / "projects" / slug(project) / "state.json"


def project_state(project):
    return _read(project_state_path(project), {}) or {}


def set_project(project, stages=None, **kw):
    st = project_state(project)
    if stages:
        st["stages"] = {**(st.get("stages") or {}), **stages}
    st.update(kw)
    _write(project_state_path(project), st)
    return st


# ---------------------------------------------------------------- the job

def create(project, recipe=None, choices=None, script="", notes="", catalog="", catalog_name=""):
    """A new job for one project edit. The edit folder is the project's own (kept across jobs, so a second job
    reuses its transcript); its job/ folder (the page's feed and chat) starts fresh, the old one kept aside.
    `catalog`: the text of the user's clip catalog (a CSV describing each clip), saved as catalog.csv."""
    now = time.time()
    jid = f"{slug(project)}-{time.strftime('%Y%m%d-%H%M%S', time.localtime(now))}"
    ed = edit_dir(project)
    ed.mkdir(parents=True, exist_ok=True)
    old = ed / "job"
    if old.exists():
        prev = _read(old / "job-id.json", {}).get("id") or f"old-{int(now)}"
        try:
            old.rename(ed / f"job-{prev}")
        except OSError:
            pass
    (ed / "job").mkdir(parents=True, exist_ok=True)
    _write(ed / "job" / "job-id.json", {"id": jid})
    if script.strip():
        (ed / "script.md").write_text(script.strip() + "\n", encoding="utf-8")
    if catalog.strip():
        (ed / "catalog.csv").write_text(catalog.strip() + "\n", encoding="utf-8")
    else:   # an earlier job's catalog would describe clips this job may not have
        (ed / "catalog.csv").unlink(missing_ok=True)
    j ={"id": jid, "project": project, "edit": str(ed), "recipe": recipe, "choices": choices or {},
         "script": bool(script.strip()) or (ed / "script.md").exists(), "notes": notes,
         "catalog": (catalog_name or "catalog.csv") if catalog.strip() else None, "state": "queued",
         "steps": [], "needs": None, "session": str(uuid.uuid4()), "created": round(now, 2), "done_once": False}
    save(j)
    set_project(project, stages={"edit": "doing"}, recipe=recipe, needs_you=None)
    return j


def step(job_id, text):
    """A new step on the card, in Claude's words; the one before it is done. Posting a step means Claude works."""
    j = get(job_id)
    text = (text or "").strip()[:200]
    if not text:
        return j
    for s in j["steps"]:
        s["done"] = True
    j["steps"].append({"text": text, "at": round(time.time(), 2), "done": False})
    j["state"], j["needs"] = "working", None
    set_project(j["project"], needs_you=None)
    return save(j)


NEEDS_KINDS = ("undo", "close_capcut", "approve", "learned", "stopped", "reply")


def needs_kind(needs):
    """What a waiting job needs, from its words: the page shows the button for it. Undo comes first: its words
    also say "Close CapCut", but the button it needs is Undo now."""
    n = (needs or "").lower()
    for kind, words in (("undo", "undo"), ("close_capcut", "close capcut"), ("approve", "approve"),
                        ("learned", "learned"), ("stopped", "stopped")):
        if words in n:
            return kind
    return "reply"


def wait(job_id, needs, kind=None):
    j = get(job_id)
    j["state"], j["needs"] = "waiting", (needs or "Reply to Claude").strip()[:120]
    j["needs_kind"] = kind if kind in NEEDS_KINDS else needs_kind(j["needs"])
    set_project(j["project"], needs_you=j["needs"])
    return save(j)


def done(job_id):
    """The edit is in CapCut. The project's Edit stage is done and Retouch starts (the user's turn in CapCut)."""
    j = get(job_id)
    for s in j["steps"]:
        s["done"] = True
    j["state"], j["needs"], j["done_once"] = "done", None, True
    st = project_state(j["project"]).get("stages") or {}
    stages = {"edit": "done"}
    if st.get("retouch", "todo") == "todo":
        stages["retouch"] = "doing"
    if (j.get("choices") or {}).get("voiceover") in ("recorded", "none") and st.get("voiceover", "todo") == "todo":
        stages["voiceover"] = "skipped"   # recorded before the edit, or a format with none: nothing to do after
    set_project(j["project"], stages=stages, needs_you=None)
    return save(j)


def reopen(job_id, why="Working on your message"):
    """A chat message (or a next-step button) on a job: Claude works again, the card says so."""
    j = get(job_id)
    if j["state"] == "done":   # an answer to a wait carries on the steps it was on
        for s in j["steps"]:
            s["done"] = True
        j["steps"].append({"text": why, "at": round(time.time(), 2), "done": False})
    j["state"], j["needs"] = "working", None
    set_project(j["project"], needs_you=None)
    return save(j)


def settle(job_id):
    """Claude's run ended (the runner calls this). A job still marked working ends up waiting for the user when it
    was never finished (Claude asked something), else back to done (it answered a follow-up)."""
    j = get(job_id)
    if j["state"] != "working":
        return j
    if j.get("done_once"):
        return done(job_id)
    return wait(job_id, "Reply to Claude")


def check(job_id, text):
    """Something still off in the copy that the user should look at in CapCut (a doubled line, a cut mid-sentence,
    an animation past the frame edge). The page lists it under Progress until the user ticks it."""
    j = get(job_id)
    text = " ".join((text or "").split())[:160]
    cs = j.setdefault("checks", [])
    if not text or any(not c["done"] and c["text"].lower() == text.lower() for c in cs):
        return j
    cs.append({"n": max((c["n"] for c in cs), default=0) + 1, "text": text, "at": round(time.time(), 2), "done": False})
    while len(cs) > 20 and any(c["done"] for c in cs):   # keep the list short: the oldest ticked ones go first
        cs.remove(next(c for c in cs if c["done"]))
    return save(j)


def checked(job_id, n, done=True):
    """A check dealt with (ticked on the page, or fixed by Claude), or open again (Undo)."""
    j = get(job_id)
    c = next((c for c in j.get("checks") or [] if c["n"] == int(n)), None)
    if not c:
        raise ValueError("That check is no longer on this job")
    c["done"] = bool(done)
    return save(j)


def mark_done(job_id):
    """The job page's Mark as done: ends the job by hand."""
    return done(job_id)


# ---------------------------------------------------------------- CLI

def demo():
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        os.environ["CCA_HOME"] = t
        j = create("My Talk", recipe="talking-head", choices={"go": True, "add": ["cut"]}, script="Line one.\nLine two.")
        assert j["state"] == "queued" and (Path(j["edit"]) / "script.md").exists() and (Path(j["edit"]) / "job").is_dir()
        assert project_state("My Talk")["stages"]["edit"] == "doing"
        step(j["id"], "Transcribing the take")
        step(j["id"], "Cutting retakes")
        j = get(j["id"])
        assert [s["done"] for s in j["steps"]] == [True, False] and j["state"] == "working"
        assert by_session(j["session"])["id"] == j["id"]
        assert settle(j["id"])["state"] == "waiting" and project_state("My Talk")["needs_you"] == "Reply to Claude"
        done(j["id"])
        st = project_state("My Talk")
        assert st["stages"]["edit"] == "done" and st["stages"]["retouch"] == "doing" and not st["needs_you"]
        r = reopen(j["id"])
        assert r["state"] == "working" and r["steps"][-1]["text"] == "Working on your message"
        assert settle(j["id"])["state"] == "done", "a follow-up answered: back to done"
        check(j["id"], "The doubled line at 1:12")
        check(j["id"], "the doubled  line at 1:12")
        check(j["id"], "Fuji animation past the frame edge at 2:40")
        assert [c["n"] for c in get(j["id"])["checks"]] == [1, 2], "the same open check is not listed twice"
        checked(j["id"], 1)
        assert [c["done"] for c in get(j["id"])["checks"]] == [True, False]
        checked(j["id"], 1, False)
        assert not get(j["id"])["checks"][0]["done"], "Undo opens it again"
        time.sleep(1.1)
        j2 = create("My Talk", recipe="talking-head")
        assert j2["id"] != j["id"] and latest_for("My Talk")["id"] == j2["id"]
        assert (Path(j2["edit"]) / f"job-{j['id']}").is_dir(), "the old feed kept aside"
        assert get(j2["id"])["script"], "the script from the first job is still there"
    print("jobs demo ok")
    return 0


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    cmd, rest = argv[0], argv[1:]
    if cmd == "demo":
        return demo()
    if cmd == "list":
        for j in all_jobs():
            print(f"{j['id']:<48} {j['state']:<8} {j['project']}")
        return 0
    if cmd == "show":
        print(json.dumps(get(rest[0]), indent=1, ensure_ascii=False))
        return 0
    if cmd == "step":
        step(rest[0], " ".join(rest[1:]))
        return 0
    if cmd == "wait":
        wait(rest[0], " ".join(rest[1:]))
        return 0
    if cmd == "done":
        done(rest[0])
        return 0
    if cmd == "check":
        check(rest[0], " ".join(rest[1:]))
        return 0
    if cmd == "checked" and len(rest) >= 2:
        checked(rest[0], rest[1], not (len(rest) > 2 and rest[2] == "undo"))
        return 0
    if cmd == "stage" and len(rest) == 3:
        if rest[1] not in STAGES or rest[2] not in ("todo", "doing", "done", "skipped"):
            raise SystemExit(f"ERROR: stage is one of {', '.join(STAGES)}; state todo, doing, done or skipped")
        set_project(get(rest[0])["project"], stages={rest[1]: rest[2]})
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]) or 0)

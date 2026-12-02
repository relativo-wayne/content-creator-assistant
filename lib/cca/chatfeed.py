#!/usr/bin/env python3
"""The job page's live feed and chat box. Stdlib only.

A CapCut job's page shows what Claude is doing as it happens and has a chat box, so the user never has to switch to
the Terminal. Everything goes through two append-only files in <edit>/job/:

    feed.jsonl   {"at", "kind": "claude" | "tool" | "user", "text", "images"?}   what the page shows, oldest first
    chat.jsonl   {"id", "at", "text", "show", "images"}   what the user typed in the chat box (text: Claude's copy)
    queue.json   {id: state}   each message's place in the queue (below)
    chat.read    the old counter: lines before it (no id, older app) count as done

The chat is a queue: Claude takes ONE message at a time (runner.py), in order, and the next only when it has finished
the one before. States: waiting, now (Send now: the user wants it in the task Claude is on), working, sent (given
to the running task), done, failed, cancelled (never given to Claude), stopped (the user stopped it; undo.py puts
the edit back).

The hooks (hooks/hooks.json) fill and empty them, so the skill does nothing special:
- PreToolUse: Claude's new text since the last call goes on the feed as a "claude" line, then the tool as a "tool" line
  (a Bash call's description, a skill's name, the file it reads or writes).
- PostToolUse: only Send now messages come back as additionalContext, so a Claude deep in work reads them at its
  next step. Waiting ones wait their turn.
- Stop: Claude's last text goes on the feed. A Send now message not yet given blocks the stop (Claude answers it).
  The runner then gives Claude the next waiting message as a new turn.

Only a session that works on a job (jobs.py: the job's "session") is mirrored; every other session passes through.

    py chatfeed.py pre|post|stop   the hooks (the payload on stdin)
    py chatfeed.py demo   self-check
"""
import json
import os
import sys
import time
from pathlib import Path

SKIP = {"mcp__ccd_turn__update_plan", "mcp__ccd_turn__wrap_up", "ToolSearch", "TaskStop", "AskUserQuestion"}


def edit_of(payload):
    """The edit folder of the job this Claude session works on, or None (any other session)."""
    sid = (payload or {}).get("session_id")
    if not sid:
        return None
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import jobs
    j = jobs.by_session(sid)
    return j["edit"] if j else None


def _append(path, row):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def feed(edit, kind, text, images=None):
    text = (text or "").strip()
    if text or images:
        row = {"at": round(time.time(), 2), "kind": kind, "text": text[:4000]}
        if images:
            row["images"] = list(images)
        _append(Path(edit) / "job" / "feed.jsonl", row)


def read_feed(edit, n=300):
    try:
        lines = (Path(edit) / "job" / "feed.jsonl").read_text(encoding="utf-8").splitlines()[-n:]
    except OSError:
        return []
    out = []
    for ln in lines:
        try:
            out.append(json.loads(ln))
        except ValueError:
            pass
    return out


def say_user(edit, text, images=None, now=False, show=None):
    """The page's chat box: for Claude, and on the feed. images: file names in <edit>/job/images/ the user pasted
    or attached; Claude gets their full paths to open with Read, the page shows them. show: what the page shows
    instead of text, for a message the app wrote for the user (Learn's long instructions read "Learn my changes")."""
    text, images = (text or "").strip()[:4000], list(images or [])
    if not text and not images:
        return False
    d = (Path(edit) / "job" / "images").as_posix()
    said = text + "".join(f"\n  [image the user attached: {d}/{n} (open it with Read)]" for n in images)
    mid = f"{int(time.time() * 1000):x}{os.urandom(2).hex()}"
    _append(Path(edit) / "job" / "chat.jsonl", {"id": mid, "at": round(time.time(), 2), "text": said.strip(),
                                                "show": show or text, "images": images})
    if now:
        set_state(edit, mid, "now")
    feed(edit, "user", show or text, images)
    return mid


class _Lock:
    def __init__(self, p):
        self.p = Path(p)

    def __enter__(self):
        for _ in range(250):
            try:
                os.close(os.open(self.p, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
                return self
            except (FileExistsError, PermissionError):
                try:
                    if time.time() - self.p.stat().st_mtime > 10:
                        self.p.unlink(missing_ok=True)
                except OSError:
                    pass
                time.sleep(0.02)
        return self

    def __exit__(self, *a):
        for _ in range(50):   # Windows: another process opening the lock this instant refuses the delete
            try:
                return self.p.unlink(missing_ok=True)
            except PermissionError:
                time.sleep(0.02)


OPEN = ("waiting", "now")


def _rows(d):
    """chat.jsonl with each row's id and state, oldest first. A row from an older app has no id: m<line>, and the
    chat.read counter says whether Claude had it."""
    try:
        rows = [json.loads(x) for x in (d / "chat.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    except (OSError, ValueError):
        return []
    try:
        old = int((d / "chat.read").read_text(encoding="utf-8").strip() or 0)
    except (OSError, ValueError):
        old = 0
    q = _qread(d)
    for i, r in enumerate(rows):
        legacy = "id" not in r
        r["id"] = r.get("id") or f"m{i}"
        r["state"] = q.get(r["id"]) or ("done" if legacy and i < old else "waiting")
    return rows


def _qread(d):
    try:
        return json.loads((d / "queue.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _qset(d, changes):
    q = _qread(d)
    q.update(changes)
    tmp = d / "queue.json.tmp"
    tmp.write_text(json.dumps(q), encoding="utf-8")
    os.replace(tmp, d / "queue.json")


def set_state(edit, mid, state, only_from=None):
    """One message's state; only_from: change it only when it is in one of these now. True when changed."""
    d = Path(edit) / "job"
    with _Lock(d / "chat.lock"):
        r = next((x for x in _rows(d) if x["id"] == mid), None)
        if not r or (only_from and r["state"] not in only_from):
            return False
        _qset(d, {mid: state})
        return True


def queue(edit, recent=4):
    """For the page: every open or working message, then the last few finished ones, oldest first."""
    rows = _rows(Path(edit) / "job")
    gone = {r["id"] for r in [r for r in rows if r["state"] not in OPEN + ("working", "sent")][-recent:]}
    out = [{"id": r["id"], "at": r.get("at"), "text": r.get("show", r.get("text", "")), "images": r.get("images") or [],
            "state": r["state"]} for r in rows if r["id"] in gone or r["state"] in OPEN + ("working", "sent")]
    if any(m["state"] == "failed" for m in out):   # the runner says why in the feed: "I stopped: <why>"
        stops = [f for f in read_feed(edit, 2000) if f.get("kind") == "claude" and f.get("text", "").startswith("I stopped:")]
        for m in out:
            if m["state"] == "failed":
                why = next((f["text"] for f in stops if f.get("at", 0) >= (m["at"] or 0)), None)
                if why:
                    m["why"] = why[len("I stopped:"):].strip()
    return out


def waiting(edit):
    """Messages Claude has not been given yet (a look only)."""
    return [r["text"] for r in _rows(Path(edit) / "job") if r["state"] in OPEN]


def take_next(edit):
    """The runner's next request: the oldest open message becomes "working". (id, text) or None."""
    d = Path(edit) / "job"
    with _Lock(d / "chat.lock"):
        r = next((x for x in _rows(d) if x["state"] in OPEN), None)
        if not r:
            return None
        _qset(d, {r["id"]: "working"})
        return r["id"], r["text"]


def take_now(edit):
    """The hooks: Send now messages for the task Claude is on; they become "sent"."""
    d = Path(edit) / "job"
    with _Lock(d / "chat.lock"):
        rows = [x for x in _rows(d) if x["state"] == "now"]
        if rows:
            _qset(d, {r["id"]: "sent" for r in rows})
        return [r["text"] for r in rows]


def finish(edit, mid, state="done"):
    """The runner's request ended: it, and every Send now message given to it, gets the state. A Send now message
    it never got waits its turn again."""
    d = Path(edit) / "job"
    with _Lock(d / "chat.lock"):
        rows = _rows(d)
        ch = {r["id"]: state for r in rows if r["id"] == mid or r["state"] == "sent"}
        ch.update({r["id"]: "waiting" for r in rows if r["state"] == "now"})
        _qset(d, ch)


def working(edit):
    """The id of the message Claude is on, or None."""
    return next((r["id"] for r in _rows(Path(edit) / "job") if r["state"] == "working"), None)


def chat_text(edit, msgs):
    return ("The user wrote in the job page's chat box (" + str(edit) + "):\n" + "\n".join("- " + m for m in msgs) +
            "\nAnswer them in your reply: your text shows in that chat. Do what they ask before carrying on.")


def assistant_texts(transcript):
    """[(uuid, text)] of Claude's text blocks in the transcript's tail, oldest first."""
    try:
        with open(transcript, "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - (2 << 20)))
            lines = f.read().decode("utf-8", "replace").splitlines()
    except (OSError, TypeError):
        return []
    out = []
    for ln in lines:
        if '"assistant"' not in ln or '"text"' not in ln:
            continue
        try:
            r = json.loads(ln)
        except ValueError:
            continue
        m = r.get("message") or {}
        if m.get("role") != "assistant":
            continue
        t = "\n".join(c.get("text", "") for c in m.get("content") or [] if isinstance(c, dict) and c.get("type") == "text").strip()
        if t:
            out.append((r.get("uuid") or str(hash(t)), t))
    return out


def sync_text(edit, transcript):
    """Claude's text since the last sync onto the feed. The first sync on an edit posts only the latest one.
    feed.mark keeps the ids already posted (not only the last one): the main session and a background agent take
    turns here with different transcripts, and a single mark made each repost its latest text on every step.
    A text the same as one of the feed's recent Claude rows is never posted twice."""
    mark = Path(edit) / "job" / "feed.mark"
    texts = assistant_texts(transcript)
    if not texts:
        return 0
    try:
        raw = mark.read_text(encoding="utf-8").strip()
        seen = json.loads(raw) if raw.startswith("[") else ([raw] if raw else [])
    except (OSError, ValueError):
        seen = []
    known = set(seen)
    ids = [u for u, _ in texts]
    hit = [k for k, u in enumerate(ids) if u in known]
    new = texts[hit[-1] + 1:] if hit else texts[-1:]
    recent = {x["text"] for x in read_feed(edit, 60) if x.get("kind") == "claude"}
    n = 0
    for _, t in new:
        if t.strip()[:4000] not in recent:
            feed(edit, "claude", t)
            recent.add(t.strip()[:4000])
            n += 1
    mark.parent.mkdir(parents=True, exist_ok=True)
    mark.write_text(json.dumps((seen + [u for u in ids if u not in known])[-400:]), encoding="utf-8")
    return n


def tool_line(payload):
    name, i = payload.get("tool_name") or "", payload.get("tool_input") or {}
    if name in SKIP:
        return ""
    if name in ("Bash", "PowerShell"):
        return i.get("description") or "Running a command"
    if name == "Skill":
        return "Running /" + str(i.get("skill") or "").lstrip("/")
    if name in ("Agent", "Task"):
        return "Agent: " + str(i.get("description") or "working")
    if name == "Read":
        return "Reading " + Path(str(i.get("file_path") or "")).name
    if name in ("Write", "Edit"):
        return ("Writing " if name == "Write" else "Editing ") + Path(str(i.get("file_path") or "")).name
    if name in ("Grep", "Glob"):
        return "Searching files"
    return ""


def pre(payload):
    edit = edit_of(payload)
    if edit:
        sync_text(edit, payload.get("transcript_path"))
        feed(edit, "tool", tool_line(payload))
    return edit


def post(payload):
    """PostToolUse: the chat messages, for Claude's next step. Returns the hook's JSON or None."""
    edit = edit_of(payload)
    msgs = take_now(edit) if edit else []
    if not msgs:
        return None
    return {"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": chat_text(edit, msgs)}}


def stop(payload):
    """Stop: the last text on the feed; unread chat blocks the stop so Claude answers it. Returns JSON or None."""
    edit = edit_of(payload)
    if not edit:
        return None
    sync_text(edit, payload.get("transcript_path"))
    msgs = take_now(edit)
    if msgs:
        return {"decision": "block", "reason": chat_text(edit, msgs)}
    return None


def hook(kind):
    """Run as a hook: the payload on stdin, the answer (if any) on stdout. Never fails the tool call."""
    try:
        payload = json.loads(sys.stdin.buffer.read().decode("utf-8", "replace") or "{}")
        out = {"pre": pre, "post": post, "stop": stop}[kind](payload)
        if isinstance(out, dict):
            sys.stdout.write(json.dumps(out))
    except Exception:   # a hook must never block Claude's work
        pass
    return 0


def demo():
    import tempfile
    tmp = Path(tempfile.mkdtemp(prefix="chatfeed_demo_"))
    edit = tmp / "edits" / "take"
    (edit / "job").mkdir(parents=True)
    a = say_user(edit, "make the hook shorter")
    assert a and not say_user(edit, "  ")
    b = say_user(edit, "and louder music")
    c = say_user(edit, "skip the outro")
    assert waiting(edit) == ["make the hook shorter", "and louder music", "skip the outro"]
    assert take_next(edit) == (a, "make the hook shorter") and working(edit) == a, "one at a time, oldest first"
    assert take_now(edit) == [], "waiting ones never reach the running task"
    assert set_state(edit, c, "now", OPEN) and take_now(edit) == ["skip the outro"] and take_now(edit) == []
    assert set_state(edit, b, "cancelled", OPEN) and not set_state(edit, a, "cancelled", OPEN), "only open ones"
    finish(edit, a)
    assert [(x["text"], x["state"]) for x in queue(edit)] == [("make the hook shorter", "done"),
        ("and louder music", "cancelled"), ("skip the outro", "done")], queue(edit)
    assert take_next(edit) is None and waiting(edit) == []
    old = tmp / "old"   # an older app's chat: no ids, the counter says what Claude had
    (old / "job").mkdir(parents=True)
    (old / "job" / "chat.jsonl").write_text('{"at": 1, "text": "x"}\n{"at": 2, "text": "y"}\n', encoding="utf-8")
    (old / "job" / "chat.read").write_text("1", encoding="utf-8")
    assert waiting(old) == ["y"] and take_next(old) == ("m1", "y")
    tr = tmp / "t.jsonl"
    row = lambda u, t: json.dumps({"uuid": u, "message": {"role": "assistant", "content": [{"type": "text", "text": t}]}})
    tr.write_text("\n".join([row("a", "old"), row("b", "Cutting the take now.")]), encoding="utf-8")
    assert sync_text(edit, str(tr)) == 1, "first sync: the latest only"
    tr.write_text("\n".join([row("a", "old"), row("b", "Cutting the take now."), row("c", "Plan ready.")]), encoding="utf-8")
    assert sync_text(edit, str(tr)) == 1 and sync_text(edit, str(tr)) == 0
    assert [x["text"] for x in read_feed(edit) if x["kind"] == "claude"] == ["Cutting the take now.", "Plan ready."]
    assert [x["kind"] for x in read_feed(edit)][:2] == ["user", "user"]
    ag = tmp / "agent.jsonl"   # a background agent's transcript taking turns with the main one: nothing reposts
    ag.write_text(row("z", "Building the clip."), encoding="utf-8")
    for _ in range(3):
        sync_text(edit, str(ag))
        sync_text(edit, str(tr))
    assert [x["text"] for x in read_feed(edit) if x["kind"] == "claude"] == ["Cutting the take now.", "Plan ready.", "Building the clip."]
    assert tool_line({"tool_name": "Bash", "tool_input": {"description": "Transcribe the take"}}) == "Transcribe the take"
    assert tool_line({"tool_name": "mcp__ccd_turn__update_plan", "tool_input": {}}) == ""
    os.environ["CCA_HOME"] = str(tmp / "home")   # a session on a job is mirrored, any other passes through
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import jobs
    j = jobs.create("Hook Test")
    assert edit_of({"session_id": j["session"]}) == j["edit"] and edit_of({"session_id": "other"}) is None
    say_user(j["edit"], "louder please")
    assert stop({"session_id": j["session"]}) is None, "a waiting message is the runner's next turn"
    say_user(j["edit"], "quieter music", now=True)
    assert post({"session_id": j["session"]})["hookSpecificOutput"]["additionalContext"].count("quieter") == 1
    say_user(j["edit"], "and the hook", now=True)
    assert stop({"session_id": j["session"]})["decision"] == "block"
    assert stop({"session_id": j["session"]}) is None, "answered once"
    pre({"session_id": j["session"], "tool_name": "Bash", "tool_input": {"description": "Cutting the take"}})
    assert read_feed(j["edit"])[-1] == {**read_feed(j["edit"])[-1], "kind": "tool", "text": "Cutting the take"}
    print("chatfeed demo ok")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["demo"]:
        sys.exit(demo())
    if a[:1] and a[0] in ("pre", "post", "stop"):
        sys.exit(hook(a[0]))
    print(__doc__)

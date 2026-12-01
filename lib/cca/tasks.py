#!/usr/bin/env python3
"""Side runs for a job, on Sonnet and apart from the edit's Opus session: the voiceover script and the post cards.
Each one builds the brief (post.py brief), then runs one `claude -p --model sonnet` turn with the voiceover or post
skill on it. Stdlib only.

    py tasks.py run <job> <kind> [card]   run one (the server starts this, detached)
    py tasks.py demo                      self-check with a stand-in for claude

kind: "voiceover" (vo/script.md), "post" (all cards), "card" (Write again on one card: hooks, youtube, tiktok,
facebook), "facts" (Check facts). State per kind in the edit folder, job/task-<kind>.json:
{"state": "running" | "done" | "failed", "card", "started", "ended", "error"}; the run's output goes to
job/task-<kind>.log. A short line goes on the job's chat feed when it starts and ends.

CCA_CLAUDE overrides the claude command (the demo's stand-in), CCA_TASK_MODEL the model (sonnet).
"""
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
import chatfeed  # noqa: E402
import jobs  # noqa: E402

KINDS = ("voiceover", "post", "card", "facts")
CARD_NAMES = {"hooks": "the hooks", "youtube": "the YouTube card", "tiktok": "the TikTok caption",
              "facebook": "the Facebook caption"}
STALE_S = 20 * 60   # a run still "running" after this long died without saying so


def py_cmd():
    return "py" if os.name == "nt" else "python3"


def post_py():
    return (ROOT / "skills" / "post" / "scripts" / "post.py").as_posix()


def state_path(j, kind):
    return Path(j["edit"]) / "job" / f"task-{kind}.json"


def state(j, kind):
    try:
        s = json.loads(state_path(j, kind).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if s.get("state") == "running" and time.time() - s.get("started", 0) > STALE_S:
        s = {**s, "state": "failed", "error": "It stopped without finishing"}
    return s


def busy(j):
    return any((state(j, k) or {}).get("state") == "running" for k in KINDS)


def _set(j, kind, **kw):
    p = state_path(j, kind)
    p.parent.mkdir(parents=True, exist_ok=True)
    cur = state(j, kind) or {}
    cur.update(kw)
    p.write_text(json.dumps(cur), encoding="utf-8")
    return cur


def label(kind, card=None):
    return {"voiceover": "the voiceover script", "post": "the post cards", "facts": "the fact check",
            "card": CARD_NAMES.get(card, "the card")}[kind]


def prompt(j, kind, card=None):
    ed = Path(j["edit"]).as_posix()
    skill = "voiceover" if kind == "voiceover" else "post"
    job = {"voiceover": "write the voiceover script",
           "post": "all: write every card (hooks with pick, youtube, tiktok, facebook) and the facts for them",
           "card": f"one: write again only the {card} card{' and pick' if card == 'hooks' else ''}; the user wants "
                   f"another take on it, so make it clearly different from the one in post/cards.json",
           "facts": "facts: check every claim in post/cards.json and vo/script.md, and save only facts"}[kind]
    return "\n".join([
        f"Use the content-creator-assistant:{skill} skill. Project \"{j['project']}\", edit folder {ed}.",
        f"The brief: {ed}/brief.md (read it first). The job: {job}.",
        f"post.py is \"{post_py()}\": run it with {py_cmd()} and its full quoted path, one command per Bash call.",
        "Write files only inside the edit folder. There is no question box: never use AskUserQuestion. Your reply "
        "shows in the job page's chat: 1-3 short plain lines.",
    ])


def command(j, text):
    exe = os.environ.get("CCA_CLAUDE")
    base = json.loads(exe) if exe and exe.startswith("[") else [exe or shutil.which("claude") or "claude"]
    roots = {ROOT.as_posix(), str(ROOT)}
    shells = ("Bash", "PowerShell") if os.name == "nt" else ("Bash",)
    allow = [f"{sh}({x} {q}{r}{sep}*)" for sh in shells for x in (py_cmd(), "python3", "python")
             for q in ('"', "") for r in roots for sep in ("/", "\\")]
    allow += ["Read", "Glob", "Grep", "Write", "Edit", "WebSearch", "WebFetch", "Skill"]
    return base + ["-p", "--model", os.environ.get("CCA_TASK_MODEL", "sonnet"), "--plugin-dir", str(ROOT),
                   "--permission-mode", "acceptEdits", "--add-dir", str(jobs.home()),
                   "--settings", json.dumps({"permissions": {"allow": allow}}),
                   "--disallowedTools", "AskUserQuestion", "--output-format", "stream-json", "--verbose", text]


def output_ok(j, kind, started):
    ed = Path(j["edit"])
    f = ed / ("vo/script.md" if kind == "voiceover" else "post/cards.json")
    return f.exists() and f.stat().st_mtime >= started - 1


def run(job_id, kind, card=None):
    if kind not in KINDS or (kind == "card" and card not in CARD_NAMES):
        raise SystemExit(f"ERROR: kind is one of {', '.join(KINDS)}; a card is one of {', '.join(CARD_NAMES)}")
    j = jobs.get(job_id)
    started = time.time()
    _set(j, kind, state="running", card=card, started=started, ended=None, error=None)
    what = label(kind, card)
    chatfeed.feed(j["edit"], "tool", f"Writing {what} (Sonnet)")
    log = Path(j["edit"]) / "job" / f"task-{kind}.log"
    result, code = None, 1
    try:
        b = subprocess.run([sys.executable, post_py(), "brief", j["edit"]], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", env={**os.environ, "PYTHONIOENCODING": "utf-8"})
        if b.returncode:
            raise RuntimeError((b.stderr or b.stdout).strip().splitlines()[-1] if (b.stderr or b.stdout).strip()
                               else "the brief could not be made")
        with open(log, "a", encoding="utf-8") as lf:
            lf.write(json.dumps({"task": kind, "card": card, "at": started}) + "\n")
            p = subprocess.Popen(command(j, prompt(j, kind, card)), cwd=j["edit"], stdin=subprocess.DEVNULL,
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                                 errors="replace", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            for line in p.stdout:
                lf.write(line)
                if line.startswith("{") and '"type":"result"' in line.replace(" ", ""):
                    try:
                        result = json.loads(line)
                    except ValueError:
                        pass
            code = p.wait()
        if code or (result or {}).get("is_error"):
            raise RuntimeError(str((result or {}).get("result") or f"Claude Code stopped (exit {code})")[:300])
        if kind != "facts" and not output_ok(j, kind, started):
            raise RuntimeError(f"it finished without saving {what}")
    except (OSError, RuntimeError) as e:
        _set(j, kind, state="failed", ended=time.time(), error=str(e))
        chatfeed.feed(j["edit"], "claude", f"I could not finish {what}: {e}")
        return 1
    _set(j, kind, state="done", ended=time.time(), error=None)
    reply = ((result or {}).get("result") or "").strip()
    chatfeed.feed(j["edit"], "claude", reply or f"{what[0].upper() + what[1:]} is ready.")
    jobs.set_project(j["project"], stages={"voiceover" if kind == "voiceover" else "post": "doing"}, needs_you=None)
    return 0


def spawn(job_id, kind, card=None):
    """Start a detached run (the server calls this). Refused while another side run of this job works."""
    j = jobs.get(job_id)
    if busy(j):
        raise ValueError("Claude is already writing something for this project: wait for it to finish")
    _set(j, kind, state="running", card=card, started=time.time(), ended=None, error=None)
    if os.environ.get("CCA_NO_RUNNER") == "1":
        return state(j, kind)
    flags = 0
    if os.name == "nt":
        flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW
    out = open(Path(j["edit"]) / "job" / "tasks.out", "a", encoding="utf-8")
    subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "run", job_id, kind] + ([card] if card else []),
                     cwd=j["edit"], stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT, creationflags=flags,
                     start_new_session=os.name != "nt", env=os.environ.copy())
    return state(j, kind)


# ---------------------------------------------------------------- demo

FAKE = r'''
import json, sys
from pathlib import Path
args = sys.argv[1:]
assert args[args.index("--model") + 1] == "sonnet"
text = args[-1]
ed = Path(text.split("edit folder ")[1].split(".\n")[0])
assert (ed / "brief.md").exists()
if "voiceover skill" in text:
    (ed / "vo").mkdir(exist_ok=True)
    (ed / "vo" / "script.md").write_text("# Voiceover script\n", encoding="utf-8")
    out = "Travel vlog, 0:30. 4 voiceover lines."
elif "fail" in ed.name:
    out = None
else:
    (ed / "post").mkdir(exist_ok=True)
    (ed / "post" / "cards.json").write_text(json.dumps({"tiktok": "x"}), encoding="utf-8")
    out = "Cards saved."
print(json.dumps({"type": "result", "is_error": False, "result": out or ""}))
'''


def demo():
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        os.environ["CCA_HOME"], os.environ["CAPCUT_DRAFTS"] = str(t / "home"), str(t / "drafts")
        fake = t / "fake.py"
        fake.write_text(FAKE, encoding="utf-8")
        os.environ["CCA_CLAUDE"] = json.dumps([sys.executable, str(fake)])
        pd = t / "drafts" / "Trip - AI edit"
        pd.mkdir(parents=True)
        (pd / "draft_content.json").write_text(json.dumps({"duration": 30_000_000, "materials": {}, "tracks": []}),
                                               encoding="utf-8")
        j = jobs.create("Trip", recipe="vo-vlog-wide", choices={"voiceover": "after"})
        (Path(j["edit"]) / "copy.txt").write_text("Trip - AI edit", encoding="utf-8")
        assert run(j["id"], "voiceover") == 0
        assert state(j, "voiceover")["state"] == "done" and (Path(j["edit"]) / "vo" / "script.md").exists()
        assert jobs.project_state("Trip")["stages"]["voiceover"] == "doing"
        feed = chatfeed.read_feed(j["edit"])
        assert feed[-2]["text"] == "Writing the voiceover script (Sonnet)" and feed[-1]["text"].startswith("Travel vlog")
        assert run(j["id"], "card", "tiktok") == 0 and "write again only the tiktok card" in prompt(j, "card", "tiktok")
        assert jobs.project_state("Trip")["stages"]["post"] == "doing"
        try:
            run(j["id"], "card", "instagram")
            raise AssertionError("an unknown card")
        except SystemExit:
            pass
        j2 = jobs.create("Trip fail", recipe="vo-vlog-wide")
        assert run(j2["id"], "post") == 1, "no cards saved: failed"
        assert state(j2, "post")["state"] == "failed" and "post cards" in chatfeed.read_feed(j2["edit"])[-1]["text"]
        os.environ["CCA_NO_RUNNER"] = "1"
        spawn(j["id"], "post")
        try:
            spawn(j["id"], "facts")
            raise AssertionError("two side runs at once")
        except ValueError:
            pass
    print("tasks demo ok")
    return 0


def main(argv):
    if argv[:1] == ["demo"]:
        return demo()
    if argv[:1] == ["run"] and len(argv) in (3, 4):
        return run(argv[1], argv[2], argv[3] if len(argv) == 4 else None)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]) or 0)

#!/usr/bin/env python3
"""Runs a job's Claude: a headless Claude Code session (claude -p) that does the edit with the capcut skill, then
answers every chat message the user types on the job page, in the same conversation. Stdlib only.

    py runner.py run <job>       run the job's Claude until nothing is left for it (the server starts this, detached)
    py runner.py command <job>   the claude command it would run, for a look
    py runner.py demo            self-check with a stand-in for claude

One runner per job at a time: job/runner.json in the edit folder holds its pid and a heartbeat. The first run starts
the conversation under the job's session id; every later run resumes it with the chat messages not yet given to
Claude. A message typed while Claude works reaches it through the hooks (chatfeed.py); one typed after it stopped
starts the runner again (the server does that). The session's own output goes to job/claude.log.

Learn and Insert voiceover start a fresh session (fresh()): the edit session holds 100-200k tokens that every step
of theirs would re-read, and they need only the edit folder's files. Chat after that goes to the fresh session.

No question box here: Claude asks in its reply, marks the job waiting (jobs.py wait) and ends its turn; the user's
answer in the chat box resumes it. Permissions are the user's own plus a narrow allow list (allow_rules): the app's
own scripts, ffmpeg and ffprobe, and file edits inside the app's data folder. Anything else is refused, never asked.

CCA_CLAUDE overrides the claude command (the demo's stand-in), CCA_MODEL the model (opus).
"""
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent                      # the plugin: .claude-plugin/plugin.json lives here
sys.path.insert(0, str(HERE))
import chatfeed  # noqa: E402
import recipes  # noqa: E402
import jobs  # noqa: E402
import claudecmd  # noqa: E402

BEAT_S = 5
SKILL = "content-creator-assistant:capcut"


def py_cmd():
    return "py" if os.name == "nt" else "python3"


def script(rel):
    return (ROOT / rel).as_posix()


def allow_rules():
    """The narrowest allow list the skill needs: the app's own scripts, ffmpeg, ffprobe, reading anything (footage,
    b-roll, CapCut's projects) and the subagents and skills it launches."""
    return claudecmd.allow_rules(["Read", "Glob", "Grep", "Agent", "Task", "Skill", "TodoWrite",
                                  "mcp__ccd_turn__update_plan"])


def first_prompt(j):
    jp = jobs.path(j["id"]).as_posix()
    J = f'{py_cmd()} "{script("lib/cca/jobs.py")}"'
    return "\n".join([
        f"Use the {SKILL} skill (its section \"From the app's page\") to do this job from the Content Creator "
        f"Assistant page. Job {j['id']}: project \"{j['project']}\", recipe {j.get('recipe') or 'none'}.",
        f"The job file: {jp} (read it first). The edit folder: {Path(j['edit']).as_posix()}.",
        "The taste rules (read both once, follow them; the recipe's own win where they differ): "
        + ", then ".join(p.as_posix() for p in recipes.taste_paths(j.get("recipe")))
        + ". The house style (shared plus the recipe's overrides) is applied by "
        "capcut.py write from the job's recipe, so leave style keys out of capcut.json.",
        f"Post each step as you start it: {J} step {j['id']} \"<what you are doing, a few plain words>\".",
        f"When you need the user: {J} wait {j['id']} \"<what you need>\", say it in your reply, end your turn.",
        f"When the edit is written and check passed: {J} done {j['id']}, then the hand-over in a few lines.",
        *([f"Animations: the motion skill, style {(j.get('choices') or {}).get('motion_style') or 'explainer-cards'}, "
           f"effort {(j.get('choices') or {}).get('effort') or 'balanced'}: read \"{script('skills/motion/SKILL.md')}\" "
           f"when the plan picks the beats; motion.py is \"{script('skills/motion/scripts/motion.py')}\"."]
          if "motion" in ((j.get("choices") or {}).get("add") or []) else []),
        f"Scripts: capcut.py is \"{script('skills/capcut/scripts/capcut.py')}\", the cut scripts are in "
        f"\"{script('skills/cut/scripts')}\". Run each with {py_cmd()} and its full quoted path, one command per "
        "Bash call (no cd, no &&, no variables): only those, ffmpeg and ffprobe are allowed here.",
        "There is no question box on this page: never use AskUserQuestion. Everything you write shows in the job "
        "page's chat, so keep it short and plain.",
    ])


def stage_prompt(j, msgs):
    """The first message of a fresh session on a job whose edit is already written (Learn, Insert voiceover): where
    everything is, then the user's request."""
    jp = jobs.path(j["id"]).as_posix()
    ed = Path(j["edit"]).as_posix()
    J = f'{py_cmd()} "{script("lib/cca/jobs.py")}"'
    return "\n".join([
        f"Content Creator Assistant job {j['id']}: project \"{j['project']}\", recipe {j.get('recipe') or 'none'}. "
        f"The edit is already written into the copy named in {ed}/copy.txt; its plan is {ed}/capcut.json. "
        f"The job file: {jp}. The edit folder: {ed}.",
        f"Post each step as you start it: {J} step {j['id']} \"<what you are doing, a few plain words>\".",
        f"When you need the user: {J} wait {j['id']} \"<what you need>\", say it in your reply, end your turn.",
        f"Scripts: capcut.py is \"{script('skills/capcut/scripts/capcut.py')}\", recipes.py is "
        f"\"{script('lib/cca/recipes.py')}\", the cut scripts are in \"{script('skills/cut/scripts')}\". Run each "
        f"with {py_cmd()} and its full quoted path, one command per Bash call (no cd, no &&, no variables): only "
        "those, ffmpeg and ffprobe are allowed here.",
        "There is no question box on this page: never use AskUserQuestion. Everything you write shows in the job "
        "page's chat, so keep it short and plain.",
        "A later message asking to change the edit itself: the content-creator-assistant:capcut skill, section "
        f"\"Chat after the hand-over\", then {J} done {j['id']}.",
        "",
        chatfeed.chat_text(j["edit"], msgs),
    ])


def fresh(job_id, mode):
    """The job's next turn starts a new, small session (mode "learn" or "insert"), unless a runner is on the job
    right now: then the message reaches the running session as before. Returns True when it will start fresh."""
    j = jobs.get(job_id)
    if alive(j):
        return False
    j.setdefault("sessions", []).append(j["session"])
    j["session"], j["started"], j["mode"] = str(uuid.uuid4()), False, mode
    jobs.save(j)
    return True


def command(j, prompt, resume):
    cmd = claudecmd.base() + ["-p", "--model", os.environ.get("CCA_MODEL", "opus"),
                  "--plugin-dir", str(ROOT), *claudecmd.LEAN,
                  "--permission-mode", "acceptEdits",
                  "--add-dir", str(jobs.home()),
                  "--settings", json.dumps({"permissions": {"allow": allow_rules()}}),
                  "--disallowedTools", "AskUserQuestion",
                  "--output-format", "stream-json", "--verbose"]
    cmd += ["--resume", j["session"]] if resume else ["--session-id", j["session"]]
    return cmd + [prompt]


# ---------------------------------------------------------------- one runner per job

def info_path(j):
    return Path(j["edit"]) / "job" / "runner.json"


def alive(j):
    """True while a runner works on this job (its heartbeat is fresh)."""
    try:
        r = json.loads(info_path(j).read_text(encoding="utf-8"))
        return time.time() - r.get("beat", 0) < BEAT_S * 3
    except (OSError, ValueError):
        return False


def _claim(j):
    p = info_path(j)
    p.parent.mkdir(parents=True, exist_ok=True)
    with chatfeed._Lock(p.with_suffix(".lock")):
        if alive(j):
            return False
        p.write_text(json.dumps({"pid": os.getpid(), "beat": time.time()}), encoding="utf-8")
        return True


def _release(j):
    with chatfeed._Lock(info_path(j).with_suffix(".lock")):
        info_path(j).unlink(missing_ok=True)


def _beat(j, stop):
    while not stop.wait(BEAT_S):
        try:
            info_path(j).write_text(json.dumps({"pid": os.getpid(), "beat": time.time()}), encoding="utf-8")
        except OSError:
            pass


def _run_once(j, prompt, resume):
    """One claude -p turn. Returns (exit code, the result event or None)."""
    log = Path(j["edit"]) / "job" / "claude.log"
    result = None
    with open(log, "a", encoding="utf-8") as lf:
        lf.write(json.dumps({"runner": "start", "at": time.time(), "resume": resume}) + "\n")
        try:
            p = subprocess.Popen(command(j, prompt, resume), cwd=j["edit"], stdin=subprocess.DEVNULL,
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                                 errors="replace", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except OSError as e:
            lf.write(json.dumps({"runner": "error", "error": str(e)}) + "\n")
            return 127, {"is_error": True, "result": f"Could not start Claude Code: {e}"}
        other = []   # what Claude Code printed that is not an event: its error, when it fails to start
        for line in p.stdout:
            lf.write(line)
            lf.flush()
            if line.startswith("{") and '"type":"result"' in line.replace(" ", ""):
                try:
                    result = json.loads(line)
                except ValueError:
                    pass
            elif not line.startswith("{") and line.strip():
                other = (other + [line.strip()])[-3:]
        code = p.wait()
        if code and not result and other:
            result = {"is_error": True, "result": " ".join(other)}
        return code, result


def post_reply(j, res):
    """Claude's last reply on the feed. The Stop hook usually posts it, but it can run before the reply is in the
    transcript, so the turn's result event is the sure copy. Never posted twice."""
    text = ((res or {}).get("result") or "").strip()
    if not text:
        return False
    recent = {x["text"] for x in chatfeed.read_feed(j["edit"], 60) if x.get("kind") == "claude"}
    if text[:4000] in recent:
        return False
    chatfeed.feed(j["edit"], "claude", text)
    return True


def run(job_id):
    j = jobs.get(job_id)
    if not _claim(j):
        print("a runner is already on this job")
        return 0
    stop = threading.Event()
    threading.Thread(target=_beat, args=(j, stop), daemon=True).start()
    try:
        while True:
            j = jobs.get(job_id)
            if not j.get("started"):
                if (j.get("mode") or "edit") == "edit":
                    prompt = first_prompt(j)
                else:
                    msgs = chatfeed.unread(j["edit"])
                    jobs.reopen(job_id)
                    prompt = stage_prompt(j, msgs)
                resume = False
                j["started"] = True
                if j["state"] == "queued":
                    j["state"] = "working"
                jobs.save(j)
            else:
                msgs = chatfeed.unread(j["edit"])
                if not msgs:
                    break
                jobs.reopen(job_id)
                prompt, resume = chatfeed.chat_text(j["edit"], msgs), True
            code, res = _run_once(j, prompt, resume)
            if code != 0 or (res and res.get("is_error")):
                why = (res or {}).get("result") or f"Claude Code stopped (exit {code})"
                chatfeed.feed(j["edit"], "claude", f"I stopped: {str(why)[:400]}")
                jobs.wait(job_id, "Claude stopped: see the chat")
                if not chatfeed.unread(j["edit"], take=False):
                    break
                continue
            post_reply(j, res)
            jobs.settle(job_id)
    finally:
        stop.set()
        _release(j)
    # a message that came in while this runner was letting go: carry on with it
    if chatfeed.unread(jobs.get(job_id)["edit"], take=False):
        return run(job_id)
    return 0


def spawn(job_id):
    """Start a detached runner for the job (the server calls this). Nothing when one is already on it."""
    j = jobs.get(job_id)
    if alive(j):
        return False
    flags = 0
    if os.name == "nt":
        flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW
    log = open(Path(j["edit"]) / "job" / "runner.out", "a", encoding="utf-8")
    subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "run", job_id], cwd=j["edit"],
                     stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, creationflags=flags,
                     start_new_session=os.name != "nt", env=os.environ.copy())
    return True


# ---------------------------------------------------------------- demo

FAKE = r'''
import json, subprocess, sys
args = sys.argv[1:]
prompt = args[-1]
sid = args[args.index("--resume") + 1] if "--resume" in args else args[args.index("--session-id") + 1]
here = sys.argv[0].replace("fake_claude.py", "")
jp = open(here + "jobs_path.txt").read().strip()
job = open(here + "job_id.txt").read().strip()
if "--resume" not in args:
    subprocess.run([sys.executable, jp, "step", job, "Transcribing the take"], check=True)
    subprocess.run([sys.executable, jp, "done", job], check=True)
print(json.dumps({"type": "system", "subtype": "init", "session_id": sid}))
print(json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": "ok: " + prompt[-300:]}))
'''


def demo():
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        os.environ["CCA_HOME"] = str(t / "home")
        fake = t / "fake_claude.py"
        fake.write_text(FAKE, encoding="utf-8")
        (t / "jobs_path.txt").write_text(str(HERE / "jobs.py"), encoding="utf-8")
        os.environ["CCA_CLAUDE"] = json.dumps([sys.executable, str(fake)])
        j = jobs.create("Demo Talk", recipe="talking-head", choices={"go": True})
        (t / "job_id.txt").write_text(j["id"], encoding="utf-8")
        cmd = command(j, "x", False)
        assert "--session-id" in cmd and j["session"] in cmd and "--plugin-dir" in cmd
        assert any(r.startswith("Bash(") and ROOT.as_posix() in r for r in allow_rules())
        assert run(j["id"]) == 0
        j = jobs.get(j["id"])
        assert j["state"] == "done" and j["steps"][0]["text"] == "Transcribing the take", j
        assert not alive(j)
        chatfeed.say_user(j["edit"], "make the hook shorter")
        assert run(j["id"]) == 0
        j = jobs.get(j["id"])
        assert j["state"] == "done" and j["steps"][-1]["text"] == "Working on your message", j
        assert chatfeed.unread(j["edit"], take=False) == []
        log = (Path(j["edit"]) / "job" / "claude.log").read_text(encoding="utf-8")
        assert '"resume": true' in log and "make the hook shorter" in log
        replies = [x["text"] for x in chatfeed.read_feed(j["edit"]) if x["kind"] == "claude"]
        assert len(replies) == 2 and replies[0].startswith("ok: "), "each turn's reply on the feed, once"
        first = j["session"]
        assert fresh(j["id"], "learn")
        chatfeed.say_user(j["edit"], "Learn from my changes")
        assert run(j["id"]) == 0
        j = jobs.get(j["id"])
        assert j["session"] != first and j["sessions"] == [first] and j["mode"] == "learn"
        log = (Path(j["edit"]) / "job" / "claude.log").read_text(encoding="utf-8").splitlines()
        starts = [json.loads(x) for x in log if '"runner": "start"' in x]
        assert starts[-1]["resume"] is False, "a new session, not the edit's"
        assert chatfeed.unread(j["edit"], take=False) == []
        assert "Learn from my changes" in log[-1], "the user's request reached the fresh session"
        sp = stage_prompt(j, [])
        assert "copy.txt" in sp and "capcut.json" in sp and "recipes.py" in sp
        assert not post_reply(j, {"result": replies[-1]}), "never twice"
    print("runner demo ok")
    return 0


def main(argv):
    if argv[:1] == ["demo"]:
        return demo()
    if argv[:1] == ["run"] and len(argv) == 2:
        return run(argv[1])
    if argv[:1] == ["command"] and len(argv) == 2:
        j = jobs.get(argv[1])
        print(subprocess.list2cmdline(command(j, first_prompt(j), False)))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]) or 0)

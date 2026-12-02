#!/usr/bin/env python3
"""Runs one of the plugin's helper agents (agents/<name>.md: footage-scout, broll-scout, clip-builder,
clip-builder-fast, clip-reviewer) several times at once, each as its own `claude -p` with that agent's prompt, model
and tools, waits for all of them and hands back their answers. Stdlib only.

Why a script and not the Agent tool: a helper launched from the edit session runs in the background, and each one
that finishes wakes the whole session (150-210k tokens re-read) just to say "batch 3 is in". Run from one command,
the session waits once and reads one summary. The helpers themselves are the same: same prompt, model and tools.

    py fanout.py run <agent> <out_dir> <prompt-file>...   one helper per prompt file, all at once; writes
                                                           <out_dir>/<stem>.answer.txt (its last reply),
                                                           <stem>.cost.json (tokens, minutes) and <stem>.log
    py fanout.py demo                                      self-check with a stand-in for claude

Each helper starts lean (claudecmd.LEAN, no skills, no hooks), works in the edit folder, and may run only the app's
own scripts, ffmpeg and ffprobe. CCA_CLAUDE overrides the claude command.
"""
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import claudecmd  # noqa: E402

AGENTS = claudecmd.ROOT / "agents"
TIMEOUT_S = 45 * 60

RULES = """
## How to run things here

- Your working folder is {cwd}. Paths in your prompt are absolute; use them as given.
- Read files with Read (images too), find them with Glob, change them with Write and Edit.
- Bash runs only the app's own scripts, ffmpeg and ffprobe: `{py} "<full path to the script>" <args>`, one command
  per call. No cd, &&, ;, pipes, loops, cat, ls, grep or sed: they are refused. Several icons in one call:
  `motion.py icon a b c`.
- No one answers questions: decide, and say what you were unsure of in your answer.
"""


def agent_def(name):
    """(frontmatter dict, body) of agents/<name>.md."""
    text = (AGENTS / f"{name}.md").read_text(encoding="utf-8")
    if not text.startswith("---"):
        return {}, text
    head, body = text[3:].split("\n---", 1)
    meta = {}
    for line in head.strip().splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    return meta, body.lstrip("\n")


def command(name, prompt, system_file, cwd):
    meta, _ = agent_def(name)
    tools = ",".join(t.strip() for t in (meta.get("tools") or "Read").split(","))
    return claudecmd.base() + [
        "-p", "--model", meta.get("model") or "sonnet", *claudecmd.LEAN, "--disable-slash-commands",
        "--system-prompt-file", str(system_file), "--tools", tools,
        "--permission-mode", "acceptEdits", "--add-dir", str(claudecmd.ROOT),
        "--add-dir", str(Path(os.environ.get("CCA_HOME") or Path.home() / ".content-creator-assistant")),
        "--settings", json.dumps({"permissions": {"allow": claudecmd.allow_rules([t for t in tools.split(",")
                                                                                   if t != "Bash"])}}),
        "--output-format", "stream-json", "--verbose", prompt]


def last_context(ev):
    u = (ev.get("message") or {}).get("usage") or {}
    return sum(u.get(k) or 0 for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens",
                                       "output_tokens"))


def run_one(name, prompt, out_dir, stem, cwd):
    """One helper, start to end. Returns {"stem", "ok", "text", "tokens", "minutes", "error"}."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    _, body = agent_def(name)
    sysf = out / f"{stem}.system.md"
    sysf.write_text(body.rstrip() + "\n" + RULES.format(cwd=Path(cwd).as_posix(), py=claudecmd.py_cmd()),
                    encoding="utf-8")
    t0, result, tokens, other = time.time(), None, 0, []
    with open(out / f"{stem}.log", "w", encoding="utf-8") as lf:
        try:
            p = subprocess.Popen(command(name, prompt, sysf, cwd), cwd=str(cwd), stdin=subprocess.DEVNULL,
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                                 errors="replace", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except OSError as e:
            return {"stem": stem, "ok": False, "text": "", "tokens": 0, "minutes": 0, "error": str(e)}
        timer = threading.Timer(TIMEOUT_S, p.kill)
        timer.start()
        for line in p.stdout:
            lf.write(line)
            if not line.startswith("{"):
                if line.strip():
                    other = (other + [line.strip()])[-3:]
                continue
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            if ev.get("type") == "assistant" and not ev.get("parent_tool_use_id"):
                tokens = last_context(ev) or tokens
            elif ev.get("type") == "result":
                result = ev
        code = p.wait()
        timer.cancel()
    text = str((result or {}).get("result") or "").strip()
    err = None
    if code or not result or result.get("is_error"):
        err = text or " ".join(other) or f"Claude Code stopped (exit {code})"
    r = {"stem": stem, "ok": err is None, "text": text, "tokens": tokens,
         "minutes": round((time.time() - t0) / 60, 1), "error": err}
    (out / f"{stem}.answer.txt").write_text(text, encoding="utf-8")
    (out / f"{stem}.cost.json").write_text(json.dumps({"agent": name, "tokens": tokens, "minutes": r["minutes"],
                                                       "ok": r["ok"], "at": time.time()}), encoding="utf-8")
    return r


def run_all(name, items, cwd):
    """items: [{"stem", "prompt", "out_dir"}]. Every helper at once; returns their results in the same order."""
    res = [None] * len(items)

    def go(i, it):
        res[i] = run_one(name, it["prompt"], it["out_dir"], it["stem"], cwd)

    ts = [threading.Thread(target=go, args=(i, it)) for i, it in enumerate(items)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    return res


def json_answer(text, kind=list):
    """The JSON a helper answered with, even with words or a ```json fence around it; None when there is none."""
    a, z = ("[", "]") if kind is list else ("{", "}")
    try:
        v = json.loads(text[text.index(a): text.rindex(z) + 1])
    except ValueError:
        return None
    return v if isinstance(v, kind) else None


# ---------------------------------------------------------------- demo

FAKE = r'''
import json, sys, time
args = sys.argv[1:]
prompt = args[-1]
sysf = open(args[args.index("--system-prompt-file") + 1], encoding="utf-8").read()
assert "No cd" in sysf and "--tools" in args and "--disable-slash-commands" in args and "--strict-mcp-config" in args
model = args[args.index("--model") + 1]
print(json.dumps({"type": "system", "subtype": "init"}))
print(json.dumps({"type": "assistant", "message": {"usage": {"input_tokens": 5, "cache_read_input_tokens": 1000,
                  "output_tokens": 20}}}))
if "fail" in prompt:
    print(json.dumps({"type": "result", "is_error": True, "result": "usage limit"}))
else:
    print(json.dumps({"type": "result", "is_error": False, "result": "Here: [{\"n\": %d, \"model\": \"%s\"}]"
                      % (int(prompt.split()[-1]), model)}))
'''


def demo():
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        fake = t / "fake.py"
        fake.write_text(FAKE, encoding="utf-8")
        os.environ["CCA_CLAUDE"] = json.dumps([sys.executable, str(fake)])
        meta, body = agent_def("footage-scout")
        assert meta["model"] == "sonnet" and "Read" in meta["tools"] and body.startswith("You find")
        items = [{"stem": f"batch-{i}", "prompt": f"batch {i}", "out_dir": t / "scout"} for i in (1, 2)]
        items.append({"stem": "batch-3", "prompt": "fail 3", "out_dir": t / "scout"})
        res = run_all("footage-scout", items, t)
        assert [r["ok"] for r in res] == [True, True, False], res
        assert json_answer(res[1]["text"]) == [{"n": 2, "model": "sonnet"}]
        assert res[0]["tokens"] == 1025 and res[2]["error"] == "usage limit"
        c = json.loads((t / "scout" / "batch-1.cost.json").read_text(encoding="utf-8"))
        assert c["agent"] == "footage-scout" and c["tokens"] == 1025
        assert json_answer("no json here") is None and json_answer('{"id": "x"}', dict) == {"id": "x"}
        cmd = command("clip-builder", "x", t / "s.md", t)
        allow = json.loads(cmd[cmd.index("--settings") + 1])["permissions"]["allow"]
        assert "Write" in allow and "Bash" not in allow and any(a.startswith("Bash(") for a in allow)
    print("fanout demo ok")
    return 0


def main(argv):
    if argv[:1] == ["demo"]:
        return demo()
    if argv[:1] == ["run"] and len(argv) >= 4:
        name, out_dir, files = argv[1], Path(argv[2]), [Path(f) for f in argv[3:]]
        items = [{"stem": f.stem, "prompt": f.read_text(encoding="utf-8"), "out_dir": out_dir} for f in files]
        for r in run_all(name, items, out_dir):
            print(f"{r['stem']}: {'done' if r['ok'] else 'FAILED: ' + str(r['error'])[:200]} in {r['minutes']} min, "
                  f"{r['tokens'] // 1000}k tokens -> {(out_dir / (r['stem'] + '.answer.txt')).as_posix()}")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]) or 0)

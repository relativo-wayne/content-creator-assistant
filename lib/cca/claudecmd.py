#!/usr/bin/env python3
"""The claude command every run of the app starts from: the edit session (runner.py), the side runs (tasks.py), the
creator look (creator.py) and the helpers (fanout.py). Stdlib only.

Lean on purpose: only this plugin, no other installed plugins, no claude.ai connectors, no skills from the user's
own folder or account. They are not used by any job, and every one of them is re-read on every step of a session
(about 12k tokens a call), and some share a name with this plugin's own skills and agents (an older capcut, motion,
footage-scout), so a session could pick the wrong one.

    --setting-sources project,local   leaves out ~/.claude/settings.json (its enabledPlugins load the old editor)
    --strict-mcp-config               no MCP servers (Gmail, Drive, Docs...) unless --mcp-config names them

The permissions every run needs come in with --settings, which still applies. CCA_CLAUDE overrides the claude
command (a JSON list for a stand-in, as the demos use).
"""
import json
import os
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent   # the plugin folder

LEAN = ["--setting-sources", "project,local", "--strict-mcp-config"]

# Built-in tools no run of the app has ever called (0 of 487 calls across every job log, 2026-12-03): their
# definitions are still re-read on every step, about 3k tokens a call. Leaving them out changes no step a job takes.
# WebSearch is not here: the side runs (tasks.py) use it; the edit session never could (it is not in its allow list).
UNUSED_TOOLS = ["CronCreate", "CronDelete", "CronList", "DesignSync", "EnterWorktree", "ExitWorktree", "ListAgents",
                "Monitor", "NotebookEdit", "PushNotification", "RemoteTrigger", "ReportFindings", "ScheduleWakeup",
                # a claude started from inside the Claude desktop app also gets these (about 12k tokens a call)
                "Artifact", "ArtifactComments", "ArtifactData"]


def base():
    exe = os.environ.get("CCA_CLAUDE")
    return json.loads(exe) if exe and exe.startswith("[") else [exe or shutil.which("claude") or "claude"]


def py_cmd():
    return "py" if os.name == "nt" else "python3"


def allow_rules(extra=()):
    """The narrowest allow list a run needs: the app's own scripts (quoted or not, either slash), ffmpeg, ffprobe,
    and the tools named in extra (Read, Agent...)."""
    roots = {ROOT.as_posix(), str(ROOT)}
    # Windows sessions may run a command through the PowerShell tool instead of Bash, so allow both.
    shells = ("Bash", "PowerShell") if os.name == "nt" else ("Bash",)
    own = [f"{sh}({exe} {q}{r}{sep}*)" for sh in shells for exe in (py_cmd(), "python3", "python")
           for q in ('"', "") for r in roots for sep in ("/", "\\")]
    tools = [f"{sh}({t} *)" for sh in shells for t in ("ffmpeg", "ffprobe")]
    return own + tools + list(extra)

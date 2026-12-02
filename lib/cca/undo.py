#!/usr/bin/env python3
"""Undo for a stopped chat request. Stdlib only.

Before Claude starts a chat request (runner.py), snapshot() copies what the request could change:
- the edit folder (its plan, cut, words, captions, motion clips...), every file up to 25 MB, and a list of all of
  them, so files the request adds can be told apart. Left out: job/ (the chat, the queue, this snapshot), post/,
  vo/script.md and brief.md (side runs that write while a request runs, and never because of one);
- the AI-edit copy in CapCut (copy.txt names it): every .json file in its project folder.

When the user stops the request, restore() puts both back and deletes the edit-folder files the request added. A
media file over 25 MB the request changed cannot be put back: restore() names it. CapCut open: nothing is
written (CapCut saves over the project when it closes), the snapshot stays and pending() says so, and the page's
Undo now runs restore() again once CapCut is closed. A request that ends normally drops its snapshot (discard()).

    <edit>/job/undo/manifest.json   {"id", "at", "text", "copy", "edit": {rel: [size, mtime]}, "copy_files": [rel]}
    <edit>/job/undo/edit/<rel>, <edit>/job/undo/copy/<rel>   the copies
    <edit>/job/undo/pending         CapCut was open when the user stopped: Undo now is waiting

    py undo.py demo   self-check
"""
import filecmp
import json
import os
import shutil
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent.parent / "skills" / "capcut" / "scripts"))

MAX = 25 << 20
SKIP_DIRS = {"job", "post"}
SKIP_FILES = {"vo/script.md", "brief.md"}


def _dir(edit):
    return Path(edit) / "job" / "undo"


def _files(root):
    """{rel: path} of the edit folder's files a request could change."""
    out = {}
    for p in Path(root).rglob("*"):
        rel = p.relative_to(root).as_posix()
        if rel.split("/")[0] in SKIP_DIRS or rel in SKIP_FILES or not p.is_file():
            continue
        out[rel] = p
    return out


def _copy_dir(edit):
    """The AI-edit copy's CapCut project folder, or None."""
    try:
        name = (Path(edit) / "copy.txt").read_text(encoding="utf-8").strip()
    except OSError:
        return None, None
    import capcut
    d = capcut.drafts_root() / name
    return (name, d) if d.is_dir() else (name, None)


def snapshot(edit, mid, text=""):
    """Copy what a request could change, before it starts. Replaces the last snapshot (unless one waits for Undo
    now: then nothing is taken, and pending() keeps the queue still)."""
    u = _dir(edit)
    if pending(edit):
        return False
    shutil.rmtree(u, ignore_errors=True)
    (u / "edit").mkdir(parents=True)
    man = {"id": mid, "at": round(time.time(), 2), "text": text[:300], "edit": {}, "copy": None, "copy_files": []}
    man["dirs"] = [d.relative_to(edit).as_posix() for d in Path(edit).rglob("*") if d.is_dir()]
    for rel, p in _files(edit).items():
        st = p.stat()
        man["edit"][rel] = [st.st_size, st.st_mtime]
        if st.st_size <= MAX:
            dst = u / "edit" / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, dst)
    name, cd = _copy_dir(edit)
    if cd:
        man["copy"] = name
        for p in cd.rglob("*.json"):
            rel = p.relative_to(cd).as_posix()
            dst = u / "copy" / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, dst)
            man["copy_files"].append(rel)
    (u / "manifest.json").write_text(json.dumps(man), encoding="utf-8")
    return True


def manifest(edit):
    try:
        return json.loads((_dir(edit) / "manifest.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def pending(edit):
    """True while a stopped request waits for CapCut to close before its undo."""
    return (_dir(edit) / "pending").exists()


def discard(edit):
    """The request ended normally: its snapshot is not needed."""
    if not pending(edit):
        shutil.rmtree(_dir(edit), ignore_errors=True)


def restore(edit, capcut_open=None):
    """Put the edit folder and the AI-edit copy back as they were at snapshot(). Returns
    {"ok", "capcut_open", "restored", "removed", "kept": [rel of big files that changed and could not go back]}."""
    u, man = _dir(edit), manifest(edit)
    if not man:
        (u / "pending").unlink(missing_ok=True)
        return {"ok": False, "none": True, "restored": 0, "removed": 0, "kept": []}
    if capcut_open is None:
        import capcut
        capcut_open = capcut.capcut_running()
    if capcut_open:
        (u / "pending").write_text(str(time.time()), encoding="utf-8")
        return {"ok": False, "capcut_open": True, "restored": 0, "removed": 0, "kept": []}
    restored = removed = 0
    kept = []
    now = _files(edit)
    for rel, p in now.items():   # added by the request
        if rel not in man["edit"]:
            p.unlink(missing_ok=True)
            removed += 1
    for rel, (size, mtime) in man["edit"].items():
        src, dst = u / "edit" / rel, Path(edit) / rel
        if src.exists():
            if not dst.exists() or not filecmp.cmp(src, dst, shallow=False):
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dst)
                restored += 1
        elif not dst.exists() or dst.stat().st_size != size or abs(dst.stat().st_mtime - mtime) > 1:
            kept.append(rel)
    for d in sorted((p for p in Path(edit).rglob("*") if p.is_dir()), key=lambda p: -len(p.parts)):
        rel = d.relative_to(edit).as_posix()
        if rel.split("/")[0] not in SKIP_DIRS and rel not in man.get("dirs", []) and not any(d.iterdir()):
            d.rmdir()   # an empty folder the request made
    if man.get("copy"):
        import capcut
        cd = capcut.drafts_root() / man["copy"]
        if cd.is_dir():
            for p in cd.rglob("*.json"):   # a project file the request added (CapCut's other files stay)
                if p.relative_to(cd).as_posix() not in man["copy_files"]:
                    p.unlink(missing_ok=True)
                    removed += 1
            for rel in man["copy_files"]:
                src, dst = u / "copy" / rel, cd / rel
                if not dst.exists() or not filecmp.cmp(src, dst, shallow=False):
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src, dst)
                    restored += 1
    shutil.rmtree(u, ignore_errors=True)
    return {"ok": True, "capcut_open": False, "restored": restored, "removed": removed, "kept": kept}


def demo():
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        os.environ["CAPCUT_DRAFTS"] = str(t / "drafts")
        edit, cd = t / "edit", t / "drafts" / "Talk - AI edit"
        (edit / "job").mkdir(parents=True)
        (edit / "motion" / "01").mkdir(parents=True)
        cd.mkdir(parents=True)
        (edit / "copy.txt").write_text("Talk - AI edit", encoding="utf-8")
        (edit / "capcut.json").write_text('{"pops": 1}', encoding="utf-8")
        (edit / "motion" / "01" / "clip.mp4").write_bytes(b"v1")
        (edit / "job" / "feed.jsonl").write_text("x", encoding="utf-8")
        (cd / "draft_content.json").write_text('{"tracks": []}', encoding="utf-8")
        (cd / "draft_cover.jpg").write_bytes(b"jpg")
        assert snapshot(edit, "m1", "louder music") and manifest(edit)["copy"] == "Talk - AI edit"
        # the request: changes the plan, adds a clip and a project file, rewrites the copy, writes the chat
        (edit / "capcut.json").write_text('{"pops": 9}', encoding="utf-8")
        (edit / "motion" / "02").mkdir()
        (edit / "motion" / "02" / "clip.mp4").write_bytes(b"new")
        (edit / "vo").mkdir()
        (edit / "vo" / "script.md").write_text("side run", encoding="utf-8")
        (cd / "draft_content.json").write_text('{"tracks": [1]}', encoding="utf-8")
        (cd / "draft_extra.json").write_text("{}", encoding="utf-8")
        (edit / "job" / "feed.jsonl").write_text("xy", encoding="utf-8")
        r = restore(edit, capcut_open=True)
        assert not r["ok"] and pending(edit) and (cd / "draft_content.json").read_text() == '{"tracks": [1]}'
        assert not snapshot(edit, "m2"), "a waiting undo is never replaced"
        r = restore(edit, capcut_open=False)
        assert r["ok"] and not pending(edit) and r["kept"] == [], r
        assert (edit / "capcut.json").read_text() == '{"pops": 1}'
        assert not (edit / "motion" / "02").exists() and (edit / "motion" / "01" / "clip.mp4").read_bytes() == b"v1"
        assert (cd / "draft_content.json").read_text() == '{"tracks": []}' and not (cd / "draft_extra.json").exists()
        assert (cd / "draft_cover.jpg").exists(), "CapCut's own files stay"
        assert (edit / "vo" / "script.md").read_text() == "side run" and (edit / "job" / "feed.jsonl").read_text() == "xy"
        assert not _dir(edit).exists() and restore(edit)["none"]
        assert snapshot(edit, "m3") and _dir(edit).exists()
        discard(edit)
        assert not _dir(edit).exists()
    print("undo demo ok")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["demo"]:
        sys.exit(demo())
    print(__doc__)

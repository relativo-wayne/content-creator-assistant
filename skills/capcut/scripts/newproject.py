#!/usr/bin/env python3
"""A new CapCut project from a pile of clips and photos, made without opening CapCut. Stdlib plus ffprobe.

    py newproject.py new "<name>" <file|folder>... [--aspect 9:16|16:9] [--template "<project>"]
    py newproject.py demo          self-check on a throwaway drafts folder

How CapCut 9.x keeps a project (one folder per project in its drafts folder):
    draft_content.json, template-2.tmp     the timeline (plain JSON), kept twice
    Timelines/project.json                 the project's timelines; main_timeline_id names the one CapCut opens
    Timelines/<id>/draft_content.json      that timeline again (and template-2.tmp, template.tmp)
    draft_meta_info.json                   name, id, folder, times, and the media panel (draft_materials, type 0)
    draft_virtual_store.json               which media items sit at the top of the media panel
    draft_settings, timeline_layout.json, draft_biz_config.json, common_attachment/...   small side files
And the drafts folder's root_meta_info.json lists every project CapCut shows on its home screen.

A new project is built from a real project already on this computer (the newest plain-JSON one, or --template):
its side files are copied, its ids replaced, its timeline emptied, and its media panel filled with the new files.
So the files carry the exact version numbers and fields this CapCut writes. The template project itself is only
read. CapCut must be closed: it rewrites root_meta_info.json when it quits.
"""
import copy
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import capcut  # noqa: E402

VIDEO_EXT = (".mp4", ".mov", ".m4v", ".mkv", ".avi", ".mts")
IMAGE_EXT = (".jpg", ".jpeg", ".png", ".webp", ".heic")
PHOTO_US = 5_000_000          # CapCut gives a photo 5 s in the media panel
EMPTY_DIRS = ("Resources", "adjust_mask", "matting", "qr_upload", "smart_crop", "subdraft")
BAD_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


def clean_name(name):
    n = BAD_CHARS.sub(" ", str(name or "")).strip().strip(".")
    return re.sub(r"\s+", " ", n)[:80]


def gather(paths):
    """Every video and photo named, a folder's own files in name order (not its subfolders)."""
    out = []
    for p in paths:
        p = Path(str(p).strip().strip('"'))
        if p.is_dir():
            out += sorted(x for x in p.iterdir() if x.is_file() and x.suffix.lower() in VIDEO_EXT + IMAGE_EXT)
        elif p.is_file() and p.suffix.lower() in VIDEO_EXT + IMAGE_EXT:
            out.append(p)
    seen, uniq = set(), []
    for p in out:
        k = str(p.resolve()).lower()
        if k not in seen:
            seen.add(k)
            uniq.append(p.resolve())
    return uniq


def image_size(path):
    try:
        out = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                                  "stream=width,height", "-of", "json", str(path)]))
        s = out["streams"][0]
        return s["width"], s["height"]
    except (subprocess.CalledProcessError, OSError, ValueError, KeyError, IndexError):
        return 0, 0


def media_item(path, now_s, now_us):
    path = Path(path)
    is_video = path.suffix.lower() in VIDEO_EXT
    if is_video:
        try:
            dur, w, h = capcut.probe(path)
        except (subprocess.CalledProcessError, OSError, ValueError, KeyError):
            sys.exit(f"ERROR: {path.name} could not be read as a video")
        rough = {"duration": dur, "start": 0}
    else:
        (w, h), dur, rough = image_size(path), PHOTO_US, {"duration": -1, "start": -1}
    made = int(path.stat().st_mtime)
    return {"ai_group_type": "", "create_time": made, "duration": dur, "enter_from": 0, "extra_info": path.name,
            "file_Path": path.as_posix(), "height": h, "id": str(capcut.uuid.uuid4()), "import_time": now_s,
            "import_time_ms": now_us, "item_source": 1, "material_color_tag": "", "md5": "",
            "metetype": "video" if is_video else "photo", "roughcut_time_range": rough,
            "sub_time_range": {"duration": -1, "start": -1}, "type": 0, "width": w}


def pick_template(name=None):
    """The project to copy the scaffold from: the one named, else the newest original (not an AI edit copy) whose
    timeline is plain JSON and has Timelines/project.json."""
    root = capcut.drafts_root()
    if name:
        cands = [root / name]
    else:
        cands = sorted((d for d in root.iterdir() if d.is_dir() and not re.search(r" - AI edit( \d+)?$", d.name)),
                       key=lambda d: os.path.getmtime(d / "draft_content.json") if (d / "draft_content.json").exists() else 0,
                       reverse=True)
    for d in cands:
        pj = d / "Timelines" / "project.json"
        try:
            tl = capcut.load(pj)["main_timeline_id"]
            capcut.load(d / "draft_content.json")
            capcut.load(d / "draft_meta_info.json")
            if (d / "Timelines" / tl).is_dir():
                return d, tl, capcut.load(pj).get("id") or tl
        except (OSError, ValueError, KeyError):
            continue
    sys.exit("ERROR: no CapCut project to start from: make one project in CapCut first (any project, even empty)")


def empty_timeline(d, tl_id, tall):
    """A template's timeline with nothing on it: no tracks, every material list empty, the new canvas."""
    d = copy.deepcopy(d)
    d["id"] = tl_id
    d["tracks"], d["duration"] = [], 0
    d["materials"] = {k: ([] if isinstance(v, list) else v) for k, v in (d.get("materials") or {}).items()}
    if isinstance(d.get("keyframes"), dict):
        d["keyframes"] = {k: ([] if isinstance(v, list) else v) for k, v in d["keyframes"].items()}
    for k in ("relationships", "keyframe_graph_list"):
        if isinstance(d.get(k), list):
            d[k] = []
    d["name"], d["create_time"], d["update_time"] = "", 0, 0
    d["static_cover_image_path"] = ""
    d["canvas_config"] = {**(d.get("canvas_config") or {}), "ratio": "original",
                          "width": 1080 if tall else 1920, "height": 1920 if tall else 1080}
    return d


def cover(src, out):
    """A first frame for CapCut's home screen (a photo when there is no video). Optional: a failure leaves none."""
    try:
        subprocess.run(["ffmpeg", "-v", "error", "-ss", "0.5" if src.suffix.lower() in VIDEO_EXT else "0", "-i",
                        str(src), "-frames:v", "1", "-vf", "scale=360:-2", "-y", str(out)], check=True, timeout=60)
        return out.exists()
    except (subprocess.SubprocessError, OSError):
        return False


def new_project(name, paths, aspect="9:16", template=None):
    """Make the project; returns its name (" 2", " 3" added when the name is taken)."""
    if capcut.capcut_running():
        sys.exit("ERROR: CapCut is open. Close it first: CapCut saves over its project list when it quits.")
    base = clean_name(name)
    if not base:
        sys.exit("ERROR: the project needs a name")
    files = gather(paths)
    if not files:
        sys.exit("ERROR: no videos or photos in what was given")
    root = capcut.drafts_root()
    src, old_tl, old_pid = pick_template(template)
    dst_name, n = base, 2
    while (root / dst_name).exists():
        dst_name, n = f"{base} {n}", n + 1
    dst = root / dst_name
    tall = aspect != "16:9"
    now_us = int(time.time() * 1_000_000)
    now_s = now_us // 1_000_000
    tl_id, pid, draft_id = capcut.uid(), capcut.uid(), capcut.uid()
    items = [media_item(p, now_s, now_us) for p in files]   # probe first: a bad file stops before anything is made

    def keep(rel):
        """The template's side files that are copied: small ones at the top, in common_attachment and the timeline."""
        parts = rel.parts
        if rel.suffix == ".bak" or rel.name in ("draft_cover.jpg", "key_value.json"):
            return False
        if len(parts) == 1:
            return True
        if parts[0] == "common_attachment" and len(parts) == 2:
            return True
        if parts[0] == "Timelines" and (len(parts) == 2 or (parts[1] == old_tl and (
                len(parts) == 3 or (parts[2] == "common_attachment" and len(parts) == 4)))):
            return True
        return False

    tmp = root / f".{dst_name}.making"
    if tmp.exists():
        shutil.rmtree(tmp)
    try:
        for f in src.rglob("*"):
            rel = f.relative_to(src)
            if f.is_dir():
                if rel.parts[0] in EMPTY_DIRS or rel.parts[0] == "common_attachment" or (
                        rel.parts[0] == "Timelines" and len(rel.parts) <= 3):
                    (tmp / str(rel).replace(old_tl, tl_id)).mkdir(parents=True, exist_ok=True)
                continue
            if not keep(rel):
                continue
            out = tmp / str(rel).replace(old_tl, tl_id)
            out.parent.mkdir(parents=True, exist_ok=True)
            if f.suffix in (".json", ".tmp") or f.name in ("draft_settings",):
                text = f.read_text(encoding="utf-8", errors="replace").replace(old_tl, tl_id).replace(old_pid, pid)
                out.write_text(text, encoding="utf-8")
            else:
                shutil.copy2(f, out)
        (tmp / "key_value.json").write_text("{}", encoding="utf-8")

        # the timeline, empty, in every place CapCut keeps it
        tl = empty_timeline(capcut.load(src / "draft_content.json"), tl_id, tall)
        for rel in ("draft_content.json", "template-2.tmp", f"Timelines/{tl_id}/draft_content.json",
                    f"Timelines/{tl_id}/template-2.tmp", f"Timelines/{tl_id}/template.tmp"):
            (tmp / rel).parent.mkdir(parents=True, exist_ok=True)
            capcut.save(tmp / rel, tl)
        pj = capcut.load(src / "Timelines" / "project.json")
        pj.update(id=pid, main_timeline_id=tl_id, create_time=now_us, update_time=now_us,
                  timelines=[{"create_time": now_us, "id": tl_id, "is_marked_delete": False, "name": "Timeline 01",
                              "update_time": now_us}])
        capcut.save(tmp / "Timelines" / "project.json", pj)
        (tmp / "draft_settings").write_text(f"[General]\ndraft_create_time={now_s}\ndraft_last_edit_time={now_s}\n"
                                            "real_edit_seconds=0\nreal_edit_keys=0\n", encoding="utf-8")

        # the media panel
        fwd = dst.as_posix()
        meta = capcut.load(src / "draft_meta_info.json")
        groups = meta.get("draft_materials") or [{"type": 0, "value": []}]
        for g in groups:
            g["value"] = items if g.get("type") == 0 else []
        if not any(g.get("type") == 0 for g in groups):
            groups.insert(0, {"type": 0, "value": items})
        meta.update(draft_materials=groups, draft_name=dst_name, draft_id=draft_id, draft_fold_path=fwd,
                    draft_root_path=str(root), draft_cover="draft_cover.jpg", tm_draft_create=now_us,
                    tm_draft_modified=now_us, tm_duration=0, draft_timeline_materials_size_=0,
                    draft_need_rename_folder=False, draft_segment_extra_info=[], draft_materials_copied_info=[],
                    draft_is_invisible=False, tm_draft_removed=0)
        capcut.save(tmp / "draft_meta_info.json", meta)
        vs = capcut.load(src / "draft_virtual_store.json") if (src / "draft_virtual_store.json").exists() else {}
        stores = vs.get("draft_virtual_store") or []
        for s in stores:
            if s.get("type") == 1:
                s["value"] = [{"child_id": x["id"], "parent_id": ""} for x in items]
        if not any(s.get("type") == 1 for s in stores):
            stores.append({"type": 1, "value": [{"child_id": x["id"], "parent_id": ""} for x in items]})
        vs.update(draft_materials=[], draft_virtual_store=stores)
        capcut.save(tmp / "draft_virtual_store.json", vs)
        first = next((p for p in files if p.suffix.lower() in VIDEO_EXT), files[0])
        if cover(first, tmp / "draft_cover.jpg"):
            shutil.copy2(tmp / "draft_cover.jpg", tmp / "Timelines" / tl_id / "draft_cover.jpg")
        os.replace(tmp, dst)
    except BaseException:
        shutil.rmtree(tmp, ignore_errors=True)
        raise

    # CapCut's project list: the template's own entry as the model, else the fields CapCut 9 writes
    rp = root / "root_meta_info.json"
    if rp.exists():
        if not (root / "root_meta_info.json.before-ai-edit").exists():
            shutil.copy2(rp, root / "root_meta_info.json.before-ai-edit")
        r = capcut.load(rp)
    else:
        r = {"all_draft_store": [], "draft_ids": 0, "root_path": root.as_posix()}
    store = r.setdefault("all_draft_store", [])
    model = next((x for x in store if x.get("draft_fold_path", "").rstrip("/\\").endswith("/" + src.name)), None) or (
        store[0] if store else {})
    e = copy.deepcopy(model)
    e.update(draft_name=dst_name, draft_id=draft_id, draft_fold_path=fwd, draft_cover=fwd + "/draft_cover.jpg",
             draft_json_file=fwd + "/draft_content.json", draft_root_path=root.as_posix(), tm_draft_create=now_us,
             tm_draft_modified=now_us, tm_duration=0, draft_timeline_materials_size=0, tm_draft_removed=0,
             draft_is_invisible=False, cloud_draft_sync=False, draft_cloud_last_action_download=False,
             tm_draft_cloud_completed="", tm_draft_cloud_entry_id=-1, tm_draft_cloud_modified=0)
    store.insert(0, e)
    if isinstance(r.get("draft_ids"), int):
        r["draft_ids"] += 1
    capcut.save(rp, r)
    print(f"{dst_name}  ({len(items)} files: {sum(x['metetype'] == 'video' for x in items)} videos, "
          f"{sum(x['metetype'] == 'photo' for x in items)} photos; made from '{src.name}')")
    return dst_name


def demo():
    if not shutil.which("ffmpeg"):
        print("demo skipped: no ffmpeg")
        return 0
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        root = t / "drafts"
        os.environ["CAPCUT_DRAFTS"] = str(root)
        clips = t / "My trip"
        clips.mkdir()
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=s=108x192:d=2:r=30", "-y",
                        str(clips / "a.mp4")], check=True)
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=s=200x100:d=1", "-frames:v", "1", "-y",
                        str(clips / "b.png")], check=True)
        (clips / "notes.txt").write_text("not media", encoding="utf-8")
        # a template shaped like a CapCut 9 project, with a clip on its timeline and an old cover
        tpl, old = root / "Old", "OLD-TL-1"
        (tpl / "Timelines" / old / "common_attachment").mkdir(parents=True)
        (tpl / "Resources" / "videoAlg").mkdir(parents=True)
        (tpl / "Resources" / "videoAlg" / "big.bin").write_bytes(b"x" * 10)
        (tpl / "common_attachment").mkdir()
        full = {"id": old, "version": 360000, "new_version": "195.0.0", "duration": 9, "canvas_config": {
            "ratio": "original", "width": 1920, "height": 1080, "background": None},
            "tracks": [{"type": "video", "segments": [{"id": "s"}]}], "materials": {"videos": [{"id": "v"}], "texts": []},
            "keyframes": {"videos": [{"id": "k"}]}, "relationships": [{"id": "r"}], "platform": {"os": "windows"}}
        for rel in ("draft_content.json", "template-2.tmp", f"Timelines/{old}/draft_content.json",
                    f"Timelines/{old}/template-2.tmp"):
            capcut.save(tpl / rel, full)
        capcut.save(tpl / "Timelines" / "project.json", {"id": "OLD-P", "main_timeline_id": old, "timelines": []})
        capcut.save(tpl / "timeline_layout.json", {"dockItems": [{"timelineIds": [old]}]})
        capcut.save(tpl / "draft_meta_info.json", {"draft_name": "Old", "draft_id": "OLD-D", "draft_materials": [
            {"type": 0, "value": [{"file_Path": "C:/x.mp4", "id": "m"}]}, {"type": 1, "value": []}]})
        capcut.save(tpl / "draft_virtual_store.json", {"draft_materials": [], "draft_virtual_store": [
            {"type": 0, "value": []}, {"type": 1, "value": [{"child_id": "m", "parent_id": ""}]}]})
        (tpl / "draft_cover.jpg").write_bytes(b"old")
        (tpl / "key_value.json").write_text('{"session":"old"}', encoding="utf-8")
        (tpl / "draft_content.json.bak").write_text("{}", encoding="utf-8")
        capcut.save(root / "root_meta_info.json", {"all_draft_store": [{"draft_name": "Old", "draft_fold_path":
                                                                        tpl.as_posix(), "streaming_edit_draft_ready": True}],
                                                   "draft_ids": 3, "root_path": root.as_posix()})
        before = {p: p.read_bytes() for p in tpl.rglob("*") if p.is_file()}

        name = new_project('My "trip": day 1', [clips], aspect="9:16")
        assert name == "My trip day 1", name
        d = root / name
        pj = capcut.load(d / "Timelines" / "project.json")
        tl = pj["main_timeline_id"]
        assert tl != old and pj["id"] != "OLD-P" and (d / "Timelines" / tl).is_dir()
        assert not (d / "Timelines" / old).exists() and old not in (d / "timeline_layout.json").read_text()
        for rel in ("draft_content.json", "template-2.tmp", f"Timelines/{tl}/draft_content.json"):
            c = capcut.load(d / rel)
            assert c["tracks"] == [] and c["materials"]["videos"] == [] and c["keyframes"]["videos"] == [], rel
            assert c["canvas_config"]["height"] == 1920 and c["id"] == tl and c["version"] == 360000
        meta = capcut.load(d / "draft_meta_info.json")
        got = meta["draft_materials"][0]["value"]
        assert [x["metetype"] for x in got] == ["video", "photo"], got
        assert got[0]["duration"] > 1_900_000 and got[0]["height"] == 192 and got[1]["width"] == 200
        assert meta["draft_name"] == name and meta["draft_fold_path"] == d.as_posix() and meta["draft_id"] != "OLD-D"
        vs = capcut.load(d / "draft_virtual_store.json")["draft_virtual_store"]
        assert [x["child_id"] for x in vs[1]["value"]] == [x["id"] for x in got]
        assert not (d / "Resources" / "videoAlg" / "big.bin").exists() and (d / "Resources" / "videoAlg").is_dir()
        assert (d / "key_value.json").read_text() == "{}" and not (d / "draft_content.json.bak").exists()
        assert (d / "draft_cover.jpg").read_bytes() != b"old"
        r = capcut.load(root / "root_meta_info.json")
        assert r["all_draft_store"][0]["draft_name"] == name and r["draft_ids"] == 4 and len(r["all_draft_store"]) == 2
        assert (root / "root_meta_info.json.before-ai-edit").exists()
        assert before == {p: p.read_bytes() for p in tpl.rglob("*") if p.is_file()}, "the template is only read"
        # it reads as a project to the rest of the bridge (the edit job's starting point)
        assert [Path(x["file_Path"]).name for x in capcut.media_entries(d)] == ["a.mp4", "b.png"]
        assert capcut.copy_project(name) == name + " - AI edit"
        # the same name again gets a number; a wide project gets a wide canvas
        n2 = new_project('My "trip": day 1', [clips / "a.mp4"], aspect="16:9")
        assert n2 == "My trip day 1 2" and capcut.load(root / n2 / "draft_content.json")["canvas_config"]["width"] == 1920
        try:
            new_project("Empty", [clips / "notes.txt"])
            raise AssertionError("made a project with no media")
        except SystemExit as e:
            assert "no videos or photos" in str(e)
        assert not (root / "Empty").exists() and not list(root.glob(".*.making"))
    print("demo ok")
    return 0


def main(argv):
    if not argv or argv[0] not in ("new", "demo"):
        print(__doc__)
        return 2
    if argv[0] == "demo":
        return demo()
    rest = argv[1:]
    aspect = rest.pop(rest.index("--aspect") + 1) if "--aspect" in rest else "9:16"
    template = rest.pop(rest.index("--template") + 1) if "--template" in rest else None
    rest = [x for x in rest if x not in ("--aspect", "--template")]
    if len(rest) < 2:
        print(__doc__)
        return 2
    new_project(rest[0], rest[1:], aspect, template)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]) or 0)

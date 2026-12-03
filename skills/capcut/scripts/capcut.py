#!/usr/bin/env python3
"""Write an edit straight into a CapCut desktop project: cuts, captions, text cards, b-roll, motion clips, music
and sounds, every one an ordinary editable CapCut layer. CapCut must be closed while it writes.

    python3 capcut.py doctor                         CapCut found, closed, projects readable (plain JSON)
    python3 capcut.py projects                       the user's projects, newest first
    python3 capcut.py media <project>                the project's media panel (main take and b-roll)
    python3 capcut.py sounds                         music and sounds saved in the user's projects (CapCut's cache)
    python3 capcut.py copy <project>                 "<project> - AI edit": the copy every write goes to
    python3 capcut.py new "<name>" <file|folder>... [--aspect 9:16|16:9]   a new project with these clips and photos
                                                 in its media panel, listed in CapCut, made without opening CapCut
                                                 (newproject.py)
    python3 capcut.py sheets <out_dir> <file|folder>... [--step S]   contact sheets, one frame every S s (10), true
                                                 shape; prints one line, lists them in <out_dir>/sheets.txt
    python3 capcut.py footage <project> <edit_dir> [--no-transcribe] [--no-scout] [--batch N]
                                                 no take: everything the plan needs from the project's videos, in
                                                 one command (several minutes: run it in the background):
                                                 footage.json (every video still on disk, oldest shot first),
                                                 transcripts/ (every clip with sound, one model load; <stem>.txt to
                                                 read) and speech.md (who says what in which clip), contact sheets
                                                 every 3 s in footage/, the scout batches (scout/batch-N.md, N clips
                                                 each, 15) and the footage-scout helpers, all at once, merged into
                                                 scouts.json and scouts.md (one line a moment, numbered m1, m2...).
                                                 The brief the scouts get: scout-brief.md, else the job's notes.
    python3 capcut.py scout <edit_dir>               the footage-scout helpers again, only for batches with no answer
    python3 capcut.py broll <edit_dir> <file|folder>...   b-roll for a talking-head cut: contact sheets of the
                                                 videos (photos go in as they are) and the broll-scout helper on
                                                 paper-edit.md -> broll-picks.json
    python3 capcut.py assemble <edit_dir>         selects.json (picked moments in story order: {"m": 12} takes
                                                 scouts.json's m12, "from"/"to" beside it override) -> decisions.json,
                                                 words.json (speech inside the picks, on the cut's clock; clips that
                                                 are only noise left out) and cut.md (each moment's cut time, clip,
                                                 what it shows and says). A pick past its clip's end moves back inside.
    python3 capcut.py voiceover <project> <edit_dir> [--script F]   the voiceover the user recorded and trimmed in the
                                                 project, as one file (<edit_dir>/vo/voiceover.wav) and its words
                                                 (words.json): the clock every shot and cue of the edit is built on
    python3 capcut.py write <project> <edit_dir>     rebuild the copy's timeline from the edit (see below)
    python3 capcut.py learn <project> <edit_dir>     what the user retouched by hand in a written copy (font, sizes,
                                                 colours, places, volumes, card length) -> their house style
    python3 capcut.py check <project>                tracks, overlaps, links and files
    python3 capcut.py demo                           self-check on a throwaway project

write reads, from <edit_dir> (the project's edit folder):
    decisions.json   kept source ranges (skills/cut/scripts/cut.py build, or assemble); a range with "file" is from that clip, else the plan's main
    words.json       the kept words on the cut's clock, for captions and cues (may be empty: no one talks)
    capcut.json      the plan, written after the user approves it (references/plan.md)
    motion/<id>/     passed animation clips, placed as cards (TODO phase 3 rewrites the animation step)
Every write rebuilds the whole timeline from these, so it is safe to run again after any change. The house style
(capcut-style.json in the app's data folder, written by learn) sits under capcut.json: the plan's own keys win.

CAPCUT_DRAFTS overrides where projects live, CCA_HOME the app's data folder (the demo uses both).
"""
import copy, glob, json, os, re, shutil, subprocess, sys, tempfile, time, uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMPLATES = HERE / "templates.json"
FPS = 30
FRAME = 1_000_000 / FPS
SUFFIX = " - AI edit"
OURS = ("ai-overlays", "ai-sfx", "ai-pops", "ai-music", "ai-voiceover", "ai-cta")


def drafts_root():
    if os.environ.get("CAPCUT_DRAFTS"):
        return Path(os.environ["CAPCUT_DRAFTS"])
    if os.name == "nt":
        return Path(os.environ.get("LOCALAPPDATA", "")) / "CapCut" / "User Data" / "Projects" / "com.lveditor.draft"
    return Path.home() / "Movies" / "CapCut" / "User Data" / "Projects" / "com.lveditor.draft"


def apps_dir():
    if os.name == "nt":
        return Path(os.environ.get("LOCALAPPDATA", "")) / "CapCut" / "Apps"
    return Path("/Applications/CapCut.app/Contents/Resources")


def uid():
    return str(uuid.uuid4()).upper()


# 9:16 text cards: the share of the frame's width a line takes is about (char units) x size x scale x TEXT_K,
# measured on the user's own resize (their CTA "sa 4.5% na ready?" at size 8, scale 1.752 spans 0.645 of the width).
# No line may span more than FIT_W: inside the 80% safe zone with a margin.
TEXT_K, FIT_W = 0.00323, 0.72


def text_width(text, size, scale, k=TEXT_K):
    """The widest line's share of the frame width, roughly: caps and digits wide, spaces and dots narrow."""
    def units(line):
        return sum(0.45 if ch in " .,:;!?'" else 1.15 if ch.isupper() or ch.isdigit() or ch in "%#&@" else 0.95
                   for ch in line)
    return max(units(x) for x in str(text).split(chr(10))) * size * scale * k


def us(sec):
    """Seconds -> microseconds on a 30 fps frame (CapCut's clock)."""
    return int(round(round(sec * 1_000_000 / FRAME) * FRAME))


def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def save(p, d):
    with open(p, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, separators=(",", ":"))


def capcut_running():
    if os.environ.get("CAPCUT_DRAFTS"):
        return False
    try:
        if os.name == "nt":
            out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq CapCut.exe"], capture_output=True, text=True).stdout
            return "CapCut.exe" in out
        return subprocess.run(["pgrep", "-x", "CapCut"], capture_output=True).returncode == 0
    except OSError:
        return False


END_HOLD = 0.25  # s of the take kept after the video's last line, when the take is quiet there (the user held the
                 # skit's last line to 38.53: the cut's own end 38.30 plus this)


def quiet_after(path, at, most, floor=-35):
    """How far past `at` (s) the media stays quiet (under floor dB), up to `most` and the media's end, 0.08 s short
    of any sound: the ending's held beat never reaches into more speech."""
    try:
        room = min(most, probe(path)[0] / 1e6 - at)
        if room <= 0.05:
            return 0.0
        r = subprocess.run(["ffmpeg", "-v", "info", "-nostats", "-ss", f"{at:.3f}", "-t", f"{room + 0.25:.3f}", "-i", str(path),
                            "-vn", "-af", f"silencedetect=noise={floor}dB:d=0.05", "-f", "null", "-"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
    except (OSError, subprocess.CalledProcessError, ValueError, KeyError):
        return 0.0
    st = [max(0.0, float(x)) for x in re.findall(r"silence_start: (-?[\d.]+)", r.stderr)]
    en = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r.stderr)]
    if not st or st[0] > 0.08:
        return 0.0                       # sound right away: no hold
    for i, e in enumerate(en):           # sound = a stretch above the floor of 0.15 s or more (a room click is not)
        nxt = st[i + 1] if i + 1 < len(st) else room + 0.25   # (it looks 0.25 s past the hold for what comes next)
        if nxt - e >= 0.15 or (i + 1 == len(st) and e < room + 0.2):
            return max(0.0, min(room, e - 0.08))
    return room                          # quiet to the end of the window


def probe(path):
    """(duration µs, displayed width, displayed height): width and height swapped when the file is tagged rotated
    (phone and DJI footage stores 1920x1440 plus a rotation for a vertical shot)."""
    out = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-print_format", "json", "-show_streams",
                                              "-show_format", str(path)]))
    dur = int(float(out["format"]["duration"]) * 1_000_000)
    v = next((s for s in out["streams"] if s["codec_type"] == "video"), None)
    if not v:
        return dur, 0, 0
    rot = abs(int(next((sd.get("rotation", 0) for sd in v.get("side_data_list", []) if "rotation" in sd), 0)))
    w, h = v["width"], v["height"]
    return (dur, h, w) if rot in (90, 270) else (dur, w, h)


def project_dir(name):
    d = drafts_root() / name
    if not (d / "draft_content.json").exists():
        sys.exit(f"ERROR: no CapCut project '{name}' in {drafts_root()} (capcut.py projects lists them)")
    return d


def read_draft(d):
    try:
        return load(d / "draft_content.json")
    except ValueError:
        sys.exit("ERROR: this project's draft_content.json is not plain JSON: this CapCut version encrypts its "
                 "projects, so they cannot be written. An older CapCut (9.x) keeps them readable.")


def timeline_files(d):
    """Every copy of the timeline CapCut keeps: the project's and the main timeline's (CapCut 9+)."""
    files = [d / "draft_content.json", d / "template-2.tmp"]
    pj = d / "Timelines" / "project.json"
    if pj.exists():
        tl = load(pj).get("main_timeline_id")
        if tl and (d / "Timelines" / tl).is_dir():
            files += [d / "Timelines" / tl / "draft_content.json", d / "Timelines" / tl / "template-2.tmp"]
    return files


def media_entries(d):
    meta = load(d / "draft_meta_info.json")
    return [v for g in meta.get("draft_materials", []) for v in g.get("value", []) if v.get("file_Path")]


def font_name(path):
    """A font file's own name (its full name, else family and style) from its name table, or ""."""
    import struct
    try:
        data = Path(path).read_bytes()
        n = struct.unpack(">H", data[4:6])[0]
        recs = {data[12 + 16 * i: 16 + 16 * i]: struct.unpack(">II", data[20 + 16 * i: 28 + 16 * i]) for i in range(n)}
        off, _ = recs[b"name"]
        count, so = struct.unpack(">HH", data[off + 2: off + 6])
        got = {}
        for i in range(count):
            pid, eid, lid, nid, ln, o = struct.unpack(">HHHHHH", data[off + 6 + 12 * i: off + 18 + 12 * i])
            if nid in (1, 2, 4) and pid in (0, 1, 3) and (nid, pid == 1) not in got:
                raw = data[off + so + o: off + so + o + ln]
                got[(nid, pid == 1)] = raw.decode("latin-1" if pid == 1 else "utf-16-be", "replace").strip()
        pick = lambda nid: got.get((nid, False)) or got.get((nid, True)) or ""
        return pick(4) or " ".join(x for x in (pick(1), pick(2)) if x and x != "Regular")
    except (OSError, KeyError, struct.error, IndexError):
        return ""


def library_fonts():
    """Every font CapCut has downloaded (User Data/Cache/effect/<id>/<hash>/font.ttf), by name: [{"id", "path",
    "title"}], the shape the house style's "font" takes. A title CapCut wrote into a project wins over the file's own
    name; CapCut's system font comes first."""
    ud = drafts_root().parent.parent
    titled = {}
    for p in drafts_root().glob("*/draft_content.json"):
        try:
            for t in load(p)["materials"].get("texts", []):
                for f in t.get("fonts") or []:
                    if f.get("resource_id") and f.get("title"):
                        titled[f["resource_id"]] = f["title"]
        except (ValueError, KeyError, OSError):
            continue
    out, seen = [], set()
    sysf = system_font()
    if sysf["path"]:
        out.append({"id": "", "path": sysf["path"], "title": "CapCut system font"})
    for f in sorted((ud / "Cache" / "effect").glob("*/*/*")):
        if f.suffix.lower() not in (".ttf", ".otf"):
            continue
        rid = f.parent.parent.name
        title = titled.get(rid) or font_name(f)
        if title and rid not in seen:
            seen.add(rid)
            out.append({"id": rid, "path": f.as_posix(), "title": title})
    return out


def library_audio():
    """Every audio material saved in the user's projects, by name: CapCut's cached music and sounds."""
    out = {}
    for p in sorted(drafts_root().glob("*/draft_content.json"), key=os.path.getmtime, reverse=True):
        try:
            for a in load(p)["materials"].get("audios", []):
                if a.get("name") and a.get("path") and os.path.exists(a["path"]):
                    out.setdefault(a["name"], a)
        except (ValueError, KeyError, OSError):
            continue
    return out


def system_font():
    fonts = sorted(apps_dir().glob("*/Resources/Font/SystemFont/en.ttf"))
    return {"id": "", "path": fonts[-1].as_posix() if fonts else ""}


SAFE_W = 0.8              # 9:16: an overlay at most 80% of the frame wide (864 of 1080 px), never edge to edge
SAFE_Y = (-0.3, 0.45)     # 9:16: overlay centre kept between the bottom caption/UI band and the top bar
SAFE_WIDE = 0.8           # 16:9: an overlay's edges stay inside the middle 80% of the frame (10% clear on every side)


def app_home():
    """The app's own data folder (house style, per-project state): CCA_HOME, else ~/.content-creator-assistant."""
    return Path(os.environ.get("CCA_HOME") or Path.home() / ".content-creator-assistant")


CARRY = ("capcut-style.json", "taste.md", "taste.json")   # read once from the earlier editor, then owned here


def carry_over():
    """First run: the house style and taste rules from the earlier editor's data folder (~/.ai-video-editor, or
    CCA_CARRY_FROM) become this app's own. Never overwrites a file this app already has. Skipped when CCA_HOME is set
    (a demo or test home) unless CCA_CARRY_FROM names a folder. Returns the names copied."""
    src = os.environ.get("CCA_CARRY_FROM")
    if not src:
        if os.environ.get("CCA_HOME"):
            return []
        src = Path.home() / ".ai-video-editor"
    src, done = Path(src), []
    for n in CARRY:
        if (src / n).exists() and not (app_home() / n).exists():
            app_home().mkdir(parents=True, exist_ok=True)
            shutil.copy2(src / n, app_home() / n)
            done.append(n)
    return done


def recipes_mod():
    sys.path.insert(0, str(HERE.parents[2] / "lib" / "cca"))
    import recipes
    return recipes


def fanout_mod():
    sys.path.insert(0, str(HERE.parents[2] / "lib" / "cca"))
    import fanout
    return fanout


def transcribe_mod():
    sys.path.insert(0, str(HERE.parents[1] / "cut" / "scripts"))
    import transcribe
    return transcribe


def cut_mod():
    sys.path.insert(0, str(HERE.parents[1] / "cut" / "scripts"))
    import cut
    return cut


def whole_words(a, z, tw, end):
    """A pick's edges moved off the middle of a word: a start inside one goes back to just before it, an end inside
    one runs on past it (never into the next word, never past the clip). Each edge moves 0.6 s at most: a word timed
    longer than that is mostly the transcriber stretching it over a pause. tw: the clip's words, in order."""
    a0, z0 = a, z
    for n, w in enumerate(tw):
        if w["start"] < a0 < w["end"] - 0.02:
            a = max(tw[n - 1]["end"] if n else 0.0, round(w["start"] - 0.05, 3), round(a0 - 0.6, 3))
        if w["start"] + 0.02 < z0 < w["end"]:
            nxt = tw[n + 1]["start"] - 0.02 if n + 1 < len(tw) else end
            z = min(max(round(w["end"] + 0.12, 3), w["end"]), max(nxt, w["end"]), end, round(z0 + 0.6, 3))
    return a, z


def cut_restarts(a, z, said):
    """A pick [a, z] with its restarts cut out: [(from, to)] source ranges, and what went [(phrase, at)] (at: seconds
    into the pick). said: the clip's words inside the pick. Each join cuts mid-pause: half the pause before a first
    try (0.25 s at most) and half the one before the try that stays (0.15 s at most), so no word loses its edge."""
    out, cur, gone = [], a, []
    for i, j, k in cut_mod().restarts(said):
        prev = said[i - 1]["end"]
        t0 = prev + min(0.25, max(0.0, said[i]["start"] - prev) / 2) if i else a
        t1 = said[j]["start"] - min(0.15, max(0.0, said[j]["start"] - said[j - 1]["end"]) / 2)
        if t0 > cur:
            out.append((cur, t0))
        cur = t1
        gone.append((" ".join(w["text"] for w in said[i:i + k]), round(said[j]["start"] - a, 1)))
    out.append((cur, z))
    return [(x, y) for x, y in out if y - x >= 2 / FPS], gone


def job_notes(ed):
    """The user's notes on the job that made this edit folder ("" when there is none)."""
    try:
        jid = load(Path(ed) / "job" / "job-id.json")["id"]
        return load(app_home() / "jobs" / f"{jid}.json").get("notes") or ""
    except (OSError, ValueError, KeyError):
        return ""


def recipe_of(ed, plan=None):
    """The recipe an edit was made with: capcut.json's "recipe", else the job that made the edit folder, else None."""
    if plan and plan.get("recipe"):
        return plan["recipe"]
    try:
        jid = load(Path(ed) / "job" / "job-id.json")["id"]
        return load(app_home() / "jobs" / f"{jid}.json").get("recipe")
    except (OSError, ValueError, KeyError):
        return None


def house(recipe=None):
    """The house style a write starts from: the recipe's own (recipes/<id>.json, learned from its edits), else the
    shared one (capcut-style.json, carried over from the earlier editor on first run); {} when there is none."""
    carry_over()
    if recipe:
        st = recipes_mod().style(recipe)
        if st is not None:
            return st
    p = app_home() / "capcut-style.json"
    return load(p) if p.exists() else {}


def capcut_font(h):
    """(the style's font, the text material's font fields): the house font while CapCut still has it cached, else
    CapCut's system font."""
    f = h.get("font") or {}
    if not (f.get("path") and os.path.exists(f["path"])):
        return system_font(), {}
    fid = f.get("id", "")
    return {"id": fid, "path": f["path"]}, {
        "font_path": f["path"], "font_resource_id": fid,
        "fonts": [{"id": uid(), "resource_id": fid, "effect_id": fid, "path": f["path"], "title": f.get("title", ""),
                   "third_resource_id": "", "category_id": "", "category_name": "", "source_platform": 1,
                   "team_id": "", "file_uri": "", "request_id": ""}]}


# ---------------------------------------------------------------- commands

def doctor():
    root = drafts_root()
    ok = root.is_dir()
    print(f"projects   {'ok' if ok else 'MISSING'}  {root}")
    vers = sorted(p.name for p in apps_dir().glob("*") if p.is_dir()) if apps_dir().exists() else []
    print(f"capcut     {vers[-1] if vers else 'version unknown'}")
    print(f"running    {'YES: close CapCut before a write' if capcut_running() else 'no'}")
    if not ok:
        return 1
    plain = bad = 0
    for p in root.glob("*/draft_content.json"):
        try:
            load(p); plain += 1
        except ValueError:
            bad += 1
    print(f"readable   {plain} plain JSON, {bad} unreadable" + (" (encrypted: this CapCut cannot be written)" if bad and not plain else ""))
    made = load(TEMPLATES)["made_from"]
    print(f"templates  made from draft version {made.get('draft_version')} ({made.get('new_version')})")
    print(f"ffprobe    {'ok' if shutil.which('ffprobe') else 'MISSING (install ffmpeg)'}")
    got = carry_over()
    hs = app_home() / "capcut-style.json"
    print(f"house      {'carried over now: ' + ', '.join(got) if got else ('ok' if hs.exists() else 'none yet (defaults)')}  {hs}")
    tm = app_home() / "taste.md"
    print(f"taste      {'ok' if tm.exists() else 'none yet'}  {tm}")
    return 0 if plain else 1


def projects():
    rows = []
    for d in drafts_root().glob("*"):
        if (d / "draft_content.json").exists():
            try:
                n = sum(len(t["segments"]) for t in load(d / "draft_content.json")["tracks"] if t["type"] == "video")
            except (ValueError, KeyError):
                n = "?"
            rows.append((os.path.getmtime(d / "draft_content.json"), d.name, n, len(media_entries(d)) if (d / "draft_meta_info.json").exists() else 0))
    for mt, name, n, media in sorted(rows, reverse=True):
        print(f"{time.strftime('%Y-%m-%d %H:%M', time.localtime(mt))}  {name:<40} clips {n:<4} media {media}")


def media(name):
    for v in media_entries(project_dir(name)):
        p = v["file_Path"]
        print(f"{v.get('metetype', '?'):<6} {v.get('duration', 0) / 1e6:7.1f}s  {'ok ' if os.path.exists(p) else 'MISSING'} {p}")


def sounds():
    for name, a in library_audio().items():
        print(f"{a.get('type', ''):<6} {a.get('duration', 0) / 1e6:6.1f}s  {name}")


def copy_project(name):
    src = project_dir(name)
    base = name + SUFFIX
    dst_name = base
    n = 2
    while (drafts_root() / dst_name).exists():
        dst_name, n = f"{base} {n}", n + 1
    dst = drafts_root() / dst_name
    shutil.copytree(src, dst)
    now, new_id, fwd = int(time.time() * 1_000_000), uid(), dst.as_posix()
    meta = load(dst / "draft_meta_info.json")
    meta.update(draft_name=dst_name, draft_id=new_id, draft_fold_path=fwd, tm_draft_create=now, tm_draft_modified=now)
    save(dst / "draft_meta_info.json", meta)
    rp = drafts_root() / "root_meta_info.json"
    if rp.exists():
        if not (drafts_root() / "root_meta_info.json.before-ai-edit").exists():
            shutil.copy2(rp, drafts_root() / "root_meta_info.json.before-ai-edit")
        r = load(rp)
        old = next((x for x in r.get("all_draft_store", []) if x.get("draft_name") == name), None)
        if old:
            e = copy.deepcopy(old)
            e.update(draft_name=dst_name, draft_id=new_id, draft_fold_path=fwd, draft_cover=fwd + "/draft_cover.jpg",
                     draft_json_file=fwd + "/draft_content.json", tm_draft_create=now, tm_draft_modified=now)
            r["all_draft_store"].insert(0, e)
            save(rp, r)
    print(dst_name)
    return dst_name


def sheet_tag(path):
    return re.sub(r"[^\w-]", "_", Path(path).stem)


def sheets(out_dir, sources, step=10, cols=8, rows=6, long=240):
    """Contact sheets of every video in sources, the frames made several at a time. Writes <out_dir>/sheets.txt
    (sheet, source file, size, the seconds it covers: one sheet a line) and prints one summary line.
    Returns [(sheet, source file)]."""
    from concurrent.futures import ThreadPoolExecutor
    out = Path(out_dir); (out / "frames").mkdir(parents=True, exist_ok=True)
    font = "C\\:/Windows/Fonts/arial.ttf" if os.name == "nt" else "/System/Library/Fonts/Helvetica.ttc"
    files = []
    for s in sources:
        p = Path(s)
        files += sorted(x for x in p.iterdir() if x.suffix.lower() in (".mp4", ".mov", ".m4v")) if p.is_dir() else [p]
    plan, grab = [], []
    for f in files:
        dur, w, h = probe(f)
        tw, th = (long, int(long * h / w) // 2 * 2) if w >= h else (int(long * w / h) // 2 * 2, long)
        tag = sheet_tag(f)
        frames = []
        for t in range(0, max(1, int(dur / 1e6)), step):
            fp = out / "frames" / f"{tag}_{t:05d}.jpg"
            if not fp.exists():
                grab.append(["ffmpeg", "-v", "error", "-ss", str(t), "-i", str(f), "-frames:v", "1", "-vf",
                             f"scale={tw}:{th},drawtext=fontfile='{font}':text='{t // 60}\\:{t % 60:02d}':x=4:y=4:"
                             "fontsize=18:fontcolor=yellow:box=1:boxcolor=black@0.7", "-y", str(fp)])
            frames.append(fp)
        plan.append((f, w, h, tw, th, tag, frames))
    workers = min(8, os.cpu_count() or 4)
    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(lambda a: subprocess.run(a, check=True), grab))
    per, jobs_, rows_out = cols * rows, [], []
    for f, w, h, tw, th, tag, frames in plan:
        for i in range(0, len(frames), per):
            part = frames[i:i + per]
            sheet = out / f"sheet_{tag}_{i // per + 1}.jpg"
            args = ["ffmpeg", "-v", "error"] + [a for p in part for a in ("-i", str(p))]
            layout = "|".join(f"{k % cols * tw}_{k // cols * th}" for k in range(len(part)))
            args += ["-filter_complex", "".join(f"[{k}:v]" for k in range(len(part))) + f"xstack=inputs={len(part)}:layout={layout}:fill=black"
                     if len(part) > 1 else "null", "-y", str(sheet)]
            jobs_.append(args)
            rows_out.append((sheet, f, f"{sheet.name}\t{Path(f).as_posix()}\t{w}x{h}\tframes {i * step}-{(i + len(part) - 1) * step}s"))
    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(lambda a: subprocess.run(a, check=True), jobs_))
    (out / "sheets.txt").write_text("".join(r[2] + "\n" for r in rows_out), encoding="utf-8")
    print(f"{len(rows_out)} contact sheets of {len(files)} videos, a frame every {step} s -> {out.as_posix()} "
          f"(listed in sheets.txt)")
    return [(r[0], r[1]) for r in rows_out]


def shot_time(path):
    """When a clip was shot: the file's creation_time tag, else a DJI/phone name stamp (20261102014304), else mtime."""
    try:
        out = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", str(path)]))
        t = out["format"].get("tags", {}).get("creation_time")
        if t:
            return t[:19].replace("T", " ")
    except (subprocess.CalledProcessError, ValueError, OSError):
        pass
    m = re.search(r"(20\d{2})(\d{2})(\d{2})_?(\d{2})(\d{2})(\d{2})", Path(path).stem)
    if m:
        return "{}-{}-{} {}:{}:{}".format(*m.groups())
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(os.path.getmtime(path)))


def footage(name, edit_dir, transcribe=True, scout_too=True, size=15, step=3):
    """Everything the plan needs from a footage-only project: footage.json, the transcripts and speech.md, the
    contact sheets, the scout batches and the scouts' moments (scouts.json, scouts.md). One summary line each."""
    code = footage_list(name, edit_dir)
    if code:
        return code
    ed = Path(edit_dir)
    rows = load(ed / "footage.json")
    if transcribe:
        t = transcribe_mod().batch(ed / "transcripts", [r["path"] for r in rows])
        if t:
            return t
        speech_md(ed, rows)
    sheets(ed / "footage", [r["path"] for r in rows], step=step)
    batches(ed, rows, size)
    return scout(ed) if scout_too else 0


def footage_list(name, edit_dir):
    """Every video in the project's media panel that is still on disk, oldest shot first, ties by file name."""
    ed = Path(edit_dir); ed.mkdir(parents=True, exist_ok=True)
    rows = []
    for v in media_entries(project_dir(name)):
        f = v["file_Path"]
        if v.get("metetype") != "video" or not os.path.exists(f):
            continue
        dur, w, h = probe(f)
        rows.append({"path": f, "shot": shot_time(f), "duration": round(dur / 1e6, 2), "width": w, "height": h})
    rows.sort(key=lambda r: (r["shot"], Path(r["path"]).name))
    save(ed / "footage.json", rows)
    total = sum(r["duration"] for r in rows)
    print(f"{len(rows)} videos, {total / 60:.1f} min, {rows[0]['shot'] if rows else '-'} to {rows[-1]['shot'] if rows else '-'} -> {ed / 'footage.json'}")
    return 0 if rows else 1


def noise_index(ed):
    """{clip stem: True} for clips whose transcript is only noise (transcripts/index.json)."""
    idx = load(Path(ed) / "transcripts" / "index.json") if (Path(ed) / "transcripts" / "index.json").exists() else {}
    return {k: bool(v.get("noise")) for k, v in idx.items()}


def speech_md(ed, rows):
    """speech.md: every clip someone talks in, in shot order, its phrases with their seconds in the clip. What the
    plan reads instead of the transcripts themselves."""
    ed = Path(ed)
    noise = noise_index(ed)
    out, quiet = ["# Who says what (clip seconds)", ""], []
    for r in rows:
        stem = Path(r["path"]).stem
        tf = ed / "transcripts" / f"{stem}.txt"
        if noise.get(stem):
            quiet.append(stem)
            continue
        if not tf.exists():
            continue
        out += [f"## {stem} ({r['duration']:.1f} s)", tf.read_text(encoding="utf-8").rstrip(), ""]
    if quiet:
        out += ["Only noise (wind, crowd, another language), left out of captions: " + ", ".join(quiet), ""]
    (ed / "speech.md").write_text("\n".join(out), encoding="utf-8")
    print(f"speech.md: {sum(1 for x in out if x.startswith('## '))} clips with someone talking -> {(ed / 'speech.md').as_posix()}")


CATALOG_COLS = ("time", "location", "description", "best_moments", "mood", "people", "quality", "notes")


def catalog_index(ed):
    """The user's clip catalog (catalog.csv from the job): {file name, lowercased: one short line of what the clip
    shows}. A row is found by any cell that names a clip file (its renamed or its original name). Columns the
    catalog does not have are skipped; a catalog with none of CATALOG_COLS gives every other cell."""
    import csv, io
    p = Path(ed) / "catalog.csv"
    if not p.exists():
        return {}
    out = {}
    for row in csv.DictReader(io.StringIO(p.read_text(encoding="utf-8-sig", errors="replace"))):
        row = {(k or "").strip().lower(): (v or "").strip() for k, v in row.items() if k}
        names = [v for v in row.values() if re.search(r"\.(mp4|mov|m4v|mkv|avi|mts|jpe?g|png|heic)$", v, re.I)]
        keep = [f"{k}: {row[k]}" for k in CATALOG_COLS if row.get(k)] or \
               [f"{k}: {v}" for k, v in row.items() if v and v not in names and k not in ("preview", "used_in")]
        line = "; ".join(keep)[:400]
        for n in names:
            out[Path(n).name.lower()] = line
    return out


def scout_brief(ed):
    p = Path(ed) / "scout-brief.md"
    return (p.read_text(encoding="utf-8").strip() if p.exists() else "") or job_notes(ed).strip() or "(no brief)"


def batches(ed, rows, size=15):
    """scout/batch-N.md: one footage-scout prompt per batch of about `size` clips, in shot order, each clip with its
    sheets and transcript named, so a scout never has to look for them."""
    ed = Path(ed)
    d = ed / "scout"
    d.mkdir(parents=True, exist_ok=True)
    for old in d.glob("batch-*"):   # new batches: the answers to the old ones no longer fit
        old.unlink()
    listed = {}
    sl = ed / "footage" / "sheets.txt"
    for line in (sl.read_text(encoding="utf-8").splitlines() if sl.exists() else []):
        sheet, src = line.split("\t")[:2]
        listed.setdefault(src, []).append(sheet)
    noise = noise_index(ed)
    n = max(1, round(len(rows) / size))
    per = -(-len(rows) // n)
    brief = scout_brief(ed)
    cat = catalog_index(ed)
    for b in range(n):
        part = rows[b * per:(b + 1) * per]
        lines = [f"SHEETS = {(ed / 'footage').as_posix()}", f"TRANSCRIPTS = {(ed / 'transcripts').as_posix()}", "",
                 "CLIPS (this batch, in the order shot: path | seconds | its sheets | its transcript):"]
        for r in part:
            p = Path(r["path"]).as_posix()
            stem = Path(r["path"]).stem
            tf = ed / "transcripts" / f"{stem}.txt"
            talk = "no one talking" if not tf.exists() or noise.get(stem) else f"{stem}.txt"
            lines.append(f"- {p} | {r['duration']:.1f} | {', '.join(listed.get(p, [])) or 'no sheet'} | {talk}")
            if cat.get(Path(p).name.lower()):
                lines.append(f"  the user's catalog: {cat[Path(p).name.lower()]}")
        lines += ["", "BRIEF:", brief]
        if cat:
            lines += ["", "The user's catalog lines are their own notes on a clip (where, what, best moments): trust "
                      "them for place names and people, and check the seconds against the sheets."]
        (d / f"batch-{b + 1}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{n} scout batches of about {per} clips -> {d.as_posix()}")


def clip_lengths(ed):
    return {r["path"]: r["duration"] for r in (load(Path(ed) / "footage.json") if (Path(ed) / "footage.json").exists() else [])}


def scout(edit_dir):
    """The footage-scout helpers, all at once, for every batch with no answer yet; then scouts.json and scouts.md
    from every answer."""
    ed = Path(edit_dir)
    d = ed / "scout"
    files = sorted(d.glob("batch-*.md"), key=lambda p: int(p.stem.split("-")[1]))
    if not files:
        sys.exit("ERROR: no scout/batch-N.md: run footage first")
    fo = fanout_mod()
    todo = [p for p in files if fo.json_answer((d / f"{p.stem}.answer.txt").read_text(encoding="utf-8")
                                               if (d / f"{p.stem}.answer.txt").exists() else "") is None]
    if todo:
        res = fo.run_all("footage-scout", [{"stem": p.stem, "prompt": p.read_text(encoding="utf-8"), "out_dir": d}
                                           for p in todo], ed)
        for r in res:
            print(f"{r['stem']}: {'done' if r['ok'] else 'FAILED: ' + str(r['error'])[:200]} in {r['minutes']} min")
    lengths, moments, missing = clip_lengths(ed), [], []
    for p in files:
        a = d / f"{p.stem}.answer.txt"
        got = fo.json_answer(a.read_text(encoding="utf-8")) if a.exists() else None
        if got is None:
            missing.append(p.stem)
            continue
        for x in got:
            if not isinstance(x, dict) or not x.get("file"):
                continue
            fr, to = float(x.get("from", 0)), float(x.get("to", 0))
            dur = lengths.get(Path(x["file"]).as_posix())
            if dur and to > dur:
                fr, to = max(0.0, fr - (to - dur)), dur
            moments.append({"m": len(moments) + 1, "file": Path(x["file"]).as_posix(), "from": round(fr, 2),
                            "to": round(to, 2), "score": x.get("score"), "shows": x.get("shows", ""),
                            "says": x.get("says", "")})
    save(ed / "scouts.json", moments)
    md = ["# The scouts' moments (clip seconds). Pick them in selects.json by number: {\"m\": 12}", "",
          "m | clip | from-to | score | shows | says"]
    md += [f"m{x['m']} | {Path(x['file']).stem} | {x['from']:.1f}-{x['to']:.1f} | {x['score']} | {x['shows']} | {x['says']}"
           for x in moments]
    (ed / "scouts.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    top = sum(1 for x in moments if x.get("score") == 3)
    print(f"{len(moments)} moments ({top} score 3) from {len(files) - len(missing)} of {len(files)} batches -> "
          f"{(ed / 'scouts.md').as_posix()}" + (f". No answer from {', '.join(missing)}: run scout again" if missing else ""))
    return 1 if missing else 0


def broll(edit_dir, sources):
    """B-roll for a talking-head cut: sheets of the videos (photos and screenshots go in as they are) and one
    broll-scout on paper-edit.md -> broll-picks.json."""
    ed = Path(edit_dir)
    if not (ed / "paper-edit.md").exists():
        sys.exit("ERROR: no paper-edit.md: build the cut first")
    vids, imgs = [], []
    for s_ in sources:
        p = Path(s_)
        for x in (sorted(p.iterdir()) if p.is_dir() else [p]):
            ext = x.suffix.lower()
            if ext in (".mp4", ".mov", ".m4v"):
                vids.append(x)
            elif ext in (".png", ".jpg", ".jpeg", ".webp"):
                imgs.append(x)
    made = sheets(ed / "broll", vids) if vids else []
    by = {}
    for sh, src in made:
        by.setdefault(Path(src).as_posix(), []).append(sh.name)
    lines = [f"SHEETS = {(ed / 'broll').as_posix()}", "", "FILES (path | its sheets):"]
    cat = catalog_index(ed)
    lines += [f"- {v.as_posix()} | {', '.join(by.get(v.as_posix(), []))}"
              + (f" | the user's catalog: {cat[v.name.lower()]}" if cat.get(v.name.lower()) else "") for v in vids]
    if imgs:
        lines += ["", "IMAGES (open each directly; second is 0):"] + [f"- {i.as_posix()}" for i in imgs]
    lines += ["", f"LINES = {(ed / 'paper-edit.md').as_posix()}"]
    notes = job_notes(ed).strip()
    if notes:
        lines += ["", "NOTES:", notes]
    d = ed / "broll"
    d.mkdir(parents=True, exist_ok=True)
    fo = fanout_mod()
    r = fo.run_all("broll-scout", [{"stem": "scout", "prompt": "\n".join(lines) + "\n", "out_dir": d}], ed)[0]
    picks = fo.json_answer(r["text"])
    if picks is None:
        print(f"FAILED: the b-roll scout gave no picks ({str(r['error'] or r['text'])[:200]}); see {(d / 'scout.log').as_posix()}")
        return 1
    save(ed / "broll-picks.json", picks)
    print(f"{len(picks)} b-roll picks ({sum(1 for p in picks if p.get('known_person'))} with a known person) from "
          f"{len(vids)} videos and {len(imgs)} images in {r['minutes']} min -> {(ed / 'broll-picks.json').as_posix()}")
    return 0


def assemble(edit_dir):
    """selects.json [{"file", "from", "to"}] in story order -> decisions.json [{"file", "start", "end"}] and words.json:
    each clip's transcript (transcripts/<stem>.json, word timings) inside its range, moved onto the cut's clock.
    A pick's edge inside a word moves to that word's edge (whole_words), and a restart inside a pick ("mag-isa lang
    ako mag-isa lang ako") loses its first try (cut_restarts), unless the pick says "repeat_ok": true."""
    ed = Path(edit_dir)
    sel = load(ed / "selects.json")
    scouted = {x["m"]: x for x in load(ed / "scouts.json")} if (ed / "scouts.json").exists() else {}
    noise = noise_index(ed)
    keeps, words, pos, rows, moved, lengths, edged, caught = [], [], 0.0, [], [], {}, 0, []
    for s in sel:
        if "m" in s:
            base = scouted.get(int(str(s["m"]).lstrip("m")))
            if not base:
                sys.exit(f"ERROR: no moment m{s['m']} in scouts.json")
            s = {**base, **{k: v for k, v in s.items() if k != "m"}, "m": base["m"]}
        a, z = float(s["from"]), float(s["to"])
        if z - a < 1 / FPS:
            sys.exit(f"ERROR: a select of {Path(s['file']).name} is empty ({a}-{z})")
        if s["file"] not in lengths:
            lengths[s["file"]] = probe(s["file"])[0] / 1e6 - 0.05
        if z > lengths[s["file"]]:   # a scout's guess past the clip's end: the same length, ending at the end
            end = lengths[s["file"]]
            a, z = max(0.0, round(a - (z - end), 2)), round(end, 2)
            moved.append(Path(s["file"]).stem)
        tp = ed / "transcripts" / f"{Path(s['file']).stem}.json"
        tw = [w for w in load(tp) if w.get("type", "word") == "word"] \
            if tp.exists() and not noise.get(Path(s["file"]).stem) else []
        if tw:
            a2, z2 = whole_words(a, z, tw, lengths[s["file"]])
            edged += (a2, z2) != (a, z)
            a, z = a2, z2
        inside = [w for w in tw if w["start"] >= a and w["end"] <= z]
        parts, gone = cut_restarts(a, z, inside) if inside and not s.get("repeat_ok") else ([(a, z)], [])
        caught += [(Path(s["file"]).stem, ph, round(pos + at, 1)) for ph, at in gone]
        at0, said = pos, []
        for x, y in parts:
            keeps.append({"file": s["file"], "start": round(x, 3), "end": round(y, 3)})
            for w in inside:
                if w["start"] >= x - 1e-6 and w["end"] <= y + 1e-6:
                    words.append(dict(w, start=round(w["start"] - x + pos, 3), end=round(w["end"] - x + pos, 3)))
                    said.append(w["text"])
            pos += y - x
        rows.append(f"{int(at0 // 60)}:{at0 % 60:04.1f} | {pos - at0:.1f} s | {('m' + str(s['m'])) if s.get('m') else '-'} | "
                    f"{Path(s['file']).stem} | {s.get('shows', '')} | {' '.join(said)}")
    save(ed / "decisions.json", keeps)
    save(ed / "words.json", words)
    (ed / "cut.md").write_text(f"# The cut: {len(keeps)} moments, {pos / 60:.1f} min (cut time | length | moment | "
                               "clip | shows | says)\n\n" + "\n".join(rows) + "\n", encoding="utf-8")
    print(f"{len(keeps)} moments, {pos / 60:.1f} min, {len(words)} spoken words -> decisions.json, words.json, cut.md"
          + (f"; moved back inside their clip's end: {', '.join(moved)}" if moved else "")
          + (f"; {edged} pick edge(s) moved off the middle of a word" if edged else ""))
    for stem, ph, at in caught:
        print(f"  restart cut in {stem}: \"{ph}\", said again at {int(at // 60)}:{at % 60:04.1f} (said twice on purpose: "
              "\"repeat_ok\": true on that pick)")
    return 0


# ---------------------------------------------------------------- write

class Builder:
    def __init__(self, d):
        self.T = load(TEMPLATES)
        self.d = d
        self.m = d["materials"]

    def _refs(self, kind):
        out = []
        for e in self.T[kind]["extras"]:
            x = dict(copy.deepcopy(e["material"]), id=uid())
            self.m.setdefault(e["kind"], []).append(x)
            out.append(x["id"])
        return out

    def video(self, path, src_start, start, end, scale=1.0, x=0.0, y=0.0, volume=1.0, render_index=0, local_id=""):
        dur, w, h = probe(path)
        mat = copy.deepcopy(self.T["video"]["material"])
        mat.update(id=uid(), unique_id=uuid.uuid4().hex, path=Path(path).as_posix(), duration=dur, width=w, height=h,
                   material_name=Path(path).name, local_material_id=local_id, has_audio=volume > 0)
        self.m.setdefault("videos", []).append(mat)
        seg = copy.deepcopy(self.T["video"]["segment"])
        length = min(us(end) - us(start), dur - us(src_start))
        seg.update(id=uid(), material_id=mat["id"], extra_material_refs=self._refs("video"), keyframe_refs=[],
                   source_timerange={"start": us(src_start), "duration": length},
                   target_timerange={"start": us(start), "duration": length}, volume=volume, last_nonzero_volume=1.0,
                   render_index=render_index, speed=1.0)
        seg["clip"].update(scale={"x": scale, "y": scale}, transform={"x": x, "y": y})
        return seg

    def text(self, kind, start, end, content, extra, y, scale, render_index):
        mat = copy.deepcopy(self.T[kind]["material"])
        mat.update(extra, id=uid(), content=content)
        self.m.setdefault("texts", []).append(mat)
        seg = copy.deepcopy(self.T[kind]["segment"])
        seg.update(id=uid(), material_id=mat["id"], extra_material_refs=self._refs(kind),
                   target_timerange={"start": us(start), "duration": us(end) - us(start)}, render_index=render_index)
        seg["clip"].update(scale={"x": scale, "y": scale}, transform={"x": 0.0, "y": y})
        return seg

    def audio(self, material, at, length, volume, track_index):
        mat = dict(copy.deepcopy(material), id=uid())
        self.m.setdefault("audios", []).append(mat)
        seg = copy.deepcopy(self.T["audio"]["segment"])
        seg.update(id=uid(), material_id=mat["id"], extra_material_refs=self._refs("audio"), volume=volume,
                   source_timerange={"start": 0, "duration": length},
                   target_timerange={"start": us(at), "duration": length}, track_render_index=track_index)
        return seg


def rgb(hexc):
    return [int(hexc[i:i + 2], 16) / 255 for i in (1, 3, 5)]


def hexc(c):
    return "#%02x%02x%02x" % tuple(round(float(x) * 255) for x in c[:3])


def median(xs):
    xs = sorted(xs)
    return xs[len(xs) // 2] if xs else None


def mode(xs):
    return max(xs, key=xs.count) if xs else None


def style(text, fill, size, font, stroke=None, bold=False, italic=False):
    s = {"fill": {"alpha": 1.0, "content": {"render_type": "solid", "solid": {"alpha": 1.0, "color": rgb(fill)}}},
         "font": font, "size": size, "useLetterColor": True, "range": [0, len(text)]}
    if bold:
        s["bold"] = True
    if italic:
        s["italic"] = True
    if stroke:
        s["strokes"] = [{"content": {"render_type": "solid", "solid": {"alpha": 1.0, "color": rgb(stroke[0])}}, "width": stroke[1]}]
    return json.dumps({"styles": [s], "text": text}, ensure_ascii=False)


def norm(w):
    return re.sub(r"[^\w-]", "", w.lower())


def caption_lines(words, max_words=4, max_chars=22, gap=0.3):
    """The cut's words a few at a time, never across a sentence end, a comma or a pause."""
    lines, cur = [], []
    for w in words:
        if cur and (len(cur) >= max_words or w["start"] - cur[-1]["end"] > gap
                    or len(" ".join(x["text"] for x in cur + [w])) > max_chars):
            lines.append(cur); cur = []
        cur.append(w)
        if re.search(r"[.?!,]$|--$", w["text"]):
            lines.append(cur); cur = []
    return lines + ([cur] if cur else [])


def word_at(words, cue, nth=1, last=False):
    hits = [w for w in words if norm(w["text"]) == norm(cue)]
    if not hits:
        sys.exit(f"ERROR: the cue word '{cue}' is not in words.json (the cut's words): quote it as the transcript spells it")
    return hits[-1] if last else hits[min(nth, len(hits)) - 1]


def sound_material(name_or_path, lib, edit_dir=None):
    hit = lib.get(name_or_path)
    if hit and Path(hit.get("path", "")).is_absolute() and Path(hit["path"]).exists():
        return hit   # a saved sound with a relative or gone path shows red in CapCut: never reuse it
    p = Path(name_or_path)
    if name_or_path in ("pop", "capcut-pop") and edit_dir:   # generated here: nothing to licence
        p = (Path(edit_dir) / "capcut-pop.wav").resolve()
        if not p.exists():
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=frequency=520:duration=0.3", "-af",
                            "asetrate=48000*1.6,aresample=48000,afade=t=out:st=0.03:d=0.15,volume=0.8", "-y", str(p)], check=True)
    if not p.exists():
        sys.exit(f"ERROR: sound '{name_or_path}' is neither in CapCut's saved sounds (capcut.py sounds) nor a file")
    mat = copy.deepcopy(load(TEMPLATES)["audio"]["material"])
    p = p.resolve()   # CapCut reads paths from its own folder: a relative one is offline (red) there
    mat.update(type="sound", name=p.stem, path=p.as_posix(), duration=probe(p)[0], category_name="local")
    return mat


STILL_EXT = (".png", ".jpg", ".jpeg", ".webp")


def still_clip(path, edit_dir):
    """A photo or screenshot as the 4 s clip CapCut takes (it probes every overlay as video): edits/<name>/stills/
    <stem>.mp4, made once and remade only when the image is newer. Any other file comes back as it is."""
    p = Path(path)
    if p.suffix.lower() not in STILL_EXT:
        return path
    out = Path(edit_dir) / "stills" / f"{p.stem}.mp4"
    if not out.exists() or out.stat().st_mtime < p.stat().st_mtime:
        out.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-loop", "1", "-i", str(p), "-t", "4",
                        "-r", "30", "-vf", "scale=1080:-2:flags=lanczos,format=yuv420p", "-c:v", "libx264", "-crf", "18",
                        str(out)], check=True)
    return out.as_posix()


def safe_place(scale, x, y, tall, full=False):
    """An overlay kept inside the safe zone: on 9:16, TikTok's (never edge to edge, clear of the top bar, the
    right-hand buttons and the bottom caption area); on 16:9, no edge within 10% of the frame's border."""
    if full:
        return scale, x, y
    if not tall:
        if scale >= SAFE_WIDE:
            return scale, x, y
        lim = SAFE_WIDE - scale   # centre offset (in half-frames) that puts an edge on the safe line
        return scale, max(-lim, min(x, lim)), max(-lim, min(y, lim))
    return min(scale, SAFE_W), max(-0.04, min(x, 0.0)), max(SAFE_Y[0], min(y, SAFE_Y[1]))


MOTION_DEFAULT = {"scale": 0.74, "y": 0.5, "length": 1.0}


def motion_place(hs, shape, mc=None):
    """Where and how long write puts an animation that is not full frame: {"scale", "y", "length"} from the plan's
    motion dict, then the house's motion<shape>, then motion, then the defaults. length is the share of the clip's
    built length kept (the user trims the end of each one by hand: 0.8 keeps 80%)."""
    mt = {**MOTION_DEFAULT, **hs.get("motion", {}), **hs.get("motion" + shape, {}), **(mc if isinstance(mc, dict) else {})}
    sc, _, sy = safe_place(float(mt["scale"]), 0.0, float(mt["y"]), shape == "_tall")
    return {"scale": round(sc, 3), "y": round(sy, 3), "length": round(min(1.0, max(0.3, float(mt["length"]))), 3)}


ZOOM_DEFAULT = {"scale": 1.15, "on": "every_cut"}   # Zoom cuts ticked on a recipe with no zoom style of its own


def zoom_cuts(plan, hs, shape, keeps, segs, words, b, main, ids):
    """The Zoom cuts tick ("zooms" in capcut.json): on "every_cut", every other jump cut (the next kept piece from
    the same file) is punched in; the plan's "punches" ([{"word", "nth"}]) split their piece at the word and punch
    in the rest of it. Scale from the style's zoom (the plan's own dict wins), centred. Changes segs in place and
    returns the zoom it applied ({"scale", "on", "per_min"}), or None."""
    zc = plan.get("zooms")
    if not zc:
        return None
    zm = {**ZOOM_DEFAULT, **hs.get("zoom", {}), **hs.get("zoom" + shape, {}), **(zc if isinstance(zc, dict) else {})}
    sc = float(zm["scale"])
    if zm.get("on") == "every_cut":
        on = False
        for i, (k, sg) in enumerate(zip(keeps, segs)):
            on = (not on) if i and k.get("file", main) == keeps[i - 1].get("file", main) else False
            if on:
                sg["clip"]["scale"] = {"x": sc, "y": sc}
    keeps = list(keeps)
    for pn in plan.get("punches", []):
        try:
            t = us(word_at(words, pn["word"], pn.get("nth", 1))["start"])
        except SystemExit:
            print(f"punch-in at '{pn['word']}': the word is gone from the cut, skipped")
            continue
        j = next((j for j, sg in enumerate(segs) if sg["target_timerange"]["start"] + us(0.3) <= t <
                  sg["target_timerange"]["start"] + sg["target_timerange"]["duration"] - us(0.5)), None)
        if j is None:
            print(f"punch-in at '{pn['word']}': too near a cut, skipped")
            continue
        sg, k = segs[j], keeps[j]
        off = t - sg["target_timerange"]["start"]
        rest = sg["target_timerange"]["duration"] - off
        f = k.get("file", main)
        n = b.video(f, (sg["source_timerange"]["start"] + off) / 1e6, t / 1e6, (t + rest) / 1e6, sc,
                    volume=sg["volume"], local_id=ids.get(Path(f), ""))
        n["target_timerange"] = {"start": t, "duration": rest}
        n["source_timerange"] = {"start": sg["source_timerange"]["start"] + off, "duration": rest}
        sg["target_timerange"]["duration"] = sg["source_timerange"]["duration"] = off
        segs.insert(j + 1, n)
        keeps.insert(j + 1, k)
    return {k: zm[k] for k in ("scale", "on", "per_min") if k in zm}


def zoomed(seg):
    return ((seg.get("clip") or {}).get("scale") or {}).get("x", 1.0) > 1.02


def clip_render(g):
    """The render of a motion clip to place, passed or not: the user keeps every animation that was made, even one
    that missed a check (on its line, instead of its fallback pop-up). "" when it never rendered or came out blank."""
    r = (g or {}).get("render", "")
    if not r or not Path(r).exists() or not ((g.get("gates") or {}).get("not blank") or [True])[0]:
        return ""
    return r


def write(name, edit_dir):
    if capcut_running():
        sys.exit("ERROR: CapCut is open. Close it fully first: it saves over the project when it closes.")
    if not name.endswith(SUFFIX) and SUFFIX not in name:
        sys.exit(f"ERROR: '{name}' is not an AI edit copy. Run capcut.py copy first; the original is never written.")
    pd, ed = project_dir(name), Path(edit_dir)
    plan = load(ed / "capcut.json")
    keeps = load(ed / "decisions.json")
    words = [w for w in load(ed / "words.json") if w.get("type", "word") == "word"]
    fixes = plan.get("fixes", {})
    words = [dict(w, text=fixes.get(w["text"], w["text"])) for w in words if fixes.get(w["text"], w["text"])]
    d = read_draft(pd)
    first = pd / "draft_content.before-ai.json"
    if not first.exists():
        shutil.copy2(pd / "draft_content.json", first)
    d["tracks"], d["materials"] = [], {k: ([] if isinstance(v, list) else v) for k, v in d["materials"].items()}
    b = Builder(d)
    lib = library_audio()
    recipe = recipe_of(ed, plan)
    hs = house(recipe)
    vols = hs.get("volumes", {})
    vo = plan.get("voiceover")
    if vo:   # true: the one voiceover.py made
        vo = vo if isinstance(vo, dict) else {"file": (ed / "vo" / "voiceover.wav").as_posix()}
    under = vols.get("main_under_voiceover", 0.0) if vo else 1.0   # the footage's own sound under a voiceover

    # 1. the cut: kept ranges back to back on the main track (each from its own clip when assembled from footage)
    main = plan.get("main") or keeps[0]["file"]
    ids = {Path(v["file_Path"]): v.get("id", "") for v in media_entries(pd)}
    _, mw, mh = probe(main)
    tall = plan["aspect"] == "9:16" if plan.get("aspect") in ("9:16", "16:9") else mh > mw
    d["canvas_config"].update(width=1080 if tall else 1920, height=1920 if tall else 1080, ratio="original")
    shape = "_tall" if tall else "_wide"
    keeps = [dict(k) for k in keeps]
    if words and keeps:   # the video's last line gets a beat after it (the user held every ending by hand), as long
        last = keeps[-1]  # as the take is quiet there (never into more speech)
        last["end"] = round(last["end"] + quiet_after(last.get("file", main), last["end"], END_HOLD), 3)
    segs, pos = [], 0.0
    for k in keeps:
        f = k.get("file", main)
        s = b.video(f, k["start"], pos, pos + (k["end"] - k["start"]), volume=k.get("volume", under),
                    local_id=ids.get(Path(f), ""))
        s["target_timerange"]["start"] = us(pos)
        segs.append(s)
        pos += s["target_timerange"]["duration"] / 1e6
    # where the last clip ends: starts snap to the frame grid, so a plain sum of durations can fall a frame short
    total = max(s["target_timerange"]["start"] + s["target_timerange"]["duration"] for s in segs)
    d["duration"] = total
    end_s = total / 1e6
    zoom = zoom_cuts(plan, hs, shape, keeps, segs, words, b, main, ids)   # 1b. zoom cuts, when ticked
    tracks = [{"type": "video", "flag": 0, "name": "", "segments": segs}]

    # 2. overlays: b-roll (muted) and passed motion clips (cards), one track, never overlapping.
    # On a 9:16 canvas every photo, clip and animation sits inside TikTok's safe zone (never edge to edge, clear of
    # the top bar, the right-hand buttons and the bottom caption area) unless the item says "full": true.
    def safe(scale, x, y, full=False):
        return safe_place(scale, x, y, tall, full)

    over, placed, mlen = [], set(), {}   # mlen: each placed animation's segment, to record its written length   # placed: the motion clips on the timeline (their fallback pop-ups stay off)
    for i, r in enumerate(plan.get("broll", [])):   # no end: an item card, up for the house card_hold
        end = r.get("end", r["start"] + plan.get("card_hold", hs.get("card_hold", 2.0)))
        sc, sx, sy = safe(r.get("scale", 1.0), r.get("x", 0.0), r.get("y", 0.0), r.get("full", False))
        over.append(b.video(still_clip(r["file"], ed), r.get("from", 0), r["start"], end, sc, sx, sy, volume=0.0,
                            render_index=10 + i))
    mc = plan.get("motion")
    if mc:
        mc = mc if isinstance(mc, dict) else {}   # true: the house placement
        mp = motion_place(hs, shape, mc)   # 9:16: lower, as the user placed it; length: the share of each clip kept
        by_hand = {Path(r["file"]).as_posix() for r in plan.get("broll", [])}   # a clip already put on a line in broll
        for i, c in enumerate(sorted((ed / "motion").glob("*/gates.json"))):
            g, beat = load(c), load(c.parent / "beat.json")
            if Path(g.get("render") or "-").as_posix() in by_hand:
                print(f"motion clip {c.parent.name}: placed by hand in broll, left there")
            elif clip_render(g):
                if beat.get("full"):
                    sc, sx, sy, ln = 1.0, 0.0, 0.0, 1.0
                else:
                    sc, sx, sy, ln = mp["scale"], 0.0, mp["y"], mp["length"]
                # beat.json's start is the cut's clock when the clip was built: a recut or a hand trim since moves
                # its word, so the clip follows its first build word (as the pop-ups follow theirs)
                bj = ed / "motion" / "beats.json"
                cue = next((x for x in (load(bj).get("beats", []) if bj.exists() else [])
                            if x.get("id") == c.parent.name), {})
                start = beat["start"]
                if cue.get("word") and words:
                    try:
                        off = (beat.get("words") or [{}])[0].get("t", 0.0)
                        start = round(max(0.0, word_at(words, cue["word"], cue.get("nth", 1))["start"] - off), 3)
                    except SystemExit:
                        print(f"motion clip {c.parent.name}: its word '{cue['word']}' is gone from the cut, left at "
                              f"{beat['start']:.2f}s")
                over.append(b.video(g["render"], 0, start, start + round(beat["dur"] * ln, 3), sc, sx, sy,
                                    volume=0.0, render_index=30 + i))
                placed.add(c.parent.name)
                if not beat.get("full"):
                    mlen[c.parent.name] = over[-1]
                if not g.get("pass"):
                    print(f"motion clip {c.parent.name} missed a check, placed anyway (every animation that was made stays)")
            else:
                print(f"skipped motion clip {c.parent.name}: it never rendered" + (", its pop-up instead" if any(
                    p.get("from_motion") == c.parent.name for p in plan.get("popups", [])) else ""))
    over.sort(key=lambda s: s["target_timerange"]["start"])
    for a, z in zip(over, over[1:]):   # a clip that runs into the next one ends where the next begins
        ta, tz = a["target_timerange"], z["target_timerange"]
        if ta["start"] + ta["duration"] > tz["start"]:
            ta["duration"] = a["source_timerange"]["duration"] = tz["start"] - ta["start"]
    if over:
        tracks.append({"type": "video", "flag": 2, "name": "ai-overlays", "segments": over})

    # 3. text cards, then captions (CapCut's own caption type) around them. Each role's look: the plan's keys, then the
    # house style's (learn), then the defaults here
    font, fx = capcut_font(hs)
    # each shape has its own learned look: a 9:16 edit takes the house's <role>_tall over <role>, a 16:9 edit its
    # <role>_wide (learn saves a retouch to the shape it was made on, so one shape never moves the other's cards)
    look = lambda role, p: {**hs.get(role, {}), **hs.get(role + shape, {}), **p}

    written = {}   # the look each role was written with (written.json): learn proposes only what the user changed

    def card(text, L, start, end, n, fill, size, y, scale, outline=None, box=None, role="popup"):
        o = L.get("outline", outline[0] if outline else None)   # False: the user took the outline off
        stroke = (o, L.get("outline_width", outline[1] if outline else 0.08)) if o else None
        fill, box = L.get("color", fill), L.get("box", box)
        extra = {"type": "text", "text_color": fill, "border_color": stroke[0] if stroke else "",
                 "border_width": stroke[1] if stroke else 0.0, "has_shadow": False, "line_spacing": 0.0,
                 "background_style": 1 if box else 0, "background_alpha": 1.0 if box else 0.0, **fx}
        if box:
            extra.update(background_color=box, background_round_radius=0.3, background_width=0.28, background_height=0.28)
        c = style(text, fill, L.get("size", size), font, stroke=stroke, bold=L.get("bold", True), italic=L.get("italic", False))
        sc = L.get("scale", scale)
        if tall and not box:   # 9:16: the user's size, shrunk only when the longest line would leave the safe zone
            fit = hs.get("fit_tall", {})
            wide = text_width(text, L.get("size", size), sc, fit.get("k", TEXT_K))
            if wide > fit.get("width", FIT_W):
                sc *= fit.get("width", FIT_W) / wide
        w = {"color": fill, "size": L.get("size", size), "scale": round(sc, 3), "y": round(L.get("y", y), 3),
             "bold": bool(L.get("bold", True)), "italic": bool(L.get("italic", False)), "box": box or None,
             "outline": o or False}
        if o:
            w["outline_width"] = round(stroke[1], 3)
        written.setdefault(role + shape, []).append(w)
        return b.text("text", start, end, c, extra, L.get("y", y), sc, 15000 + n)

    cards, pops, cues = [], [], []   # headline and CTA on one track, pop-ups on their own: they may overlap in time
    h = plan.get("headline")
    if h:
        until = word_at(words, h["until"])["start"] if h.get("until") else h.get("end", 3.0)
        cards.append(card(h["text"], look("headline", h), 0, until, 0, "#ffd400", 39.5, 0.68, 0.35, outline=("#000000", 0.12),
                          role="headline"))
    for n, p in enumerate(plan.get("popups", []), 1):   # role "label": the price or name under an item card
        if p.get("from_motion") in placed:
            continue   # the clip itself is on its line: its fallback would repeat it
        st = float(p["at"]) if "at" in p else word_at(words, p["word"], p.get("nth", 1))["start"]   # at: footage with no words
        pops.append(card(p["text"], look(p.get("role", "popup"), p), st, min(st + p.get("hold", 2.5), end_s), n,
                         "#111111", 12, 0.0, 1.0, box="#ffffff", role=p.get("role", "popup")))
        cues.append(st)
    cta, cta_at = plan.get("cta"), None
    if cta:
        cta_at = word_at(words, cta["word"], last=True)["start"]
        cards.append(card(cta["text"], look("cta", cta), cta_at, end_s, 99, "#ffffff", 12, 0.45, 1.0, outline=("#000000", 0.1),
                          role="cta"))
    busy = []
    for group in (cards, pops):
        group.sort(key=lambda s: s["target_timerange"]["start"])
        for a, z in zip(group, group[1:]):
            ta, tz = a["target_timerange"], z["target_timerange"]
            if ta["start"] + ta["duration"] > tz["start"]:
                ta["duration"] = tz["start"] - ta["start"]
        busy += [(s["target_timerange"]["start"] / 1e6, (s["target_timerange"]["start"] + s["target_timerange"]["duration"]) / 1e6)
                 for s in group]

    cap = plan.get("captions")
    if cap:   # gaps: only where no card is up; lowercase, punctuation False: as the user types them
        L = look("captions", cap if isinstance(cap, dict) else {})   # captions_tall: bigger text on 9:16
        written["captions" + shape] = [{"color": L.get("color", "#ffffff"), "size": L.get("size", 10),
                                        "scale": round(L.get("scale", 0.9), 3), "y": round(L.get("y", -0.42), 3),
                                        "bold": bool(L.get("bold", False)), "italic": bool(L.get("italic", False)),
                                        "box": None, "outline": False, "lowercase": bool(L.get("lowercase")),
                                        "punctuation": L.get("punctuation") is not False, "gaps": bool(L.get("gaps"))}]
        say = lambda t: re.sub(r"[^\w\s-]", "", t.lower() if L.get("lowercase") else t) if L.get("punctuation") is False \
            else (t.lower() if L.get("lowercase") else t)
        lines, cs = caption_lines(words), []
        for i, ln in enumerate(lines):
            st = ln[0]["start"]
            nxt = lines[i + 1][0]["start"] if i + 1 < len(lines) else None
            en = min(nxt if nxt is not None and nxt - ln[-1]["end"] < 0.3 else ln[-1]["end"] + 0.1, end_s)
            if L.get("gaps") and any(st < z and en > a for a, z in busy):
                continue
            text = say(" ".join(w["text"] for w in ln).rstrip(","))
            color = L.get("color", "#ffffff")
            c = style(text, color, L.get("size", 10), font, bold=L.get("bold", False), italic=L.get("italic", False))
            cs.append(b.text("subtitle", st, en, c, {
                "type": "subtitle", "base_content": c, "recognize_text": text, "has_shadow": False, "border_width": 0.0,
                "background_style": 0, "background_alpha": 0.0, "text_color": color, **fx,
                "words": {"start_time": [int((w["start"] - st) * 1000) for w in ln], "end_time": [int((w["end"] - st) * 1000) for w in ln],
                          "text": [say(w["text"]) for w in ln]}}, L.get("y", -0.42), L.get("scale", 0.9), 14000 + i))
        tracks.append({"type": "text", "flag": 1, "name": "", "segments": cs})
    tracks += [{"type": "text", "flag": 0, "name": "", "segments": g} for g in (cards, pops) if g]

    # 4. sounds: the hook, each pop-up, each overlay entrance, the CTA; the voiceover; music under it all
    snd, sv = plan.get("sounds", {}), vols.get("sfx", 1.0)
    sfx = []
    if snd.get("hook"):
        m = sound_material(snd["hook"], lib, ed); sfx.append(b.audio(m, 0, m["duration"], sv, 4))
    if snd.get("popup"):
        m = sound_material(snd["popup"], lib, ed); sfx += [b.audio(m, t, m["duration"], sv, 4) for t in cues]
    sfx.sort(key=lambda s: s["target_timerange"]["start"])
    if sfx:
        tracks.append({"type": "audio", "flag": 0, "name": "ai-sfx", "segments": sfx})
    ov_snd = snd.get("overlay") or hs.get("overlay_sound")   # the house sound on every photo or animation entrance
    if ov_snd and over:
        m = sound_material(ov_snd, lib, ed)
        tracks.append({"type": "audio", "flag": 0, "name": "ai-pops",
                       "segments": [b.audio(m, s["target_timerange"]["start"] / 1e6, m["duration"], sv, 5) for s in over]})
    cs_ = snd.get("cta") or hs.get("cta_sound")
    if cta_at is not None and cs_:
        cs_ = cs_ if isinstance(cs_, dict) else {"name": cs_}
        m = sound_material(cs_["name"], lib, ed)
        tracks.append({"type": "audio", "flag": 0, "name": "ai-cta",
                       "segments": [b.audio(m, cta_at, min(m["duration"], us(end_s) - us(cta_at)), cs_.get("volume", sv), 5)]})
    if vo:
        vv = vo.get("volume", vols.get("voiceover", 1.0))
        if vo.get("pieces"):   # separate takes, each at its own cut second: [{"file", "at"}], each one movable in CapCut
            vsegs = []
            for p in sorted(vo["pieces"], key=lambda p: p["at"]):
                m = sound_material(p["file"], lib, ed)
                vsegs.append(b.audio(m, p["at"], min(total - us(p["at"]), m["duration"]), p.get("volume", vv), 7))
        else:
            m = sound_material(vo["file"], lib, ed)
            vsegs = [b.audio(m, 0, min(total, m["duration"]), vv, 7)]
        tracks.append({"type": "audio", "flag": 0, "name": "ai-voiceover", "segments": vsegs})
    mu = plan.get("music")
    if mu is True:   # the music the user kept under their last edit of this shape
        mu = hs.get("music" + shape) or hs.get("music")
    if mu:
        m = sound_material(mu["name"], lib, ed)
        tracks.append({"type": "audio", "flag": 0, "name": "ai-music",
                       "segments": [b.audio(m, 0, min(total, m["duration"]), mu.get("volume", 0.11), 6)]})

    for i, t in enumerate(tracks):
        t.update(id=uid(), attribute=0, is_default_name=not t["name"])
        for s in t["segments"]:
            s["track_render_index"] = i
    for t in tracks:   # a card snapped to the frame grid can end a few ms past a take whose length is off the grid
        for s in t["segments"]:
            r = s["target_timerange"]
            if r["start"] < total < r["start"] + r["duration"]:
                r["duration"] = total - r["start"]
    d["tracks"] = tracks
    d["name"] = name
    for f in timeline_files(pd):
        if f.exists() or f.name == "draft_content.json":
            save(f, d)
    meta = load(pd / "draft_meta_info.json")
    meta.update(tm_duration=total, tm_draft_modified=int(time.time() * 1_000_000))
    save(pd / "draft_meta_info.json", meta)
    looks = {k: {f: (median([x[f] for x in v if f in x]) if all(isinstance(x.get(f), (int, float)) and not isinstance(x.get(f), bool)
                                                          for x in v if f in x) else mode([x.get(f) for x in v]))
                 for f in {f for x in v for f in x}} for k, v in written.items()}
    paths = {m["id"]: m.get("path", "") for m in d["materials"].get("videos", [])}
    mdir = (ed / "motion").resolve().as_posix().lower()
    is_motion = lambda s: Path(paths.get(s["material_id"], "")).resolve().as_posix().lower().startswith(mdir)  # noqa: E731
    n_role = lambda r: sum(len(v) for k, v in written.items() if k == r or k.startswith(r + "_"))  # noqa: E731
    parts = {"music": bool(mu), "broll": sum(not is_motion(s) for s in over), "motion": sum(is_motion(s) for s in over),
             "headline": n_role("headline"), "cta": n_role("cta"), "popups": n_role("popup") + n_role("label"),
             "captions": sum(len(t["segments"]) for t in tracks if t["type"] == "text" and t.get("flag") == 1),
             "sounds": sum(len(t["segments"]) for t in tracks if t.get("name") in ("ai-sfx", "ai-pops", "ai-cta")),
             "zooms": sum(zoomed(x) for x in segs)}
    if zoom:
        looks["zoom" + shape] = zoom
    if mlen:   # the animations' place and length as written, and each one's seconds (after any overlap trim)
        looks["motion" + shape] = mp
        looks["motion_len"] = {k: round(x["target_timerange"]["duration"] / 1e6, 3) for k, x in mlen.items()}
    save(ed / "written.json", {**looks, "parts": parts, "placed": sorted(placed), "font": font if font.get("path") else None,
                               "card_hold": plan.get("card_hold", hs.get("card_hold", 2.0)),
                               "music" + shape: {"name": mu.get("name", ""), "volume": mu.get("volume", 0.11)} if mu else None,
                               "volumes": {"sfx": sv, **({"main_under_voiceover": under,
                                                         "voiceover": vo.get("volume", vols.get("voiceover", 1.0))} if vo else {})},
                               "cta_sound": hs.get("cta_sound")})
    print(f"wrote {name}: {len(segs)} clips, {end_s:.1f}s; " + ", ".join(
        f"{t['name'] or t['type'] + (' captions' if t['flag'] == 1 else '')} {len(t['segments'])}" for t in tracks[1:]))
    return check(name)


def check(name):
    pd = project_dir(name)
    d = read_draft(pd)
    m = d["materials"]
    ids = {x["id"] for v in m.values() if isinstance(v, list) for x in v}
    problems = []
    for t in d["tracks"]:
        end = 0
        for s in sorted(t["segments"], key=lambda s: s["target_timerange"]["start"]):
            r = s["target_timerange"]
            where = f"{t['type']} {t.get('name') or ''} at {r['start'] / 1e6:.2f}s"
            if r["start"] < end:
                problems.append(f"{where}: overlaps the clip before it")
            if r["duration"] <= 0 or r["start"] + r["duration"] > d["duration"] + 1:
                problems.append(f"{where}: runs past the end or has no length")
            if s["material_id"] not in ids or any(x not in ids for x in s["extra_material_refs"]):
                problems.append(f"{where}: links to a material that is not there")
            end = r["start"] + r["duration"]
    for kind in ("videos", "audios"):
        for x in m.get(kind, []):
            if x.get("path") and not os.path.isabs(x["path"]):   # exists from here, offline (red) in CapCut
                problems.append(f"relative path, offline in CapCut: {x['path']}")
            elif x.get("path") and not os.path.exists(x["path"]):
                problems.append(f"missing file: {x['path']}")
    copies = [f for f in timeline_files(pd) if f.exists() and f.name == "draft_content.json"]
    if len({f.read_bytes() for f in copies}) > 1:
        problems.append("the project's timeline copies differ")
    for p in problems:
        print("PROBLEM", p)
    print("check ok" if not problems else f"{len(problems)} problem(s)")
    return 0 if not problems else 1


# ---------------------------------------------------------------- voiceover first

def voiceover(name, edit_dir, script=None):
    """The voiceover the user recorded in the project (CapCut's Record, trimmed there or not), on the timeline's own
    clock, as <edit_dir>/vo/voiceover.wav, and its words (the transcriber) as words.json: the edit is
    built on these, so the voiceover sets the length and every shot, card and caption lands on its words."""
    pd, ed = project_dir(name), Path(edit_dir)
    d = read_draft(pd)
    mats = {a["id"]: a for a in d["materials"].get("audios", [])}
    pieces = []
    for t in d["tracks"]:
        for s in t["segments"] if t["type"] == "audio" else []:
            a = mats.get(s["material_id"], {})
            if a.get("type") != "record" and "audio_record" not in a.get("path", ""):
                continue
            f = pd / "audio_record" / Path(a["path"]).name   # CapCut stores it as ##_draftpath_placeholder_..##/audio_record/
            f = f if f.exists() else Path(a["path"])
            if not f.exists():
                sys.exit(f"ERROR: the voiceover file {Path(a['path']).name} is not on disk")
            pieces.append((s["target_timerange"]["start"] / 1e6, s["source_timerange"]["start"] / 1e6,
                           s["target_timerange"]["duration"] / 1e6, f))
    if not pieces:
        sys.exit(f"ERROR: no voiceover recorded in '{name}': record it in CapCut (Record, under the player) and save first")
    pieces.sort()
    files = sorted({p[3] for p in pieces})
    out = ed / "vo" / "voiceover.wav"
    out.parent.mkdir(parents=True, exist_ok=True)
    args = ["ffmpeg", "-v", "error", "-y"] + [x for f in files for x in ("-i", str(f))]
    fc = [f"[{files.index(f)}:a]atrim=start={src}:duration={dur},asetpts=PTS-STARTPTS,aresample=48000,"
          f"adelay={int(at * 1000)}|{int(at * 1000)}[s{n}]" for n, (at, src, dur, f) in enumerate(pieces)]
    fc.append("".join(f"[s{n}]" for n in range(len(pieces))) + f"amix=inputs={len(pieces)}:normalize=0[out]")
    subprocess.run(args + ["-filter_complex", ";".join(fc), "-map", "[out]", "-ac", "2", "-c:a", "pcm_s16le", str(out)], check=True)
    tr = HERE.parent.parent / "cut" / "scripts" / "transcribe.py"
    subprocess.run([sys.executable, str(tr), str(out), str(ed / "vo" / "words.json")] + (["--script", script] if script else []),
                   check=True, stdout=subprocess.DEVNULL)
    words = [w for w in load(ed / "vo" / "words.json") if w.get("type", "word") == "word"]
    save(ed / "words.json", words)
    end = max(at + dur for at, _, dur, _ in pieces)
    print(f"voiceover: {len(pieces)} pieces, {end:.1f}s, {len(words)} words -> {out}, words.json "
          f"(capcut.json: \"voiceover\": true; build decisions.json to {end:.1f}s)")
    return 0


# ---------------------------------------------------------------- learn

PART_WORDS = {"zooms": "zoom cuts", "music": "the music", "broll": "photos and b-roll clips", "motion": "animations", "headline": "the headline",
              "cta": "the CTA", "captions": "the captions", "sounds": "every sound effect"}
ONE_WORD = {"broll": "photo or b-roll clip", "motion": "animation", "zooms": "zoom cut"}


def _key(p):
    return Path(p).as_posix().lower() if p else ""


def parts_written(ed, plan, wr):
    """How much of each part write put in: written.json's "parts", else (an edit written before it kept them) what
    the plan asked for."""
    if wr and wr.get("parts"):
        return wr["parts"]
    gates = [load(g) for g in (ed / "motion").glob("*/gates.json")] if plan.get("motion") else []
    return {"music": bool(plan.get("music")), "broll": len(plan.get("broll", [])),
            "motion": sum(1 for g in gates if clip_render(g)),
            "headline": int(bool(plan.get("headline"))), "cta": int(bool(plan.get("cta"))),
            "popups": len(plan.get("popups", [])), "zooms": 0}


def long_music(auds, full):
    """The songs that run under at least half the edit, counting every piece of each (a song laid in back to back
    pieces is still the music)."""
    tot = {}
    for n, m, s in auds:
        if m.get("type") == "music" and s.get("volume", 1.0) > 0.01:
            tot[m.get("name")] = tot.get(m.get("name"), 0) + s["target_timerange"]["duration"]
    return {k for k, v in tot.items() if v >= 0.5 * full}


def parts_now(d, ed, plan, roles, subs, auds, main):
    """How much of each part the copy has now (after the user's retouch)."""
    mats = {m["id"]: m for m in d["materials"].get("videos", [])}
    mdir = _key((ed / "motion").resolve())
    rolls = {_key(ed / "stills" / f"{Path(r['file']).stem}.mp4") if Path(r["file"]).suffix.lower() in STILL_EXT
             else _key(r["file"]) for r in plan.get("broll", [])}
    segs = [mats.get(s["material_id"], {}) for t in d["tracks"] if t["type"] == "video" and t is not main for s in t["segments"]]
    full = d.get("duration") or 1
    lm = long_music(auds, full)
    return {"music": int(any(s.get("volume", 1.0) > 0.01 and (n == "ai-music" or m.get("name") in lm)
                             for n, m, s in auds)),
            "broll": sum(1 for m in segs if _key(m.get("path")) in rolls),
            "motion": sum(1 for m in segs if _key(Path(m.get("path", "")).resolve()).startswith(mdir)),
            "headline": len(roles["headline"]), "cta": len(roles["cta"]),
            "popups": len(roles["popup"]) + len(roles["label"]), "captions": len(subs),
            "sounds": sum(1 for n, _, _ in auds if n in ("ai-sfx", "ai-pops", "ai-cta")),
            "zooms": sum(zoomed(x) for x in (main or {}).get("segments", []))}


def learn(name, edit_dir):
    """What the user changed by hand in a written copy, against the plan it was written from (capcut.json), kept as
    their house style (capcut-style.json in the app's data folder): font, each text role's look (headline, pop-up,
    label, CTA, captions), volumes, music, the CTA's sound, how long item cards stay up, zoom cuts and the animations'
    size, height and length. Prints each finding and
    what they removed or added by hand, for the taste rules no setting covers."""
    pd, ed = project_dir(name), Path(edit_dir)
    d = read_draft(pd)
    plan = load(ed / "capcut.json") if (ed / "capcut.json").exists() else {}
    mats = {x["id"]: (k, x) for k, v in d["materials"].items() if isinstance(v, list) for x in v if isinstance(x, dict) and "id" in x}
    rng = lambda s: (s["target_timerange"]["start"] / 1e6, (s["target_timerange"]["start"] + s["target_timerange"]["duration"]) / 1e6)
    first = lambda t: re.sub(r"\W", "", t.split("\n")[0].lower())
    texts, auds = [], []
    for t in d["tracks"]:
        for s in t["segments"]:
            k, m = mats.get(s["material_id"], ("", {}))
            if k == "texts":
                c = json.loads(m["content"])
                texts.append({"text": c.get("text", ""), "type": m.get("type"), "at": rng(s), "st": (c.get("styles") or [{}])[0],
                              "m": m, "y": s["clip"]["transform"]["y"], "scale": s["clip"]["scale"]["x"]})
            elif k == "audios":
                auds.append((t.get("name") or "", m, s))

    def look_of(xs):
        los = []
        for x in xs:
            st, m = x["st"], x["m"]
            o = {"color": hexc(st["fill"]["content"]["solid"]["color"]), "size": st.get("size"), "y": round(x["y"], 3),
                 "scale": round(x["scale"], 3), "bold": bool(st.get("bold")), "italic": bool(st.get("italic")),
                 "box": m.get("background_color") if m.get("background_style") else None, "outline": False}
            if st.get("strokes"):
                o.update(outline=hexc(st["strokes"][0]["content"]["solid"]["color"]), outline_width=round(st["strokes"][0]["width"], 3))
            los.append(o)
        num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
        return {k: (median([l[k] for l in los if k in l]) if all(num(l.get(k)) for l in los if k in l) else mode([l.get(k) for l in los]))
                for k in {k for l in los for k in l}}

    used, roles, gone = set(), {"headline": [], "popup": [], "label": [], "cta": []}, []
    def pick(txt):
        i = next((i for i, x in enumerate(texts) if i not in used and x["type"] != "subtitle" and first(x["text"]) == first(txt)), None)
        if i is not None:
            used.add(i)
            return texts[i]
    for role in ("headline", "cta"):
        x = plan.get(role) and pick(plan[role]["text"])
        if x:
            roles[role].append(x)
    card_at = {round(r["start"], 1) for r in plan.get("broll", [])}
    placed = set((load(ed / "written.json") if (ed / "written.json").exists() else {}).get("placed", []))
    for p in plan.get("popups", []):
        if p.get("from_motion") in placed:
            continue   # write put the clip in, not this fallback: it was never there to remove
        x = pick(p["text"])
        if not x:
            gone.append(p["text"].replace("\n", " "))
        else:
            roles[p.get("role") or ("label" if round(float(p.get("at", -1)), 1) in card_at else "popup")].append(x)
    recipe = recipe_of(ed, plan)
    h, found = house(recipe), []
    before = json.loads(json.dumps(h))
    cv = d.get("canvas_config") or {}
    shape = "_tall" if cv.get("height", 0) > cv.get("width", 0) else "_wide"   # each shape learns its own look
    found.append("from a " + ("9:16 (vertical)" if shape == "_tall" else "16:9 (horizontal)") + " edit: saved for that shape only")
    fonts = [x["st"].get("font", {}) for x in texts if x["st"].get("font", {}).get("path")]
    if fonts:
        f = mode([(x.get("id", ""), x["path"]) for x in fonts])
        title = next((y.get("title", "") for x in texts for y in x["m"].get("fonts", []) if y.get("path") == f[1]), "")
        h["font"] = {"id": f[0], "path": f[1], "title": title}
        found.append(f"font: {title or Path(f[1]).name}")
    for role, xs in roles.items():
        if xs:
            h[role + shape] = look_of(xs)
            found.append(f"{role + shape}: " + ", ".join(f"{k} {v}" for k, v in sorted(h[role + shape].items())))
    subs = [x for x in texts if x["type"] == "subtitle"]
    if subs:
        other = [x["at"] for x in texts if x["type"] != "subtitle"]
        c = look_of(subs)
        c.update(lowercase=all(x["text"] == x["text"].lower() for x in subs),
                 punctuation=any(re.search(r"[^\w\s-]", x["text"]) for x in subs),
                 gaps=not any(s["at"][0] < z - 0.25 and s["at"][1] > a + 0.25 for s in subs for a, z in other))   # a hand-placed edge
        h["captions" + shape] = c
        found.append(f"captions{shape}: " + ", ".join(f"{k} {v}" for k, v in sorted(c.items())))
    vols = h.setdefault("volumes", {})
    main = next((t for t in d["tracks"] if t["type"] == "video"), None)
    lm = long_music(auds, d.get("duration") or 1)   # the music, in one piece or several
    ms = (main or {}).get("segments", [])
    zs = [i for i, x in enumerate(ms) if zoomed(x)]
    if zs:   # zoom cuts: their size, and whether they sit on jump cuts (the source skips) or inside a piece (a word)
        vp = {m["id"]: m.get("path", "") for m in d["materials"].get("videos", [])}
        jump = sum(1 for i in zs if i and vp.get(ms[i - 1]["material_id"]) == vp.get(ms[i]["material_id"]) and abs(
            ms[i - 1]["source_timerange"]["start"] + ms[i - 1]["source_timerange"]["duration"]
            - ms[i]["source_timerange"]["start"]) > 50_000)
        h["zoom" + shape] = {"scale": round(median([ms[i]["clip"]["scale"]["x"] for i in zs]), 2),
                             "on": "every_cut" if jump and jump >= 0.5 * len(zs) else "key_words"}
        found.append(f"zoom cuts{shape}: {len(zs)} at {h['zoom' + shape]['scale']}x, on "
                     + h["zoom" + shape]["on"].replace("_", " "))
    if main and main["segments"] and any(n == "ai-voiceover" or "voiceover" in Path(m.get("path", "")).stem for n, m, _ in auds):
        vols["main_under_voiceover"] = round(median([s.get("volume", 1.0) for s in main["segments"]]), 3)
    for n, m, s in auds:
        if n == "ai-voiceover" or m.get("type") == "record" or Path(m.get("path", "")).stem == "voiceover":
            vols["voiceover"] = round(s.get("volume", 1.0), 3)
        elif n in ("ai-sfx", "ai-pops"):
            vols["sfx"] = round(s.get("volume", 1.0), 3)
        elif m.get("type") == "music" and m.get("name") in lm and not any(x.startswith("music: ") for x in found):
            h["music" + shape] = {"name": m.get("name", ""), "volume": round(s.get("volume", 1.0), 3)}
            found.append(f"music: {m.get('name')} at {s.get('volume', 1.0):.3f}")
        elif m.get("type") == "sound" and roles["cta"] and abs(s["target_timerange"]["start"] / 1e6 - roles["cta"][0]["at"][0]) < 0.15:
            h["cta_sound"] = {"name": m.get("name", ""), "volume": round(s.get("volume", 1.0), 3)}
            found.append(f"cta sound: {m.get('name')} at {s.get('volume', 1.0):.3f}")
    if vols:
        found.append("volumes: " + ", ".join(f"{k} {v}" for k, v in sorted(vols.items())))
    over = next((t for t in d["tracks"] if t.get("name") == "ai-overlays"), None)
    # card_hold is how long a card with no end stays up: measure only those (a photo with its own end, or an
    # animation, keeps the length the plan gave it), by the file write put down (a photo's stills/ clip)
    free = {(Path(ed) / "stills" / f"{Path(r['file']).stem}.mp4" if Path(r["file"]).suffix.lower() in STILL_EXT
             else Path(r["file"])).as_posix().lower() for r in plan.get("broll", []) if "end" not in r}
    held = [s["target_timerange"]["duration"] / 1e6 for s in (over or {}).get("segments", []) if s["target_timerange"]["duration"] > 200_000
            and Path(mats.get(s["material_id"], ("", {}))[1].get("path", "")).as_posix().lower() in free]
    if held and plan.get("broll") and all(not r.get("motion") for r in plan["broll"]):
        h["card_hold"] = round(median(held), 2)
        found.append(f"item cards up for {h['card_hold']}s")
    # the animations (not full frame) on the overlay track: their size, height and how much of each the user kept
    wr0 = load(ed / "written.json") if (ed / "written.json").exists() else {}
    wm = wr0.get("motion" + shape) or motion_place(before, shape, plan.get("motion"))   # an edit written before this
    mroot = (ed / "motion").resolve()
    anims = []
    for s in (over or {}).get("segments", []):
        mp_ = Path(mats.get(s["material_id"], ("", {}))[1].get("path", "") or "-").resolve()
        if not _key(mp_).startswith(_key(mroot) + "/"):
            continue
        cid = mp_.parts[len(mroot.parts)]   # motion/<id>/..., the render may sit a folder or two down
        if not (mroot / cid / "beat.json").exists():
            continue
        beat = load(mroot / cid / "beat.json")
        if beat.get("full") or not beat.get("dur"):
            continue
        n, w = s["target_timerange"]["duration"] / 1e6, (wr0.get("motion_len") or {}).get(cid)
        # untouched: the length it was written with (an overlap may have cut it shorter); trimmed: its share kept
        anims.append((s["clip"]["scale"]["x"], s["clip"]["transform"]["y"],
                      wm["length"] if w is not None and abs(n - w) < 0.05 else min(1.0, n / beat["dur"])))
    if anims:
        h["motion" + shape] = {**(h.get("motion" + shape) or {}), "scale": round(median([a[0] for a in anims]), 3),
                               "y": round(median([a[1] for a in anims]), 3), "length": round(median([a[2] for a in anims]), 2)}
        found.append(f"animations{shape}: " + ", ".join(f"{k} {h['motion' + shape][k]}" for k in ("scale", "y", "length")))
    h["learned_from"] = (h.get("learned_from", []) + [name])[-10:]
    # nothing is saved here: each change is a proposal the user places on the job page (every video, some recipes,
    # or skip). learn.json in the edit folder holds them (recipes.py).
    rec = recipes_mod()
    wr = load(ed / "written.json") if (ed / "written.json").exists() else None
    if wr is not None and anims and not wr.get("motion" + shape):
        wr["motion" + shape] = wm   # written before animations were recorded: what write put down then
    if wr is not None:   # only what the user changed by hand, against what this app wrote
        def same(a, b):
            if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool):
                return abs(a - b) <= 0.005 + 0.02 * abs(b)
            if isinstance(a, dict) and isinstance(b, dict):
                return a.get("path", a.get("name")) == b.get("path", b.get("name")) and                     same(a.get("volume", 0), b.get("volume", 0))
            return a == b
        after = json.loads(json.dumps(before))
        for k, v in h.items():
            if k == "learned_from":
                continue
            w = wr.get(k)
            if isinstance(v, dict) and k not in rec.ATOMIC:
                ch = {f: x for f, x in v.items() if not same(x, (w or {}).get(f))}
                if ch:
                    after[k] = {**(after.get(k) or {}), **ch}
            elif w is not None and not same(v, w):
                after[k] = v
    else:
        after = h
    props = rec.propose_style(ed, recipe if recipe and rec.get(recipe) else None, name, before, after, was=wr)
    # the parts: what the user took out (or put in) as a whole. A whole part gone is its tick, never a rule
    had = parts_written(ed, plan, wr)
    now = parts_now(d, ed, plan, roles, subs, auds, main)
    out = []   # (the line printed, the part whose tick it proposes or None, ticked?, why)
    cards = ("headline", "cta", "popups")
    if any(had.get(k) for k in cards) and not any(now.get(k) for k in cards):   # the popups tick is all three
        out.append(("removed every text card (headline, pop-ups and CTA)", "popups", False, "you removed every text card"))
    for part in ("zooms", "music", "broll", "motion", "headline", "cta", "captions", "sounds"):
        n0, n1, what = had.get(part) or 0, now.get(part) or 0, PART_WORDS[part]
        tick = part if part in ("zooms", "music", "broll", "motion") else None
        if part in ("headline", "cta") and out and out[0][1] == "popups":
            continue   # said as every text card
        if part == "music" and n1 and not n0:
            out.append(("added by hand: music under the whole edit", "music", True, "you added music by hand"))
        elif part == "zooms" and n1 and not n0:
            out.append((f"added by hand: {n1} zoom cut{'s' if n1 > 1 else ''}", "zooms", True, "you added zoom cuts by hand"))
        elif n0 and not n1:
            line = (f"removed {what}" if part not in ("broll", "motion", "zooms") else
                    f"removed the only {ONE_WORD[part]}" if n0 == 1 else f"removed all {n0} {what}")
            out.append((line, tick, False, f"you {line}"))
        elif n1 < n0:
            out.append((f"removed {n0 - n1} of {n0} {what}", None, False, ""))
    rid = recipe if recipe and rec.get(recipe) else None
    for line, part, on, why in out:
        if part:
            n = rec.propose_tick(ed, part, on, why, rid, name)
            props.append({"n": n, "label": rec.proposals(ed)["items"][-1]["label"]})
    p = ed / "learn.json"
    for f in found:
        print("found", f)
    for x in props:
        print(f"proposal {x['n']}: {x['label']}")
    if not props:
        print("no style changes: the edit matches its recipe")
    for g in ([] if out and out[0][1] == "popups" else gone):   # every card gone: the tick says it, not each card
        print("removed", g)
    for line, part, on, why in out:
        print(line + ("   (a tick proposal: no rule needed)" if part else ""))
    for t in d["tracks"]:   # an unnamed video track besides the cut: images or clips the user laid on by hand
        if t["type"] == "video" and t is not main and not t.get("name"):
            for s in t["segments"]:
                k, m = mats.get(s["material_id"], ("", {}))
                if k in ("videos", "audios"):
                    print(f"added by hand: {m.get('name') or Path(m.get('path', '')).name} at {rng(s)[0]:.1f}s")
    for n, m, s in auds:
        if not n and (m.get("type") != "music" or m.get("name") not in lm) \
                and not (roles["cta"] and abs(s["target_timerange"]["start"] / 1e6 - roles["cta"][0]["at"][0]) < 0.15):
            print(f"added by hand: {m.get('name')} at {rng(s)[0]:.1f}s")
    print(f"-> {p} (the user decides each one on the job page)")
    return 0


# ---------------------------------------------------------------- demo

def demo():
    if not shutil.which("ffmpeg"):
        print("demo skipped: no ffmpeg")
        return 0
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        os.environ["CAPCUT_DRAFTS"] = str(t / "drafts")
        os.environ["CCA_HOME"] = str(t / "home")   # no house style yet: the defaults
        take, roll, pop = t / "take.mp4", t / "roll.mp4", t / "pop.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=s=108x192:d=6:r=30", "-f", "lavfi", "-i",
                        "sine=d=6", "-shortest", "-y", str(take)], check=True)
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=s=144x192:d=4:r=30", "-y", str(roll)], check=True)
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=d=0.3", "-y", str(pop)], check=True)
        pd = t / "drafts" / "Take"
        (pd / "Timelines" / "TL").mkdir(parents=True)
        empty = {"canvas_config": {"width": 1920, "height": 1080, "ratio": "original"}, "duration": 0, "tracks": [],
                 "materials": {"videos": [], "texts": [], "audios": []}, "name": "Take"}
        for f in ("draft_content.json", "Timelines/TL/draft_content.json"):
            save(pd / f, empty)
        save(pd / "Timelines" / "project.json", {"main_timeline_id": "TL"})
        save(pd / "draft_meta_info.json", {"draft_name": "Take", "draft_materials": [{"type": 0, "value": [
            {"file_Path": take.as_posix(), "id": "m1", "metetype": "video", "duration": 6000000}]}]})
        save(t / "drafts" / "root_meta_info.json", {"all_draft_store": [{"draft_name": "Take", "draft_fold_path": pd.as_posix()}]})
        old = t / "old"
        old.mkdir()
        save(old / "capcut-style.json", {"card_hold": 9})
        (old / "taste.md").write_text("# taste", encoding="utf-8")
        os.environ["CCA_CARRY_FROM"] = str(old)
        assert sorted(carry_over()) == ["capcut-style.json", "taste.md"] and carry_over() == [], "once, never over"
        assert house()["card_hold"] == 9
        os.environ.pop("CCA_CARRY_FROM")
        (t / "home" / "capcut-style.json").unlink()   # the rest of the demo starts from the defaults
        assert carry_over() == [] and house() == {}, "a test home never reaches the real old folder"
        assert copy_project("Take") == "Take - AI edit"
        try:
            write("Take", t)
            raise AssertionError("wrote the original")
        except SystemExit as e:
            assert "not an AI edit copy" in str(e)
        ed = t / "edit"
        (ed / "motion").mkdir(parents=True)
        save(ed / "decisions.json", [{"start": 0.5, "end": 2.5}, {"start": 3.0, "end": 5.5}])
        save(ed / "words.json", [{"text": t_, "start": s_, "end": s_ + 0.3, "type": "word"} for t_, s_ in
                                 [("Una", 0.2), ("ito", 0.8), ("ay", 1.2), ("test.", 1.6), ("Pangalawa,", 2.2),
                                  ("pul", 2.6), ("reason.", 3.0), ("Ikaw,", 3.6), ("ano?", 4.0)]])
        save(ed / "capcut.json", {"main": take.as_posix(), "fixes": {"pul": "full"}, "captions": True,
                                  "headline": {"text": "TEST", "until": "Pangalawa,"},
                                  "popups": [{"word": "Una", "text": "ONE"}, {"word": "Pangalawa,", "text": "TWO"}],
                                  "cta": {"word": "Ikaw,", "text": "ASK"},
                                  "broll": [{"start": 1.0, "end": 2.0, "file": roll.as_posix(), "from": 0.5, "scale": 1.333}],
                                  "sounds": {"popup": pop.as_posix(), "overlay": "pop"}, "music": {"name": pop.as_posix()}})
        assert write("Take - AI edit", ed) == 0
        d = load(pd.parent / "Take - AI edit" / "draft_content.json")
        assert abs(d["duration"] / 1e6 - 4.5) < 0.05, d["duration"]
        assert d["canvas_config"]["height"] == 1920
        caps = next(x for x in d["tracks"] if x["type"] == "text" and x["flag"] == 1)["segments"]
        texts = {x["recognize_text"] for x in d["materials"]["texts"] if x.get("type") == "subtitle"}
        assert any("full reason" in x for x in texts) and caps, texts
        head = next(s for x in d["tracks"] if x["type"] == "text" and x["flag"] == 0 for s in x["segments"] if s["target_timerange"]["start"] == 0)
        assert head["target_timerange"]["duration"] > 2_000_000   # a pop-up inside it does not cut the headline short
        roll_mat = next(v for v in d["materials"]["videos"] if v["path"].endswith("roll.mp4"))
        assert (roll_mat["width"], roll_mat["height"]) == (144, 192)
        assert load(pd.parent / "Take - AI edit" / "Timelines" / "TL" / "draft_content.json") == d
        assert write("Take - AI edit", ed) == 0   # a second write rebuilds, it never stacks
        assert len(load(pd.parent / "Take - AI edit" / "draft_content.json")["materials"]["videos"]) == len(d["materials"]["videos"])
        assert load(pd / "draft_content.json")["tracks"] == []   # the original is untouched
        # every animation that was made goes in, passed or not; a blank one or one that never rendered keeps its pop-up
        pl, ids = load(ed / "capcut.json"), ("01-miss", "02-blank", "03-none")
        (ed / "motion" / "01-miss").mkdir()
        made = shutil.copy(roll, ed / "motion" / "01-miss" / "clip.mp4")   # write counts a clip by its folder
        for cid, g in zip(ids, ({"pass": False, "render": Path(made).as_posix(), "gates": {"words": [False, "late"]}},
                                {"pass": False, "render": roll.as_posix(), "gates": {"not blank": [False, "blank"]}},
                                {"pass": False, "render": ""})):
            (ed / "motion" / cid).mkdir(exist_ok=True)
            save(ed / "motion" / cid / "gates.json", g)
            save(ed / "motion" / cid / "beat.json", {"start": 3.0, "dur": 1.0})
        save(ed / "capcut.json", {**pl, "motion": True, "popups": pl["popups"] + [
            {"word": w, "text": f"FALLBACK {n}", "hold": 0.3, "from_motion": c} for n, (c, w) in enumerate(zip(ids, ("ito", "ay", "test.")))]})
        assert write("Take - AI edit", ed) == 0
        ov = next(x for x in load(pd.parent / "Take - AI edit" / "draft_content.json")["tracks"] if x["name"] == "ai-overlays")
        wj = load(ed / "written.json")
        assert len(ov["segments"]) == 2 and wj["placed"] == ["01-miss"], (ov, wj["placed"])
        assert wj["parts"]["motion"] == 1 and wj["parts"]["popups"] == 4, wj["parts"]   # FALLBACK 0 stays off
        assert parts_written(ed, load(ed / "capcut.json"), None)["motion"] == 1
        # an animation resized, moved and trimmed by hand: learn proposes its size, height and the share kept;
        # untouched, it proposes nothing; a plan's length cuts each clip to that share
        assert wj["motion_tall"] == {"scale": 0.74, "y": 0.45, "length": 1.0} and wj["motion_len"] == {"01-miss": 1.0}, wj
        anim = lambda: [x for x in recipes_mod().proposals(ed)["items"] if x.get("key") == "motion_tall"]  # noqa: E731
        assert learn("Take - AI edit", ed) == 0 and not anim(), anim()
        ap = pd.parent / "Take - AI edit"
        da = load(ap / "draft_content.json")
        sa = next(s for x in da["tracks"] if x["name"] == "ai-overlays" for s in x["segments"] if s["target_timerange"]["start"] == 3_000_000)
        sa["clip"]["scale"], sa["clip"]["transform"]["y"] = {"x": 0.6, "y": 0.6}, 0.1
        sa["target_timerange"]["duration"] = sa["source_timerange"]["duration"] = 800_000
        for f in timeline_files(ap):
            if f.exists():
                save(f, da)
        assert learn("Take - AI edit", ed) == 0
        got = {x["field"]: (x["old"], x["new"]) for x in anim()}
        assert got == {"scale": (0.74, 0.6), "y": (0.45, 0.1), "length": (1.0, 0.8)}, got
        assert recipes_mod().label_of("motion_tall", "length", 1.0, 0.8) == "Animation (9:16) length kept: 80% (was 100%)"
        (ed / "learn.json").unlink()
        save(ed / "capcut.json", {**load(ed / "capcut.json"), "motion": {"length": 0.5}})
        assert write("Take - AI edit", ed) == 0
        sa = next(s for x in load(ap / "draft_content.json")["tracks"] if x["name"] == "ai-overlays" for s in x["segments"]
                  if s["target_timerange"]["start"] == 3_000_000)
        assert sa["target_timerange"]["duration"] == 500_000 and load(ed / "written.json")["motion_tall"]["length"] == 0.5
        for cid in ids:
            shutil.rmtree(ed / "motion" / cid)
        save(ed / "capcut.json", pl)
        # no take: two clips of footage, picked in story order, one of them talking; a wide canvas asked for
        fe = t / "footage"
        (fe / "transcripts").mkdir(parents=True)
        save(fe / "selects.json", [{"file": roll.as_posix(), "from": 1.0, "to": 3.0}, {"file": take.as_posix(), "from": 2.0, "to": 4.0}])
        save(fe / "transcripts" / "take.json", [{"text": "Narita!", "start": 2.5, "end": 3.0, "type": "word"},
                                               {"text": "gone", "start": 4.5, "end": 5.0, "type": "word"}])
        save(fe / "capcut.json", {"aspect": "16:9", "captions": True, "music": {"name": pop.as_posix()},
                                  "popups": [{"at": 0.2, "text": "MANILA"}]})
        assert assemble(fe) == 0
        assert load(fe / "decisions.json")[1] == {"file": take.as_posix(), "start": 2.0, "end": 4.0}
        assert load(fe / "words.json") == [{"text": "Narita!", "start": 2.5, "end": 3.0, "type": "word"}]
        # an end inside "gone" runs on past it; a start inside "Narita!" goes back to just before it
        save(fe / "selects.json", [{"file": take.as_posix(), "from": 2.7, "to": 4.7}])
        assert assemble(fe) == 0
        assert load(fe / "decisions.json") == [{"file": take.as_posix(), "start": 2.45, "end": 5.12}], load(fe / "decisions.json")
        assert [w["text"] for w in load(fe / "words.json")] == ["Narita!", "gone"]
        # a restart inside one pick: the first try goes, the second stays; repeat_ok keeps both
        say = lambda t, at: [{"text": x, "start": at + n * 0.3, "end": at + n * 0.3 + 0.25, "type": "word"}  # noqa: E731
                             for n, x in enumerate(t.split())]
        save(fe / "transcripts" / "take.json", say("Hi guys mag -isa lang ako", 0.5) + say("mag -isa lang ako and", 2.5))
        save(fe / "selects.json", [{"file": take.as_posix(), "from": 0.4, "to": 4.0}])
        assert assemble(fe) == 0
        dec, ws = load(fe / "decisions.json"), load(fe / "words.json")
        assert [w["text"] for w in ws] == ["Hi", "guys", "mag", "-isa", "lang", "ako", "and"], ws
        assert dec == [{"file": take.as_posix(), "start": 0.4, "end": 1.075}, {"file": take.as_posix(), "start": 2.375, "end": 4.0}], dec
        assert abs(ws[2]["start"] - 0.8) < 1e-6, "the try that stays: half its 0.25 s pause kept before it"
        save(fe / "selects.json", [{"file": take.as_posix(), "from": 0.4, "to": 4.0, "repeat_ok": True}])
        assert assemble(fe) == 0 and len(load(fe / "words.json")) == 11
        save(fe / "selects.json", [{"file": roll.as_posix(), "from": 1.0, "to": 3.0}, {"file": take.as_posix(), "from": 2.0, "to": 4.0}])
        save(fe / "transcripts" / "take.json", [{"text": "Narita!", "start": 2.5, "end": 3.0, "type": "word"},
                                               {"text": "gone", "start": 4.5, "end": 5.0, "type": "word"}])
        assert assemble(fe) == 0
        assert write("Take - AI edit", fe) == 0
        d = load(pd.parent / "Take - AI edit" / "draft_content.json")
        main_segs = next(x for x in d["tracks"] if x["type"] == "video" and x["flag"] == 0)["segments"]
        paths = {v["id"]: v["path"] for v in d["materials"]["videos"]}
        assert [Path(paths[s["material_id"]]).name for s in main_segs] == ["roll.mp4", "take.mp4"], main_segs
        assert abs(d["duration"] / 1e6 - 4.0) < 0.05 and d["canvas_config"]["width"] == 1920
        # voiceover first: its own track, the footage muted under it, an item card with no end up for the card hold
        save(fe / "capcut.json", {"aspect": "16:9", "voiceover": {"file": pop.as_posix()}, "captions": True,
                                  "popups": [{"at": 1.0, "text": "ITEM\n100", "role": "label", "hold": 1.0}],
                                  "broll": [{"start": 1.0, "file": roll.as_posix(), "scale": 0.4}]})
        assert write("Take - AI edit", fe) == 0
        dp = pd.parent / "Take - AI edit"
        d = load(dp / "draft_content.json")
        assert "ai-voiceover" in [x["name"] for x in d["tracks"]]
        assert all(s["volume"] == 0.0 for s in d["tracks"][0]["segments"])
        card_seg = next(x for x in d["tracks"] if x["name"] == "ai-overlays")["segments"][0]
        assert abs(card_seg["target_timerange"]["duration"] / 1e6 - 2.0) < 0.05
        # a screenshot in broll: write makes its 4 s clip in stills/ (the folder too), once
        shot = fe / "shot.png"
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=red:s=640x360", "-frames:v", "1", "-y",
                        str(shot)], check=True)
        clip = Path(still_clip(shot, fe))
        assert clip == fe / "stills" / "shot.mp4" and abs(probe(clip)[0] / 1e6 - 4.0) < 0.1 and probe(clip)[1] == 1080
        made = clip.stat().st_mtime
        assert still_clip(shot, fe) == clip.as_posix() and clip.stat().st_mtime == made, "made once"
        assert still_clip(roll.as_posix(), fe) == roll.as_posix(), "a video goes in as it is"
        # the user retouches the label (smaller, lime, no box) and the caption (lowercase, italic): learn keeps it,
        # and the next write starts from it
        for x in d["materials"]["texts"]:
            c = json.loads(x["content"])
            if "ITEM" in c["text"]:
                c["styles"][0].update(size=5, fill={"content": {"solid": {"color": rgb("#f0ff00")}}})
                x.update(content=json.dumps(c), background_style=0)
            elif x.get("type") == "subtitle":
                c["text"] = c["text"].lower()
                c["styles"][0]["italic"] = True
                x["content"] = json.dumps(c)
        for f in timeline_files(dp):
            if f.exists():
                save(f, d)
        save(fe / "capcut.json", {**load(fe / "capcut.json"), "recipe": "vo-vlog-wide"})
        assert learn("Take - AI edit", fe) == 0
        rec = recipes_mod()
        props = rec.proposals(fe)["items"]
        assert props and all(x["suggest"] == ["vo-vlog-wide"] for x in props), props
        assert "label_wide" not in rec.style("vo-vlog-wide"), "nothing saved before the user decides"
        assert any(x["key"] == "label_wide" and x["field"] == "size" and x["new"] == 5 for x in props)
        assert not any(x["key"] in ("label", "captions", "label_tall") for x in props), "a 16:9 retouch stays 16:9"
        for x in props:   # the user: everything to this recipe only
            rec.decide(fe, x["n"], ["vo-vlog-wide"])
        hs = rec.style("vo-vlog-wide")
        assert hs["label_wide"]["size"] == 5 and hs["label_wide"]["color"] == "#f0ff00" and hs["label_wide"]["box"] is None, hs
        assert hs["captions_wide"]["italic"] and hs["captions_wide"]["lowercase"], hs
        assert not any(x["key"] == "volumes" for x in props), "volumes the user left alone are not proposed"
        assert not any(x.get("old") == x.get("new") for x in props), props
        assert "label_wide" not in rec.style("talking-head"), "a recipe learns alone"
        assert any("Price label (16:9)" in x["change"] for x in rec.history("vo-vlog-wide"))
        assert write("Take - AI edit", fe) == 0
        d = load(dp / "draft_content.json")
        lab = next(x for x in d["materials"]["texts"] if "ITEM" in x["content"])
        assert json.loads(lab["content"])["styles"][0]["size"] == 5 and lab["background_style"] == 0
        sub = next(x for x in d["materials"]["texts"] if x.get("type") == "subtitle")
        assert json.loads(sub["content"])["text"] == "narita!" and json.loads(sub["content"])["styles"][0].get("italic"), sub["content"]
        # zoom cuts: every other jump cut punched in, a punch word splits its piece, a gone or late word is skipped;
        # learn says nothing of an untouched write, proposes the size the user changed, and the untick when all go
        pl = load(ed / "capcut.json")
        save(ed / "capcut.json", {**pl, "zooms": {"scale": 1.2, "on": "every_cut"},
                                  "punches": [{"word": "ito"}, {"word": "ano?"}, {"word": "nowhere"}]})
        assert write("Take - AI edit", ed) == 0
        dz = load(dp / "draft_content.json")
        main_z = next(x for x in dz["tracks"] if x["type"] == "video" and x["flag"] == 0)["segments"]
        got = [(round(x["target_timerange"]["start"] / 1e6, 2), round(x["clip"]["scale"]["x"], 2)) for x in main_z]
        assert got == [(0.0, 1.0), (0.8, 1.2), (2.0, 1.2)], got   # "ano?" is too near the end, "nowhere" is gone
        assert sum(x["target_timerange"]["duration"] for x in main_z) == dz["duration"], "the split keeps the length"
        wz = load(ed / "written.json")
        assert wz["parts"]["zooms"] == 2 and wz["zoom_tall"] == {"scale": 1.2, "on": "every_cut"}, wz
        assert learn("Take - AI edit", ed) == 0
        assert not [x for x in recipes_mod().proposals(ed)["items"] if "zoom" in x.get("key", "") + x.get("part", "")]
        for x in main_z:
            if zoomed(x):
                x["clip"]["scale"] = {"x": 1.35, "y": 1.35}
        for f in timeline_files(dp):
            if f.exists():
                save(f, dz)
        assert learn("Take - AI edit", ed) == 0
        zp = [x for x in recipes_mod().proposals(ed)["items"] if x.get("key") == "zoom_tall"]
        assert zp and zp[0]["field"] == "scale" and zp[0]["new"] == 1.35, zp
        for x in main_z:
            x["clip"]["scale"] = {"x": 1.0, "y": 1.0}
        for f in timeline_files(dp):
            if f.exists():
                save(f, dz)
        assert learn("Take - AI edit", ed) == 0
        zt = [x for x in recipes_mod().proposals(ed)["items"] if x.get("kind") == "tick" and x["part"] == "zooms"]
        assert zt and not zt[-1]["on"], zt
        save(ed / "capcut.json", pl)
        (ed / "learn.json").unlink()
        # music swapped by hand, laid in back to back pieces each under half the edit, is still the music
        piece = lambda name, dur, kind="music": ("", {"type": kind, "name": name}, {"target_timerange": {"duration": dur}})
        assert long_music([piece("Chill", 30), piece("Chill", 30), piece("Click", 90, "sound"), piece("Short", 20)], 100) == {"Chill"}
        # card time: only a card with no end says how long cards stay up. A photo the plan gave an end never does;
        # a card with no end the user held longer does
        hold = lambda: [x for x in rec.proposals(fe)["items"] if x["key"] == "card_hold" and not x.get("done")]
        assert not hold(), "the card kept the house time"
        pl = load(fe / "capcut.json")
        save(fe / "capcut.json", {**pl, "broll": [dict(pl["broll"][0], end=pl["broll"][0]["start"] + 3.0)]})
        assert write("Take - AI edit", fe) == 0 and learn("Take - AI edit", fe) == 0
        assert not hold(), "a photo with its own end is not a card time"
        save(fe / "capcut.json", pl)
        assert write("Take - AI edit", fe) == 0
        d = load(dp / "draft_content.json")
        seg = next(x for x in d["tracks"] if x["name"] == "ai-overlays")["segments"][0]
        seg["target_timerange"]["duration"] = seg["source_timerange"]["duration"] = 3_000_000
        for f in timeline_files(dp):
            if f.exists():
                save(f, d)
        assert learn("Take - AI edit", fe) == 0
        assert [x["new"] for x in hold()] == [3.0], hold()
        assert write("Take - AI edit", fe) == 0
        d = load(dp / "draft_content.json")
        # parts: write counts what it put in; the user deletes the photo and every text card, and learn proposes
        # their ticks (never a rule), the cards as one tick, and an unchanged part says nothing
        assert load(fe / "written.json")["parts"]["broll"] == 1 and load(fe / "written.json")["parts"]["popups"] == 1
        d["tracks"] = [t for t in d["tracks"] if t.get("name") != "ai-overlays" and not (t["type"] == "text" and t.get("flag") != 1)]
        for f in timeline_files(dp):
            if f.exists():
                save(f, d)
        assert learn("Take - AI edit", fe) == 0
        ticks = {x["part"]: x for x in rec.proposals(fe)["items"] if x["kind"] == "tick" and not x.get("done")}
        assert set(ticks) == {"broll", "popups"} and not ticks["broll"]["on"], ticks
        assert ticks["broll"]["suggest"] == ["vo-vlog-wide"] and "unticked when a new edit starts" in ticks["broll"]["label"]
        rec.decide(fe, ticks["popups"]["n"], ["vo-vlog-wide"])
        assert "popups" not in rec.get("vo-vlog-wide")["add"]
        rec.undecide(fe, ticks["popups"]["n"])
        assert "popups" in rec.get("vo-vlog-wide")["add"]
    print("demo ok")
    return 0


def main(argv):
    for stream in (sys.stdout, sys.stderr):   # names like "♬ lo-fi" would stop a cp1252 console mid-list
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    if not argv:
        print(__doc__); return 2
    cmd, rest = argv[0], argv[1:]
    if cmd == "doctor": return doctor()
    if cmd == "projects": return projects()
    if cmd == "media": return media(rest[0])
    if cmd == "sounds": return sounds()
    if cmd == "copy": return 0 if copy_project(rest[0]) else 1
    if cmd == "new":
        import newproject
        return newproject.main(argv)
    if cmd == "sheets":
        step = int(rest.pop(rest.index("--step") + 1)) if "--step" in rest else 10
        rest = [x for x in rest if x != "--step"]
        return 0 if sheets(rest[0], rest[1:], step=step) else 1
    if cmd == "footage":
        size = int(rest.pop(rest.index("--batch") + 1)) if "--batch" in rest else 15
        flags = {x for x in rest if x.startswith("--")}
        rest = [x for x in rest if not x.startswith("--")]
        return footage(rest[0], rest[1], transcribe="--no-transcribe" not in flags, scout_too="--no-scout" not in flags,
                       size=size)
    if cmd == "scout": return scout(rest[0])
    if cmd == "broll": return broll(rest[0], rest[1:])
    if cmd == "assemble": return assemble(rest[0])
    if cmd == "voiceover":
        script = rest.pop(rest.index("--script") + 1) if "--script" in rest else None
        rest = [x for x in rest if x != "--script"]
        return voiceover(rest[0], rest[1], script)
    if cmd == "write": return write(rest[0], rest[1])
    if cmd == "learn": return learn(rest[0], rest[1])
    if cmd == "check": return check(rest[0])
    if cmd == "demo": return demo()
    print(__doc__); return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]) or 0)

#!/usr/bin/env python3
"""Pick from my video library: a shortlist of clips for one video, chosen from the user's clip master list (a CSV,
one row per clip) by reading the text only. No video is opened and nothing is copied: the picks are paths to the
files where they already are, and New from clips makes the CapCut project from them.

    library.csv (Settings: Video library)   one row per clip. A row's file is <csv folder>/<Folder>/<File Name>
                                            ("Path" or "File" columns work too); the other columns describe it.

Two small Sonnet turns, text in and JSON out, no tools:
  1. events: one line per event or trip (its dates, clips, people, topics); Sonnet names the ones the video needs
     and how many clips to pick.
  2. clips: the rows of those events, compact, one a line (in parts of 450 when there are more, run at once);
     Sonnet picks the clips and says why each one.

    python3 library.py check <library.csv>                     rows, files on disk, events
    python3 library.py pick <library.csv> <aspect> "<notes>"   the shortlist, as JSON (runs Sonnet)
    python3 library.py demo

CCA_CLAUDE overrides the claude command (the demo's stand-in), CCA_TASK_MODEL the model (sonnet). Stdlib only.
"""
import csv
import io
import json
import os
import re
import subprocess
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import claudecmd  # noqa: E402

MEDIA = {".mp4", ".mov", ".m4v", ".mkv", ".avi", ".mts", ".jpg", ".jpeg", ".png", ".heic", ".webp"}
# columns that only locate a file or track its use: never shown to Sonnet
LOCATE = {"folder", "file name", "file", "filename", "path", "used in", "source", "local time"}
PART = 450   # rows per Sonnet turn in step 2

_cache = {}


def _col(row_keys, *names):
    """The first column whose name is one of names (case and spaces ignored)."""
    norm = {re.sub(r"\s+", " ", k.strip().lower()): k for k in row_keys}
    for n in names:
        if n in norm:
            return norm[n]
    return None


def find_csv(path):
    """The library CSV a path names: the file itself, or the one CSV in a folder whose name says masterlist,
    library or catalog. None when there is no such single file."""
    p = Path(str(path).strip().strip('"'))
    if p.is_file():
        return p if p.suffix.lower() == ".csv" else None
    if not p.is_dir():
        return None
    hits = [x for x in p.glob("*.csv") if re.search(r"master|library|catalog", x.name, re.I)]
    return hits[0] if len(hits) == 1 else None


def load(csv_path):
    """Every row of the library, with "id" (c1, c2...) and "path" (the file it names). Cached by mtime."""
    p = Path(csv_path)
    key = (str(p), p.stat().st_mtime)
    if _cache.get("key") == key:
        return _cache["rows"]
    text = p.read_text(encoding="utf-8-sig", errors="replace")
    rows = list(csv.DictReader(io.StringIO(text)))
    if not rows:
        raise ValueError(f"{p.name} has no rows")
    keys = list(rows[0].keys())
    fcol, ncol, pcol = _col(keys, "folder"), _col(keys, "file name", "filename", "file"), _col(keys, "path")
    if not ncol and not pcol:
        raise ValueError(f"{p.name} has no File Name or Path column, so its rows can't be found on disk")
    out = []
    for i, r in enumerate(rows, 1):
        r = {k: (v or "").strip() for k, v in r.items() if k}
        if pcol and r.get(pcol):
            f = Path(r[pcol])
            f = f if f.is_absolute() else p.parent / f
        elif r.get(ncol):
            f = p.parent / r[fcol] / r[ncol] if fcol and r.get(fcol) else p.parent / r[ncol]
        else:
            continue
        if f.suffix.lower() not in MEDIA:
            continue
        out.append(r | {"id": f"c{i}", "path": str(f)})
    _cache.update(key=key, rows=out)
    return out


def info(csv_path):
    """For Settings: how many rows, how many files are on disk, how many events."""
    rows = load(csv_path)
    return {"rows": len(rows), "on_disk": sum(Path(r["path"]).is_file() for r in rows), "events": len(events(rows))}


def event_key(rows):
    keys = list(rows[0].keys()) if rows else []
    return _col(keys, "event / trip", "event", "trip") or _col(keys, "folder")


def events(rows):
    """One summary per event (or folder): name, clips, dates, kinds, vertical clips, people, topics, places."""
    ek = event_key(rows)
    if not ek:
        return []
    keys = list(rows[0].keys())
    dk, tk, ok = _col(keys, "date"), _col(keys, "type"), _col(keys, "orientation")
    pk, topk, lk = _col(keys, "people"), _col(keys, "topic"), _col(keys, "location")
    groups = {}
    for r in rows:
        groups.setdefault(r.get(ek) or "(no event)", []).append(r)
    out = []
    for name, rs in groups.items():
        top = lambda k, n: [x for x, _ in Counter(  # noqa: E731
            w.strip() for r in rs for w in re.split(r"[,;]", r.get(k) or "") if w.strip() and w.strip().lower() != "none").most_common(n)] if k else []
        dates = sorted(r.get(dk) for r in rs if dk and r.get(dk))
        out.append({"event": name, "clips": len(rs), "dates": f"{dates[0]} to {dates[-1]}" if dates and dates[0] != dates[-1] else (dates[0] if dates else ""),
                    "kinds": dict(Counter(r.get(tk) for r in rs if tk and r.get(tk)).most_common(4)),
                    "vertical": sum("vert" in (r.get(ok) or "").lower() or "9:16" in (r.get(ok) or "") for r in rs) if ok else None,
                    "people": top(pk, 6), "topics": top(topk, 3), "places": top(lk, 2)})
    return out


def row_line(r, cols):
    vals = [re.sub(r"\s+", " ", r.get(c) or "") for c in cols]
    return r["id"] + " | " + " | ".join(vals)


def shown_cols(rows):
    return [k for k in rows[0].keys() if k not in ("id", "path") and k.strip().lower() not in LOCATE]


def brief_head(notes, script, aspect):
    shape = "vertical 9:16" if aspect != "16:9" else "horizontal 16:9"
    return "\n".join([
        f"A creator is making a new {shape} video from his own clip library. Pick the footage for it.",
        "", "What he wants (his own words, they lead every choice):", notes.strip() or "(no notes)",
        *(["", "The script:", script.strip()] if script.strip() else []),
    ])


def brief_events(notes, script, aspect, evs):
    lines = [brief_head(notes, script, aspect), "",
             "The library's events, one a line (clips in it; dates; kinds of clip; vertical clips; people; topics; places):"]
    for i, e in enumerate(evs, 1):
        lines.append(f"e{i} | {e['event']} | {e['clips']} clips | {e['dates']} | "
                     + ", ".join(f"{k} {v}" for k, v in e["kinds"].items())
                     + (f" | {e['vertical']} vertical" if e["vertical"] is not None else "")
                     + f" | people: {', '.join(e['people']) or '-'} | topics: {', '.join(e['topics']) or '-'} | places: {', '.join(e['places']) or '-'}")
    lines += ["", "Name every event whose clips could serve this video (be generous: a clip of him with the people or the",
              "kind of moment he describes can sit in any event). Then say how many clips to shortlist in all: about three",
              "times the shots the video needs, so the edit has choice (a 1-3 minute video: 40 to 70).",
              'Answer with JSON only: {"events": [{"id": "e3", "why": "short reason"}], "target": 60}']
    return "\n".join(lines)


def brief_clips(notes, script, aspect, cols, part, want):
    vertical = aspect != "16:9"
    lines = [brief_head(notes, script, aspect), "",
             "Clips from his library, one a line. Columns: id | " + " | ".join(cols), *[row_line(r, cols) for r in part], "",
             f"Pick about {want} clips for this video from these lines (fewer if fewer fit). Prefer clips that match the script",
             "and what he asked for, good quality, a strong best moment, and variety (different places, people and shots).",
             ("It is a vertical video: vertical clips first, though a horizontal clip with the subject in the middle can be cropped."
              if vertical else "It is a horizontal video: horizontal clips first."),
             "Keep clips where someone talks on camera only when the notes or script call for it.",
             'Answer with JSON only: {"picks": [{"id": "c12", "why": "what it shows and which part of the video it serves, under 15 words"}]}']
    return "\n".join(lines)


def ask(text, log=None):
    """One Sonnet turn: the brief on stdin, no tools, JSON back."""
    cmd = claudecmd.base() + ["-p", "--model", os.environ.get("CCA_TASK_MODEL", "sonnet"), *claudecmd.LEAN,
                              "--disable-slash-commands", "--tools", "", "--output-format", "json"]
    r = subprocess.run(cmd, input=text, capture_output=True, text=True, encoding="utf-8", timeout=900,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if log:
        with open(log, "a", encoding="utf-8") as f:
            f.write(f"--- {time.strftime('%H:%M:%S')} exit {r.returncode}\n{r.stdout[-4000:]}\n{r.stderr[-2000:]}\n")
    try:
        res = json.loads(r.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        raise RuntimeError(f"Sonnet gave no answer (exit {r.returncode}): {(r.stderr or r.stdout)[-200:].strip()}")
    said = str(res.get("result") or "")
    if res.get("is_error"):
        raise RuntimeError(f"Claude stopped: {said[:200]}. Try again later")
    try:
        return json.loads(said[said.index("{"): said.rindex("}") + 1])
    except ValueError:
        raise RuntimeError(f"Sonnet's answer was not JSON: {said[:200]}")


def pick(csv_path, notes="", script="", aspect="9:16", log=None):
    """The shortlist: {"events": [{"event", "why", "clips"}], "picks": [row + "why"], "looked_at": n}.
    Only clips whose files are on disk are offered."""
    rows = [r for r in load(csv_path) if Path(r["path"]).is_file()]
    if not rows:
        raise ValueError("None of the library's files are on disk: check the Video library in Settings")
    evs, ek = events(rows), event_key(rows)
    chosen, target = rows, 60
    ev_out = []
    if len(evs) > 1:
        a = ask(brief_events(notes, script, aspect, evs), log)
        ids = [str(x.get("id") or "") for x in a.get("events") or [] if isinstance(x, dict)]
        named = {evs[int(i[1:]) - 1]["event"]: x.get("why") or "" for i, x in zip(ids, a.get("events") or [])
                 if re.fullmatch(r"e\d+", i) and 0 < int(i[1:]) <= len(evs)}
        if named:
            chosen = [r for r in rows if (r.get(ek) or "(no event)") in named]
            ev_out = [{"event": e, "why": w, "clips": sum((r.get(ek) or "(no event)") == e for r in chosen)} for e, w in named.items()]
        try:
            target = max(10, min(150, int(a.get("target") or 60)))
        except (TypeError, ValueError):
            pass
    cols = shown_cols(chosen)
    parts = [chosen[i:i + PART] for i in range(0, len(chosen), PART)]
    wants = [max(3, round(target * len(p) / len(chosen))) for p in parts]
    with ThreadPoolExecutor(max_workers=min(4, len(parts))) as ex:
        answers = list(ex.map(lambda pw: ask(brief_clips(notes, script, aspect, cols, *pw), log), zip(parts, wants)))
    by_id, picks, seen = {r["id"]: r for r in chosen}, [], set()
    for a in answers:
        for x in a.get("picks") or []:
            i = str((x or {}).get("id") or "") if isinstance(x, dict) else ""
            if i in by_id and i not in seen:
                seen.add(i)
                picks.append(by_id[i] | {"why": str(x.get("why") or "")[:200]})
    if not picks:
        raise RuntimeError("Sonnet picked no clips from the library. Say more in the notes about what the video needs")
    order = {r["id"]: k for k, r in enumerate(rows)}   # the library's own order: shot order within each event
    picks.sort(key=lambda r: order[r["id"]])
    return {"events": ev_out, "picks": picks, "looked_at": len(chosen), "target": target}


def picks_csv(picks):
    """The picked rows as the job's catalog: the library's columns plus "Why picked"."""
    cols = [k for k in picks[0].keys() if k not in ("id", "path", "why")] + ["Why picked"]
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=cols, extrasaction="ignore")
    w.writeheader()
    for r in picks:
        w.writerow({k: r.get(k, "") for k in cols} | {"Why picked": r.get("why", "")})
    return buf.getvalue()


def summary(sl, ek):
    """What the job's chat says about the picks: how many, from which events, and that nothing was copied."""
    n, per = len(sl["picks"]), Counter(r.get(ek) or "(no event)" for r in sl["picks"]) if ek else Counter()
    lines = [f"I picked {n} clips from your video library for this video, out of the {sl['looked_at']} I read. "
             "The project uses them where they are: nothing was copied."]
    if per:
        lines.append("From: " + "; ".join(f"{e} ({k})" for e, k in per.most_common()) + ".")
    lines.append("Why I picked each one is in the clip catalog's Why picked column, and I plan the story from it.")
    return "\n".join(lines)


# ---------------------------------------------------------------- demo

def demo():
    import tempfile
    t = Path(tempfile.mkdtemp())
    for folder, n in (("Mentor Trip - Batangas", 4), ("Japan Day 1", 3)):
        (t / folder).mkdir()
        for k in range(n):
            (t / folder / f"clip{k}.MOV").write_bytes(b"x")
    rows = [["Date", "Event / Trip", "Type", "Description", "People", "Orientation", "Folder", "File Name", "Used In"]]
    for k in range(4):
        rows.append(["2026-06-01", "Mentor trip Batangas", "VLOG", f"Wayne and mentor talk {k}", "Wayne, mentor", "Vertical 9:16", "Mentor Trip - Batangas", f"clip{k}.MOV", ""])
    for k in range(3):
        rows.append(["2026-02-01", "Japan trip", "BROLL", f"Street {k}", "None", "Horizontal 16:9", "Japan Day 1", f"clip{k}.MOV", ""])
    rows.append(["2026-02-01", "Japan trip", "BROLL", "gone", "None", "Horizontal", "Japan Day 1", "missing.MOV", ""])
    rows.append(["2026-02-01", "Japan trip", "NOTE", "not media", "None", "", "Japan Day 1", "readme.txt", ""])
    lib = t / "Video Library - Clip Masterlist.csv"
    with open(lib, "w", newline="", encoding="utf-8-sig") as f:
        csv.writer(f).writerows(rows)
    assert find_csv(t) == lib and find_csv(lib) == lib and find_csv(t / "nope") is None
    got = load(lib)
    assert len(got) == 8 and got[0]["path"] == str(t / "Mentor Trip - Batangas" / "clip0.MOV")   # readme.txt dropped
    assert info(lib) == {"rows": 8, "on_disk": 7, "events": 2}
    ev = events(got)
    assert ev[0]["event"] == "Mentor trip Batangas" and ev[0]["clips"] == 4 and ev[0]["vertical"] == 4 and "mentor" in ev[0]["people"]
    assert "Used In" not in shown_cols(got) and "File Name" not in shown_cols(got) and "Description" in shown_cols(got)
    b = brief_clips("me with my mentor", "", "9:16", shown_cols(got), got[:2], 2)
    assert "c1 | 2026-06-01 | Mentor trip Batangas" in b and "clip0.MOV" not in b

    # a stand-in Sonnet: events -> the mentor event; clips -> every c id it is shown, with an unknown one mixed in
    stand = t / "stand.py"
    stand.write_text(
        "import sys, json, re\n"
        "t = sys.stdin.read()\n"
        "if 'Name every event' in t:\n"
        "    a = {'events': [{'id': 'e1', 'why': 'him with his mentor'}], 'target': 3}\n"
        "else:\n"
        "    ids = re.findall(r'^(c\\d+) \\|', t, re.M)\n"
        "    a = {'picks': [{'id': i, 'why': 'with the mentor'} for i in ids] + [{'id': 'c999', 'why': 'x'}]}\n"
        "print(json.dumps({'result': 'Here: ' + json.dumps(a), 'is_error': False}))\n", encoding="utf-8")
    os.environ["CCA_CLAUDE"] = json.dumps([sys.executable, str(stand)])
    sl = pick(lib, "me being mentored", aspect="9:16", log=t / "log.txt")
    assert [r["id"] for r in sl["picks"]] == ["c1", "c2", "c3", "c4"], sl["picks"]   # only the mentor event, c999 dropped
    assert sl["events"] == [{"event": "Mentor trip Batangas", "why": "him with his mentor", "clips": 4}] and sl["looked_at"] == 4
    assert all(Path(r["path"]).is_file() for r in sl["picks"])
    c = picks_csv(sl["picks"])
    assert c.splitlines()[0].endswith("Why picked") and "with the mentor" in c and "c1" not in c.splitlines()[0]
    s = summary(sl, event_key(got))
    assert "picked 4 clips" in s and "Mentor trip Batangas (4)" in s, s
    print("library demo: ok")


def main(argv):
    if not argv or argv[0] == "demo":
        return demo()
    if argv[0] == "check":
        print(json.dumps(info(find_csv(argv[1])), indent=1))
    elif argv[0] == "pick":
        sl = pick(find_csv(argv[1]), notes=argv[3] if len(argv) > 3 else "", aspect=argv[2])
        print(json.dumps({"events": sl["events"], "target": sl["target"], "looked_at": sl["looked_at"],
                          "picks": [{"id": r["id"], "path": r["path"], "why": r["why"]} for r in sl["picks"]]}, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1:])

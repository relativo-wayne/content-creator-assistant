"""Place recorded voiceover takes on a CapCut AI-edit timeline and duck the footage under them.

    py vo_insert.py measure <file> [<file> ...]
        Prints each take's length, loudness (LUFS) and peak (dB), and the volume that brings it to the house level.

    py vo_insert.py plan <edit_dir> <placements.json> [--duck 0.08] [--fixes fixes.json]
        placements.json: [{"file": "C:/.../take.mp3", "at": 33.4, "duck_until": 161.0?, "duck_from": 0.0?,
                           "volume": 1.74?, "words": "<edit_dir>/vo/vo02.json"?}]
        On the FIRST run it backs up decisions.json, words.json and capcut.json to *.before-vo.json, and every run starts
        from those backups, so it can be run again safely. It then:
          - splits the cut's ranges at every voiceover's start and end and sets the footage under it to --duck
            (from `at`-0.1 to the end of the take + 0.1, or to duck_until / from duck_from for a MUTE range);
            everything else stays at 1.0
          - drops on-camera caption words that are under a duck, and adds the voiceover's own words (from `words`,
            a transcribe.py output) moved onto the cut's clock, with fixes.json spelling fixes ({"wrong": "right"})
          - writes capcut.json "voiceover": {"pieces": [...]} (each take its own movable clip, with its volume)
        Then run capcut.py write.

    py vo_insert.py volumes <project_dir> <placements.json>
        Sets only the voiceover clip volumes in a CapCut project that the user has already hand-edited (CapCut
        closed), leaving every other change alone.

    py vo_insert.py demo
        Self-check (needs ffmpeg).
"""
import json
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path

TARGET_LUFS = -22.7   # what the user's own hand-set voiceover levels averaged
PEAK_CAP = -1.8       # dB: most of the take sits well under the limit, only the loudest bits come close


def ffmeasure(f):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(f), "-af", "ebur128=peak=sample,volumedetect",
                        "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    lufs = float(re.findall(r"\bI:\s+(-?[\d.]+) LUFS", r)[-1])
    peak = float(re.search(r"max_volume: (-?[\d.]+) dB", r).group(1))
    dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                                         "csv=p=0", str(f)]).decode().strip())
    gain = min(TARGET_LUFS - lufs, PEAK_CAP - peak)
    gain = min(gain, 12.0)   # at most 4x (+12 dB): a take that needs more was recorded too quietly, re-export it
    return {"dur": dur, "lufs": lufs, "peak": peak, "volume": round(10 ** (gain / 20), 2),
            "after_lufs": round(lufs + gain, 1), "after_peak": round(peak + gain, 1)}


def load(p):
    return json.load(open(p, encoding="utf-8"))


def save(p, d, **kw):
    json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, **kw)


def plan(ed, placements, duck=0.08, fixes=None):
    ed = Path(ed)
    for n in ("decisions", "words", "capcut"):
        b = ed / f"{n}.before-vo.json"
        if not b.exists():
            shutil.copy2(ed / f"{n}.json", b)
    dec = load(ed / "decisions.before-vo.json")
    total = sum(r["end"] - r["start"] for r in dec)
    pl = sorted(load(placements) if isinstance(placements, (str, Path)) else placements, key=lambda p: p["at"])
    ducks = []
    for p in pl:
        m = ffmeasure(p["file"])
        p.setdefault("volume", m["volume"])
        s = p.get("duck_from", max(0.0, p["at"] - 0.1))
        e = max(p["at"] + m["dur"] + 0.1, p.get("duck_until", 0))
        ducks.append((s, min(e, total)))
        if p["at"] + m["dur"] > total + 0.05:
            print(f"WARNING: {Path(p['file']).name} runs {p['at'] + m['dur'] - total:.1f}s past the end; it is cut off")
    under = lambda t: any(s <= t < e for s, e in ducks)

    out, pos = [], 0.0
    for r in dec:
        a, b = pos, pos + r["end"] - r["start"]
        cuts = sorted({a, b} | {t for s, e in ducks for t in (s, e) if a + 0.05 < t < b - 0.05})
        for x, y in zip(cuts, cuts[1:]):
            out.append({**r, "start": r["start"] + x - a, "end": r["start"] + y - a,
                        "volume": duck if under((x + y) / 2) else 1.0})
        pos = b
    save(ed / "decisions.json", out, indent=1)

    fx = load(fixes) if fixes else {}
    words = [w for w in load(ed / "words.before-vo.json") if not under(w["start"])]
    for p in pl:
        if not p.get("words"):
            continue
        vw = load(p["words"])
        for w in (vw if isinstance(vw, list) else vw["words"]):
            t = w["text"].strip()
            core = t.rstrip(".,?!")
            if core in fx:
                t = fx[core] + t[len(core):] if fx[core] else ""
            if t:
                words.append({**w, "text": t, "start": round(w["start"] + p["at"], 3), "end": round(w["end"] + p["at"], 3)})
    words.sort(key=lambda w: w["start"])
    save(ed / "words.json", words, indent=0)

    c = load(ed / "capcut.before-vo.json")
    c["voiceover"] = {"pieces": [{"file": Path(p["file"]).as_posix(), "at": p["at"], "volume": p["volume"]} for p in pl],
                      "volume": 1.0}
    save(ed / "capcut.json", c, indent=1)
    lo = sum(r["end"] - r["start"] for r in out if r["volume"] < 1)
    print(f"{len(pl)} takes; {len(dec)} -> {len(out)} ranges; footage at {duck:.0%} for {lo:.1f}s of {total:.1f}s; "
          f"{len(words)} caption words -> decisions.json, words.json, capcut.json")
    for s, e in ducks:
        print(f"  duck {s:6.1f} - {e:6.1f}")


def volumes(project_dir, placements):
    pd = Path(project_dir)
    want = {Path(p["file"]).name: p["volume"] for p in load(placements)}
    for f in [pd / "draft_content.json", *pd.glob("Timelines/*/draft_content.json")]:
        d = load(f)
        mats = {m["id"]: m for m in d["materials"].get("audios", [])}
        n = 0
        for t in d["tracks"]:
            for s in t["segments"] if t["type"] == "audio" else []:
                name = Path(mats.get(s["material_id"], {}).get("path", "")).name
                if name in want:
                    s["volume"], n = want[name], n + 1
        save(f, d, separators=(",", ":"))
        print(f"{f}: {n} voiceover volumes set")


def demo():
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        take = t / "take1.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=frequency=300:duration=3", "-y", str(take)],
                       check=True)
        m = ffmeasure(take)
        assert abs(m["dur"] - 3.0) < 0.1 and 0 < m["volume"] <= 3.99, m
        ed = t / "edit"
        ed.mkdir()
        save(ed / "decisions.json", [{"file": "a.mp4", "start": 0.0, "end": 10.0}, {"file": "b.mp4", "start": 5.0, "end": 15.0}])
        save(ed / "words.json", [{"text": "hello", "start": 1.0, "end": 1.4}, {"text": "there", "start": 12.0, "end": 12.4}])
        save(ed / "capcut.json", {"aspect": "16:9"})
        save(t / "vo1.json", [{"text": "Eno", "start": 0.2, "end": 0.5}, {"text": "din", "start": 0.5, "end": 0.7}])
        pl = [{"file": take.as_posix(), "at": 11.0, "words": (t / "vo1.json").as_posix()}]
        save(t / "fixes.json", {"Eno": "Enoden", "din": ""})
        for _ in range(2):   # a second run starts from the backups: the same result
            plan(ed, [dict(p) for p in pl], 0.08, t / "fixes.json")
            dec = load(ed / "decisions.json")
            assert [(r["file"], round(r["end"] - r["start"], 1), r["volume"]) for r in dec] ==                 [("a.mp4", 10.0, 1.0), ("b.mp4", 0.9, 1.0), ("b.mp4", 3.2, 0.08), ("b.mp4", 5.9, 1.0)], dec
            w = load(ed / "words.json")
            assert [x["text"] for x in w] == ["hello", "Enoden"] and w[1]["start"] == 11.2, w
            c = load(ed / "capcut.json")
            assert c["voiceover"]["pieces"][0]["at"] == 11.0 and c["aspect"] == "16:9"
    print("vo_insert demo ok")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or "--help" in a or "-h" in a:
        sys.exit(__doc__)
    if a[0] == "measure":
        for f in a[1:]:
            m = ffmeasure(f)
            print(f"{Path(f).name}  {m['dur']:5.1f}s  {m['lufs']:6.1f} LUFS  peak {m['peak']:5.1f}  -> volume {m['volume']}"
                  f"  ({m['after_lufs']} LUFS, peak {m['after_peak']})")
    elif a[0] == "plan":
        duck = float(a[a.index("--duck") + 1]) if "--duck" in a else 0.08
        fixes = a[a.index("--fixes") + 1] if "--fixes" in a else None
        plan(a[1], a[2], duck, fixes)
    elif a[0] == "volumes":
        volumes(a[1], a[2])
    elif a[0] == "demo":
        demo()
    else:
        sys.exit(__doc__)

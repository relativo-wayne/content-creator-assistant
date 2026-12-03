#!/usr/bin/env python3
"""Word-timed transcription of a take or a clip, free and local (faster-whisper).

    py transcribe.py <media> <out.json> [--lang tl] [--script script.md]
    py transcribe.py batch <out_dir> <media>... [--lang tl] [--all]
                                 every clip of a footage-only edit in one run (the model loads once): for each
                                 clip with sound <out_dir>/<stem>.json (the words) and <stem>.txt (its phrases,
                                 "m:ss.s text" a line, what a reader needs), and <out_dir>/index.json: per clip its
                                 language, how sure Whisper was of it, its word count, and "noise": true when no
                                 one talks: a language that is not the creator's (CCA_SPEECH_LANGS, "tl,en") or
                                 Whisper under 60% sure (wind and crowd come out as a few words of Nynorsk,
                                 Russian or Korean). The language is checked first (a second a clip), so a clip
                                 that is only noise is never transcribed and gets no files. Clips with no sound
                                 are left out. --all transcribes every clip with sound, each exactly as
                                 `transcribe.py <media> <out.json>` would (no noise check): voiceover takes.
    py transcribe.py relisten <media> <out.json> <a-b>... [--lang tl]
                                 each window (seconds) of the media transcribed on its own, the model loaded once:
                                 {"a-b": [words in the media's seconds]}. cut.py prep uses it where the whole-take
                                 pass squeezed a retake into one long word (Whisper hears a short window afresh)
    py transcribe.py setup       make the app's own Python for this (venv in the data folder), install faster-whisper
                                 and the model (about 500 MB), saying so first
    py transcribe.py doctor      is it ready?
    py transcribe.py demo        self-check (no model needed)

Writes [{"text": "Una,", "start": 0.42, "end": 0.71, "type": "word"}, ...]: every word with its punctuation, in
seconds of the media. Taglish is fine: the language is detected unless --lang names it. --script hands the start
of the user's script to the model as a hint, so names and jargon come out spelled as written.

Runs in the app's own Python (~/.content-creator-assistant/venv) when this one has no faster-whisper. The model
lives in ~/.content-creator-assistant/models/faster-whisper-<model> and never downloads during an edit (setup does
that). Every result is cached in cache/transcripts/, keyed by the file (path, size, modified time), the model,
the language and the hint: the same take is never transcribed twice.

Exit codes: 0 ok, 1 error, 2 usage, 4 not set up (run setup)
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

MODEL = os.environ.get("CCA_WHISPER_MODEL", "small")
NOISE_PROB = 0.6    # below this, the "speech" in a footage clip is wind, crowd or engine noise
SPEECH_LANGS = set(os.environ.get("CCA_SPEECH_LANGS", "tl,en").split(","))   # the languages the creator talks in
CLOCK = "pts1"      # how samples are timed (extract): part of the cache key, so no word timed the old way is reused
LAST = {}           # the language Whisper heard in the last run: {"language", "prob"}


def home():
    return Path(os.environ.get("CCA_HOME") or Path.home() / ".content-creator-assistant")


def venv_python():
    v = home() / "venv"
    return v / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def model_dir(name=MODEL):
    return home() / "models" / f"faster-whisper-{name}"


def has_whisper():
    try:
        import faster_whisper  # noqa: F401
        return True
    except ImportError:
        return False


def ready(name=MODEL):
    return (model_dir(name) / "model.bin").exists() and (has_whisper() or venv_python().exists())


def doctor():
    py = "this Python" if has_whisper() else (str(venv_python()) if venv_python().exists() else "MISSING")
    print(f"faster-whisper  {py}")
    print(f"model           {'ok' if (model_dir() / 'model.bin').exists() else 'MISSING'}  {model_dir()}")
    print(f"ffmpeg          {'ok' if shutil.which('ffmpeg') else 'MISSING'}")
    return 0 if ready() and shutil.which("ffmpeg") else 4


def setup():
    """The app's own Python with faster-whisper, and the model. Prints what it downloads before it does."""
    py = venv_python()
    if not py.exists():
        print(f"Making the app's Python at {py.parent.parent} ...", flush=True)
        subprocess.run([sys.executable, "-m", "venv", str(py.parent.parent)], check=True)
    r = subprocess.run([str(py), "-c", "import faster_whisper"], capture_output=True)
    if r.returncode:
        print("Installing faster-whisper (about 150 MB) ...", flush=True)
        subprocess.run([str(py), "-m", "pip", "install", "-q", "faster-whisper"], check=True)
    if not (model_dir() / "model.bin").exists():
        print(f"Downloading the {MODEL} speech model (about 480 MB) to {model_dir()} ...", flush=True)
        model_dir().mkdir(parents=True, exist_ok=True)
        subprocess.run([str(py), "-c", "import sys; from faster_whisper.utils import download_model; "
                        "download_model(sys.argv[1], output_dir=sys.argv[2])", MODEL, str(model_dir())], check=True)
    return doctor()


def hint_from(script):
    """The first ~200 characters of the script: Whisper takes it as earlier speech, so it spells the same way."""
    try:
        text = Path(script).read_text(encoding="utf-8")
    except (OSError, TypeError):
        return ""
    lines = [ln.strip().lstrip("#->*").strip() for ln in text.splitlines()]
    return " ".join(x for x in lines if x)[:200]


def cache_key(media, lang, hint):
    st = Path(media).stat()
    raw = json.dumps([str(Path(media).resolve()), st.st_size, int(st.st_mtime), MODEL, lang or "", hint, CLOCK])
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:20]


def extract(media, raw):
    """16 kHz mono 16-bit samples (no container): only the audio is demuxed, the video is never decoded. The samples
    follow the file's own clock (aresample async, first_pts 0): a phone take's audio starts late and drops packets,
    and a plain decode closes those gaps, so its words ran early against CapCut and ffmpeg's silences (0.25 s by a
    minute in: every late cut clipped its word)."""
    subprocess.run(["ffmpeg", "-v", "error", "-i", str(media), "-vn", "-ac", "1", "-ar", "16000",
                    "-af", "aresample=async=1:first_pts=0", "-f", "s16le", "-acodec", "pcm_s16le", "-y", str(raw)],
                   check=True)


def load_model():
    from faster_whisper import WhisperModel
    return WhisperModel(str(model_dir()), device="cpu", compute_type="int8")


def run_whisper(raw, lang, hint, model=None):
    import numpy as np
    audio = np.frombuffer(Path(raw).read_bytes(), dtype=np.int16).astype(np.float32) / 32768.0
    model = model or load_model()
    segs, info = model.transcribe(audio, language=lang or None, word_timestamps=True, vad_filter=False,
                                  condition_on_previous_text=False, initial_prompt=hint or None)
    words = []
    for s in segs:
        for w in s.words or []:
            t = w.word.strip()
            if t:
                words.append({"text": t, "start": round(w.start, 3), "end": round(max(w.end, w.start + 0.02), 3),
                              "type": "word"})
    LAST.clear()
    LAST.update(language=info.language, prob=round(float(info.language_probability), 2))
    print(f"language {info.language} ({info.language_probability:.2f}), {len(words)} words", file=sys.stderr)
    return words


def transcribe(media, out, lang=None, script=None):
    hint = hint_from(script) if script else ""
    key = cache_key(media, lang, hint)
    cache = home() / "cache" / "transcripts" / f"{key}.json"
    meta = Path(out).with_name(Path(out).stem + ".meta.json")   # the language heard, for relisten
    if cache.exists():
        shutil.copyfile(cache, out)
        if cache.with_suffix(".meta.json").exists():
            shutil.copyfile(cache.with_suffix(".meta.json"), meta)
        print(f"{out} (cached)")
        return 0
    if not has_whisper():
        if not venv_python().exists():
            print("ERROR: transcription is not set up: run  py transcribe.py setup", file=sys.stderr)
            return 4
        args = [str(venv_python()), str(Path(__file__).resolve()), str(media), str(out)]
        args += (["--lang", lang] if lang else []) + (["--script", str(script)] if script else [])
        return subprocess.run(args).returncode
    if not (model_dir() / "model.bin").exists():
        print(f"ERROR: no speech model in {model_dir()}: run  py transcribe.py setup", file=sys.stderr)
        return 4
    with tempfile.TemporaryDirectory() as t:
        raw = Path(t) / "a.pcm"
        extract(media, raw)
        words = run_whisper(raw, lang, hint)
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(json.dumps(words, ensure_ascii=False, indent=0), encoding="utf-8")
    cache.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(out, cache)
    cache.with_suffix(".meta.json").write_text(json.dumps(LAST), encoding="utf-8")
    meta.write_text(json.dumps(LAST), encoding="utf-8")
    print(f"{out}: {len(words)} words, {words[-1]['end'] if words else 0:.1f}s")
    return 0


def relisten(media, out, windows, lang=None):
    """Each (a, b) window of the media on its own: {"a-b": [words, in the media's seconds, inside the window]}."""
    if not has_whisper():
        if not venv_python().exists():
            print("ERROR: transcription is not set up: run  py transcribe.py setup", file=sys.stderr)
            return 4
        args = [str(venv_python()), str(Path(__file__).resolve()), "relisten", str(media), str(out)]
        args += (["--lang", lang] if lang else []) + [f"{a}-{b}" for a, b in windows]
        return subprocess.run(args).returncode
    if not (model_dir() / "model.bin").exists():
        print(f"ERROR: no speech model in {model_dir()}: run  py transcribe.py setup", file=sys.stderr)
        return 4
    import numpy as np
    model, res = load_model(), {}
    with tempfile.TemporaryDirectory() as t:
        raw = Path(t) / "a.pcm"
        extract(media, raw)
        audio = np.frombuffer(raw.read_bytes(), dtype=np.int16).astype(np.float32) / 32768.0
    for a, b in windows:
        lo = max(0.0, a - 0.1)
        segs, _ = model.transcribe(audio[int(lo * 16000):int((b + 0.1) * 16000)], language=lang or None,
                                   word_timestamps=True, vad_filter=False, condition_on_previous_text=False)
        ws = []
        for s in segs:
            for w in s.words or []:
                t, x, y = w.word.strip(), max(a, lo + w.start), min(b, lo + w.end)
                if t and y - x >= 0.03:
                    ws.append({"text": t, "start": round(x, 3), "end": round(y, 3), "type": "word"})
        res[f"{a}-{b}"] = ws
    Path(out).write_text(json.dumps(res, ensure_ascii=False, indent=0), encoding="utf-8")
    print(f"{out}: {len(windows)} windows re-heard", file=sys.stderr)
    return 0


# ---------------------------------------------------------------- many clips at once

def clock(sec):
    return f"{int(sec // 60)}:{sec % 60:04.1f}"


def phrases(words, gap=0.6):
    """[(start, end, text)]: words joined into phrases, split at a sentence end or a pause over gap seconds."""
    out, cur = [], []
    for w in words:
        if w.get("type", "word") != "word":
            continue
        if cur and (w["start"] - cur[-1]["end"] > gap or cur[-1]["text"][-1:] in ".?!"):
            out.append((cur[0]["start"], cur[-1]["end"], " ".join(x["text"] for x in cur)))
            cur = []
        cur.append(w)
    if cur:
        out.append((cur[0]["start"], cur[-1]["end"], " ".join(x["text"] for x in cur)))
    return out


def text_of(words):
    """A transcript as a reader wants it: one phrase a line, "m:ss.s text" in seconds of the clip."""
    return "".join(f"{clock(a)} {t}\n" for a, _, t in phrases(words))


def has_audio(media):
    try:
        out = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries",
                                       "stream=index", "-of", "csv=p=0", str(media)], text=True)
    except (subprocess.CalledProcessError, OSError):
        return False
    return bool(out.strip())


def noise_of(meta, n_words):
    """True when a clip's words are noise, not someone talking. An old cache entry (no language kept) counts as talk."""
    p, lang = (meta or {}).get("prob"), (meta or {}).get("language")
    if n_words == 0:
        return True
    if p is None:
        return False
    return p < NOISE_PROB or lang not in SPEECH_LANGS


def batch(out_dir, files, lang=None, keep_all=False):
    """Every clip with sound, cached ones copied, the rest through one loaded model. Writes <stem>.json, <stem>.txt
    and index.json in out_dir; returns 0, or 4 when transcription is not set up. keep_all: no noise check, so each
    clip comes out as transcribe() makes it (same model call, same cache entry): every take of a voiceover."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    files = [Path(f) for f in files]
    sound = [f for f in files if has_audio(f)]
    todo = []
    for f in sound:
        cache = home() / "cache" / "transcripts" / f"{cache_key(f, lang, '')}.json"
        if cache.exists():
            shutil.copyfile(cache, out_dir / f"{f.stem}.json")
        elif keep_all or not cache.with_suffix(".noise.json").exists():
            todo.append(f)
    if todo:
        if not has_whisper():
            if not venv_python().exists():
                print("ERROR: transcription is not set up: run  py transcribe.py setup", file=sys.stderr)
                return 4
            args = [str(venv_python()), str(Path(__file__).resolve()), "batch", str(out_dir)] + [str(f) for f in todo]
            r = subprocess.run(args + (["--lang", lang] if lang else []) + (["--all"] if keep_all else []),
                               stdout=subprocess.DEVNULL)
            if r.returncode:
                return r.returncode
        else:
            if not (model_dir() / "model.bin").exists():
                print(f"ERROR: no speech model in {model_dir()}: run  py transcribe.py setup", file=sys.stderr)
                return 4
            import numpy as np
            model = load_model()
            for f in todo:
                cache = home() / "cache" / "transcripts" / f"{cache_key(f, lang, '')}.json"
                cache.parent.mkdir(parents=True, exist_ok=True)
                with tempfile.TemporaryDirectory() as t:
                    raw = Path(t) / "a.pcm"
                    extract(f, raw)
                    heard = None
                    if not lang and not keep_all:   # the language first (a second): a clip that is only noise is not transcribed
                        audio = np.frombuffer(raw.read_bytes(), dtype=np.int16).astype(np.float32) / 32768.0
                        if len(audio) < 1600:
                            continue
                        det, p, _ = model.detect_language(audio)
                        heard = {"language": det, "prob": round(float(p), 2)}
                        if noise_of(heard, 1):
                            cache.with_suffix(".noise.json").write_text(json.dumps(heard), encoding="utf-8")
                            continue
                    words = run_whisper(raw, heard["language"] if heard else lang, "", model)
                    if heard:
                        LAST.clear()
                        LAST.update(heard)
                out = out_dir / f"{f.stem}.json"
                out.write_text(json.dumps(words, ensure_ascii=False, indent=0), encoding="utf-8")
                shutil.copyfile(out, cache)
                cache.with_suffix(".meta.json").write_text(json.dumps(LAST), encoding="utf-8")
    index = {}
    for f in sound:
        jf = out_dir / f"{f.stem}.json"
        nf = home() / "cache" / "transcripts" / f"{cache_key(f, lang, '')}.noise.json"
        if not jf.exists():
            if nf.exists() and not keep_all:   # heard as noise before it was transcribed: no words, no file
                h = json.loads(nf.read_text(encoding="utf-8"))
                index[f.stem] = {"language": h.get("language"), "prob": h.get("prob"), "words": 0, "noise": True}
            continue
        words = json.loads(jf.read_text(encoding="utf-8"))
        meta_f = home() / "cache" / "transcripts" / f"{cache_key(f, lang, '')}.meta.json"
        meta = json.loads(meta_f.read_text(encoding="utf-8")) if meta_f.exists() else {}
        n = sum(1 for w in words if w.get("type", "word") == "word")
        index[f.stem] = {"language": meta.get("language"), "prob": meta.get("prob"), "words": n,
                         "noise": noise_of(meta, n)}
        (out_dir / f"{f.stem}.txt").write_text(text_of(words), encoding="utf-8")
    (out_dir / "index.json").write_text(json.dumps(index, indent=1), encoding="utf-8")
    talk = sum(1 for v in index.values() if not v["noise"])
    print(f"{len(files)} clips: {talk} with someone talking, {len(index) - talk} only noise, "
          f"{len(files) - len(sound)} with no sound -> {out_dir.as_posix()}")
    return 0


def demo():
    with tempfile.TemporaryDirectory() as t:
        s = Path(t) / "script.md"
        s.write_text("# Title\n\n- Una, ang Kapamilya Channel.\n> Pangalawa: BDO 200+\n", encoding="utf-8")
        assert hint_from(s) == "Title Una, ang Kapamilya Channel. Pangalawa: BDO 200+", hint_from(s)
        m = Path(t) / "m.bin"
        m.write_bytes(b"x")
        assert cache_key(m, None, "") != cache_key(m, "tl", ""), "the language is part of the key"
        ws = [{"text": t, "start": a, "end": a + 0.3, "type": "word"} for t, a in
              (("Hi", 0.5), ("guys.", 0.9), ("Dito", 2.5), ("na", 2.9), ("tayo", 3.2), ("sa", 4.5), ("Takao", 4.8))]
        assert text_of(ws) == "0:00.5 Hi guys.\n0:02.5 Dito na tayo\n0:04.5 sa Takao\n", text_of(ws)
        assert noise_of({"language": "nn", "prob": 0.57}, 4) and not noise_of({"language": "tl", "prob": 0.94}, 3)
        assert noise_of({"language": "nn", "prob": 0.72}, 5) and noise_of({"language": "ko", "prob": 0.67}, 1)
        assert noise_of({"language": "en", "prob": 0.34}, 1) and not noise_of({"language": "en", "prob": 0.9}, 8)
        assert not noise_of({}, 5) and noise_of({}, 0), "an old cache entry without its language counts as talk"
    print("transcribe demo ok")
    return 0


def main(argv):
    if argv[:1] == ["demo"]:
        return demo()
    if argv[:1] == ["setup"]:
        return setup()
    if argv[:1] == ["doctor"]:
        return doctor()
    lang = argv.pop(argv.index("--lang") + 1) if "--lang" in argv else None
    if argv[:1] == ["relisten"] and len(argv) >= 4:
        wins = [w for w in argv[3:] if w != "--lang"]
        return relisten(argv[1], argv[2], [tuple(float(x) for x in w.split("-")) for w in wins], lang)
    if argv[:1] == ["batch"] and len(argv) >= 3:
        return batch(argv[1], [a for a in argv[2:] if a not in ("--lang", "--all")], lang, "--all" in argv)
    script = argv.pop(argv.index("--script") + 1) if "--script" in argv else None
    argv = [a for a in argv if a not in ("--lang", "--script")]
    if len(argv) != 2:
        print(__doc__)
        return 2
    return transcribe(argv[0], argv[1], lang, script)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]) or 0)

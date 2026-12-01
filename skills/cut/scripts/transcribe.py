#!/usr/bin/env python3
"""Word-timed transcription of a take or a clip, free and local (faster-whisper).

    py transcribe.py <media> <out.json> [--lang tl] [--script script.md]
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
    raw = json.dumps([str(Path(media).resolve()), st.st_size, int(st.st_mtime), MODEL, lang or "", hint])
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:20]


def extract(media, raw):
    """16 kHz mono 16-bit samples (no container): only the audio is demuxed, the video is never decoded."""
    subprocess.run(["ffmpeg", "-v", "error", "-i", str(media), "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le",
                    "-acodec", "pcm_s16le", "-y", str(raw)], check=True)


def run_whisper(raw, lang, hint):
    import numpy as np
    from faster_whisper import WhisperModel
    audio = np.frombuffer(Path(raw).read_bytes(), dtype=np.int16).astype(np.float32) / 32768.0
    model = WhisperModel(str(model_dir()), device="cpu", compute_type="int8")
    segs, info = model.transcribe(audio, language=lang or None, word_timestamps=True, vad_filter=False,
                                  condition_on_previous_text=False, initial_prompt=hint or None)
    words = []
    for s in segs:
        for w in s.words or []:
            t = w.word.strip()
            if t:
                words.append({"text": t, "start": round(w.start, 3), "end": round(max(w.end, w.start + 0.02), 3),
                              "type": "word"})
    print(f"language {info.language} ({info.language_probability:.2f}), {len(words)} words", file=sys.stderr)
    return words


def transcribe(media, out, lang=None, script=None):
    hint = hint_from(script) if script else ""
    key = cache_key(media, lang, hint)
    cache = home() / "cache" / "transcripts" / f"{key}.json"
    if cache.exists():
        shutil.copyfile(cache, out)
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
    print(f"{out}: {len(words)} words, {words[-1]['end'] if words else 0:.1f}s")
    return 0


def demo():
    with tempfile.TemporaryDirectory() as t:
        s = Path(t) / "script.md"
        s.write_text("# Title\n\n- Una, ang Kapamilya Channel.\n> Pangalawa: BDO 200+\n", encoding="utf-8")
        assert hint_from(s) == "Title Una, ang Kapamilya Channel. Pangalawa: BDO 200+", hint_from(s)
        m = Path(t) / "m.bin"
        m.write_bytes(b"x")
        assert cache_key(m, None, "") != cache_key(m, "tl", ""), "the language is part of the key"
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
    script = argv.pop(argv.index("--script") + 1) if "--script" in argv else None
    argv = [a for a in argv if a not in ("--lang", "--script")]
    if len(argv) != 2:
        print(__doc__)
        return 2
    return transcribe(argv[0], argv[1], lang, script)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]) or 0)

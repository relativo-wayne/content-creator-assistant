#!/usr/bin/env python3
"""A creator's zoom cuts and punch-ins, measured from their videos. Runs in the app's own Python (numpy + Pillow;
`creator.py setup` installs them) and ffmpeg. creator.py calls it; it prints JSON.

    <venv python> zooms.py measure <video>...   per video: seconds, cuts, zooms (punch or push, scale, on a cut)
    <venv python> zooms.py demo                 self-check on a synthetic video (hard cut, punch, push)

Cuts. ffmpeg's scene score misses jump cuts on a locked-off camera (the framing never changes), so every frame is
differenced against the next, and a frame that spikes well above its neighbours is a candidate. It counts as a cut
when most of the frame changed (median block difference) or the brightness histogram jumped. A candidate whose
"after" frame is just a scaled copy of the "before" frame is a zoom punch.

Zooms. For each candidate, and for frames 0.5 s apart inside each shot, a crop of one frame is searched over scales
and offsets for the best match with the other: a scale step at one frame is a punch, a run of small steps a push.
Ported from the creator-teardown plugin's visual.py (the same thresholds), cut-kind and camera passes left out.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

SMALL = 108          # short side of the analysis frames, px
BLOCK = 8            # block size for the median block difference
SPIKE = 2.5          # a candidate is this many times its neighbours' median
WIN = 7              # neighbours on each side, frames
SHOT_R = 10.0        # median block difference (0-255) that means a new picture
SHOT_H = 0.30        # histogram jump (L1, 0-2) that means a new picture
ZOOM_H = 0.15        # below this histogram jump, a scaled match is a pure zoom
JUMP_R = 3.0         # a jump cut on a locked-off camera: the same framing, so only this much block change...
JUMP_SPIKE = 4.0     # ...but on one frame, this many times its neighbours (a gesture spreads over several)
PUNCH_SCALES = [1.05, 1.1, 1.15, 1.2, 1.25, 1.3, 1.4, 1.5, 1.6, 1.8, 2.0]
PUSH_SCALES = [1.02, 1.04, 1.06, 1.08, 1.1, 1.15]
PUSH_STEP_S = 0.5


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height,r_frame_rate:format=duration", "-of", "json", str(path)],
                       capture_output=True, text=True, check=True)
    d = json.loads(r.stdout)
    s = d["streams"][0]
    num, den = s["r_frame_rate"].split("/")
    return int(s["width"]), int(s["height"]), float(num) / float(den), float(d["format"]["duration"])


def gray_frames(path, w, h):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vf", f"scale={w}:{h},format=gray",
                          "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.uint8)
    n = a.size // (w * h)
    return a[:n * w * h].reshape(n, h, w).astype(np.float32)


def block_median(a, b):
    """Median over 8x8 blocks of |a - b|: a person moving or a card popping on moves few blocks, a new picture most."""
    h, w = (a.shape[0] // BLOCK) * BLOCK, (a.shape[1] // BLOCK) * BLOCK
    r = np.abs(a[:h, :w] - b[:h, :w]).reshape(h // BLOCK, BLOCK, w // BLOCK, BLOCK)
    return float(np.median(r.mean(axis=(1, 3))))


def hist_jump(a, b):
    ha = np.histogram(a, 32, (0, 256))[0] / a.size
    hb = np.histogram(b, 32, (0, 256))[0] / b.size
    return float(np.abs(ha - hb).sum())


def best_scale(a, b, scales, steps=5):
    """(scale, residual): b looks like a zoomed by `scale` (>1 in, <1 out), over a steps x steps grid of crop
    offsets per scale, both directions."""
    h, w = a.shape
    best = (1.0, block_median(a, b))
    for src, dst, sign in ((a, b, 1), (b, a, -1)):
        im = Image.fromarray(src.astype(np.uint8))
        for s in scales:
            cw, ch = w / s, h / s
            for dx in np.linspace(-(w - cw) / 2, (w - cw) / 2, steps):
                for dy in np.linspace(-(h - ch) / 2, (h - ch) / 2, steps):
                    x0, y0 = (w - cw) / 2 + dx, (h - ch) / 2 + dy
                    z = np.asarray(im.resize((w, h), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch)), np.float32)
                    r = block_median(z, dst)
                    if r < best[1]:
                        best = (s ** sign, r)
    return best


def candidates(F):
    """[(frame, spike)]: frames whose difference to the next spikes above their neighbours, and by how much."""
    d = np.abs(np.diff(F, axis=0)).mean(axis=(1, 2))
    out = []
    for i in range(len(d)):
        lo, hi = max(0, i - WIN), min(len(d), i + WIN + 1)
        nb = np.concatenate([d[lo:i], d[i + 1:hi]])
        base = float(np.median(nb)) if nb.size else 0.0
        if d[i] == d[lo:hi].max() and d[i] > max(SPIKE * base, SPIKE):
            out.append((i, d[i] / max(base, 0.1)))
    return out


def push(run, fps):
    total = float(np.prod([s for _, _, s in run]))
    return {"t": round(run[0][0] / fps, 3), "kind": "push", "scale": round(total, 2),
            "duration_s": round((run[-1][1] - run[0][0]) / fps, 2), "on_cut": False}


def analyse(F, fps):
    """Cuts and zooms from grey frames at the source frame rate."""
    n = len(F)
    cuts, zooms = [], []
    for i, spike in candidates(F):
        a, b = F[max(0, i - 1)], F[min(n - 1, i + 2)]
        r1, hj = block_median(a, b), hist_jump(F[i], F[min(n - 1, i + 1)])
        if r1 <= SHOT_R and hj <= SHOT_H and not (r1 >= JUMP_R and spike >= JUMP_SPIKE):
            continue   # a gesture, or a small graphic
        t = round((i + 1) / fps, 3)
        s, rb = best_scale(a, b, PUNCH_SCALES, 9) if r1 > 2 else (1.0, r1)
        scaled = s != 1.0 and rb < 0.5 * r1
        if scaled:
            zooms.append({"t": t, "kind": "punch", "scale": round(s, 2), "duration_s": 0.0, "on_cut": hj >= ZOOM_H})
        if not (scaled and hj < ZOOM_H):
            cuts.append(t)
    edges = [0.0] + cuts + [n / fps]   # pushes: a steady scale change inside a shot, sampled every PUSH_STEP_S
    step = max(1, round(PUSH_STEP_S * fps))
    for s0, s1 in zip(edges, edges[1:]):
        idx = list(range(int(s0 * fps) + 2, int(s1 * fps) - 2, step))
        run = []
        for j, k in zip(idx, idx[1:]):
            s, rb = best_scale(F[j], F[k], PUSH_SCALES)
            moving = s != 1.0 and rb < 0.7 * block_median(F[j], F[k])
            if moving and (not run or (s > 1) == (run[-1][2] > 1)):
                run.append((j, k, s))
                continue
            if len(run) >= 2:
                zooms.append(push(run, fps))
            run = [(j, k, s)] if moving else []
        if len(run) >= 2:
            zooms.append(push(run, fps))
    zooms.sort(key=lambda z: z["t"])
    return cuts, zooms


def measure_video(path):
    w, h, fps, dur = probe(path)
    sw, sh = (SMALL, round(SMALL * h / w / 2) * 2) if w <= h else (round(SMALL * w / h / 2) * 2, SMALL)
    cuts, zooms = analyse(gray_frames(path, sw, sh), fps)
    return {"file": Path(path).name, "seconds": round(dur, 2), "cuts": cuts, "zooms": zooms,
            "zooms_per_min": round(len(zooms) / dur * 60, 1) if dur else 0}


def demo():
    """Picture A, a hard cut to B at 2 s, a punch in on B at 4 s, a hard cut back to A at 6 s, then a slow push over
    6-8 s: every step found, and nothing else."""
    rng = np.random.default_rng(0)
    W, H, FPS = 360, 640, 30

    def texture():
        x = rng.random((H // 16, W // 16)) * 255
        return np.asarray(Image.fromarray(x.astype(np.uint8)).resize((W, H), Image.BICUBIC))

    def zoom(img, s):
        cw, ch = W / s, H / s
        box = ((W - cw) / 2, (H - ch) / 2, (W + cw) / 2, (H + ch) / 2)
        return np.asarray(Image.fromarray(img).resize((W, H), Image.BILINEAR, box=box))

    A, B = texture(), texture()
    frames = ([A] * 60 + [B] * 60 + [zoom(B, 1.25)] * 60
              + [zoom(A, 1 + 0.2 * k / 59) for k in range(60)] + [zoom(A, 1.2)] * 30)
    with tempfile.TemporaryDirectory() as d:
        mp4 = Path(d) / "demo.mp4"
        raw = b"".join(np.clip(f + rng.normal(0, 2, f.shape), 0, 255).astype(np.uint8).tobytes() for f in frames)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "gray", "-s", f"{W}x{H}",
                        "-r", str(FPS), "-i", "-", "-pix_fmt", "yuv420p", "-c:v", "libx264", "-crf", "18", str(mp4)],
                       input=raw, check=True)
        r = measure_video(mp4)
    assert r["cuts"] == [2.0, 6.0], r["cuts"]
    punches = [z for z in r["zooms"] if z["kind"] == "punch"]
    pushes = [z for z in r["zooms"] if z["kind"] == "push"]
    assert len(punches) == 1 and abs(punches[0]["t"] - 4.0) < 0.05 and abs(punches[0]["scale"] - 1.25) < 0.06, r
    assert len(pushes) == 1 and 6.0 <= pushes[0]["t"] < 6.6 and pushes[0]["scale"] > 1.1, r
    print("zooms demo ok")
    return 0


def main(argv):
    if argv[:1] == ["demo"]:
        return demo()
    if argv[:1] == ["measure"] and argv[1:]:
        print(json.dumps([measure_video(p) for p in argv[1:]]))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]) or 0)

#!/usr/bin/env python3
"""timing.py -- shared narration/caption timing table.

The 11 narration chunks are laid out inside the narration window
([0.25s, 45.2s]) proportionally to their natural TTS length, with a small
gap between them.  audio_build.py uses these windows to time-stretch the
clips, overlay.py uses them to place the burned-in captions, so picture and
voice stay in sync.
"""
import os, json, subprocess, wave

SR = 48000
FF = os.environ.get("FFMPEG", "/usr/local/lib/python3.11/dist-packages/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v9.0.2")
BUILD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "build")
NARR = os.path.join(BUILD, "narration")
CACHE = os.path.join(BUILD, "durations.json")

START = 0.25
END = 45.10
GAP = 0.16
NCHUNK = 11


MISSING = []


def clip_duration(i):
    src = os.path.join(NARR, f"chunk_{i:02d}.mp3")
    if not os.path.exists(src):
        MISSING.append(i)
        return 3.0
    wavp = os.path.join(NARR, f"chunk_{i:02d}.wav")
    if not os.path.exists(wavp):
        subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-y", "-i", src,
                        "-ar", str(SR), "-ac", "1", wavp], check=True)
    with wave.open(wavp, "rb") as w:
        return w.getnframes() / w.getframerate()


def windows():
    cache = {}
    if os.path.exists(CACHE):
        cache = json.load(open(CACHE))
    durs = []
    for i in range(NCHUNK):
        key = f"chunk_{i:02d}"
        if key not in cache:
            cache[key] = clip_duration(i)
        durs.append(cache[key])
    json.dump(cache, open(CACHE, "w"), indent=1)
    scale = (END - START - GAP * (NCHUNK - 1)) / sum(durs)
    out = []
    t = START
    for d in durs:
        dur = d * scale
        out.append((round(t, 3), round(t + dur, 3), 1.0 / scale))
        t += dur + GAP
    return out


if __name__ == "__main__":
    for i, (a, b, tempo) in enumerate(windows()):
        print(f"chunk {i:02d}: {a:6.2f} - {b:6.2f}  ({b-a:.2f}s, atempo {tempo:.2f})")

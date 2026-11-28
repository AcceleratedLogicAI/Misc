#!/usr/bin/env python3
"""
audio_build.py -- builds the full 60.2s soundtrack:
  * procedurally composed ambient score (pads, piano-ish plucks, bass, air)
  * soft whooshes on the cuts, countdown dings and the "Go" impact
  * the narration clips (time-fitted into their caption windows)

usage: audio_build.py <narration_dir> <out.wav>
narration_dir must contain chunk_00.mp3 ... chunk_10.mp3
"""
import numpy as np, os, sys, subprocess, wave, math

SR = 48000
DUR = 60.23
N = int(SR * DUR)
FF = os.environ.get("FFMPEG", "/usr/local/lib/python3.11/dist-packages/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v9.0.2")

import timing as _timing
CHUNKS = [(a, b) for (a, b, _t) in _timing.windows()]

rng = np.random.default_rng(7)


def note_hz(semi):
    return 440.0 * (2.0 ** ((semi - 9) / 12.0))


def env_ad(n, attack, decay, curve=3.0):
    a = max(1, int(attack * SR))
    d = max(1, n - a)
    e = np.empty(n, dtype=np.float64)
    e[:a] = np.linspace(0, 1, a) ** 1.5
    e[a:] = np.exp(-np.linspace(0, 1, d) * curve)
    return e


def pad(freq, dur, amp=0.1, detune=0.004):
    n = int(dur * SR)
    t = np.arange(n) / SR
    out = np.zeros(n)
    for k, mult in enumerate([1.0, 1.0 + detune, 0.5, 2.0]):
        ph = rng.uniform(0, 2 * np.pi)
        w = 1.0 / (k + 1.4)
        out += w * np.sin(2 * np.pi * freq * mult * t + ph)
    e = np.minimum(1.0, t / 1.6) * np.minimum(1.0, (dur - t) / 1.9)
    return out * e * amp


def pluck(freq, dur, amp=0.2):
    n = int(dur * SR)
    t = np.arange(n) / SR
    # soft piano-ish tone: fundamental + a couple of decaying partials
    base = np.sin(2 * np.pi * freq * t)
    p2 = 0.35 * np.sin(2 * np.pi * freq * 2.003 * t) * np.exp(-t * 4.0)
    p3 = 0.16 * np.sin(2 * np.pi * freq * 3.01 * t) * np.exp(-t * 7.0)
    e = np.exp(-t * 2.6) * np.minimum(1.0, t / 0.012)
    return (base + p2 + p3) * e * amp


def whoosh(dur=0.55, amp=0.06):
    n = int(dur * SR)
    noise = rng.normal(0, 1, n)
    # simple one-pole low pass sweep
    out = np.zeros(n)
    y = 0.0
    k = np.linspace(0.02, 0.30, n)
    for i in range(n):
        y += k[i] * (noise[i] - y)
        out[i] = y
    e = np.sin(np.linspace(0, np.pi, n)) ** 2
    return out * e * amp * 6.0


def ding(freq=1050, dur=0.9, amp=0.10):
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = np.sin(2 * np.pi * freq * t) + 0.5 * np.sin(2 * np.pi * freq * 2.0 * t) + 0.25 * np.sin(2 * np.pi * freq * 2.98 * t)
    return s * np.exp(-t * 5.0) * amp


def boom(dur=1.4, amp=0.30):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = 70 * np.exp(-t * 1.6) + 38
    s = np.sin(2 * np.pi * np.cumsum(f) / SR)
    noise = rng.normal(0, 1, n) * np.exp(-t * 14) * 0.25
    return (s * np.exp(-t * 2.2) + noise) * amp


def add(buf, sig, at):
    i = int(at * SR)
    if i >= N:
        return
    n = min(len(sig), N - i)
    buf[i:i + n] += sig[:n]


def build_music():
    buf = np.zeros(N)
    # progression: Cmaj7, G/B, Am7, Fmaj7  (2 bars each = 8s)
    prog = [
        [48, 55, 59, 64],   # Cmaj7
        [43, 50, 55, 59],   # G
        [45, 52, 57, 60],   # Am7
        [41, 48, 53, 57],   # Fmaj7
    ]
    t = 0.0
    idx = 0
    while t < DUR:
        chord = prog[idx % len(prog)]
        dur = 7.6
        for k, semi in enumerate(chord):
            add(buf, pad(note_hz(semi), dur, amp=0.055 / (1 + 0.35 * k)), t)
        # sparse melody / arpeggio
        steps = 5
        for s in range(steps):
            if rng.random() < 0.72:
                semi = chord[rng.integers(0, len(chord))] + 12 * int(rng.integers(1, 3))
                at = t + s * (dur / steps) + rng.uniform(0, 0.25)
                add(buf, pluck(note_hz(semi), 2.2, amp=0.075), at)
        # bass
        add(buf, pluck(note_hz(chord[0] - 12), 3.0, amp=0.10), t)
        t += dur
        idx += 1
    # air / room tone
    air = rng.normal(0, 1, N)
    # gentle low-pass
    a = 0.002
    lp = np.zeros(N)
    y = 0.0
    for i in range(0, N, 1):
        y += a * (air[i] - y)
        lp[i] = y
    buf += lp * 2.4
    return buf


def reverb(sig, mix=0.22):
    delays = [int(0.043 * SR), int(0.071 * SR), int(0.113 * SR), int(0.157 * SR)]
    gains = [0.5, 0.38, 0.28, 0.2]
    out = sig.copy()
    for d, g in zip(delays, gains):
        out[d:] += sig[:-d] * g * mix
    return out


def load_wav(path):
    with wave.open(path, "rb") as w:
        n = w.getnframes()
        data = np.frombuffer(w.readframes(n), dtype=np.int16).astype(np.float64) / 32768.0
        ch = w.getnchannels()
        if ch > 1:
            data = data.reshape(-1, ch).mean(axis=1)
        sr = w.getframerate()
    if sr != SR:
        # naive resample
        x = np.linspace(0, len(data) - 1, int(len(data) * SR / sr))
        data = np.interp(x, np.arange(len(data)), data)
    return data


def narration_track(folder):
    buf = np.zeros(N)
    for i, (t0, t1) in enumerate(CHUNKS):
        mp3 = os.path.join(folder, f"chunk_{i:02d}.mp3")
        if not os.path.exists(mp3):
            print("missing", mp3)
            continue
        src = os.path.join(folder, f"chunk_{i:02d}.wav")
        # decode
        subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-y", "-i", mp3,
                        "-ar", str(SR), "-ac", "1", src], check=True)
        clip = load_wav(src)
        target = (t1 - t0)
        need = len(clip) / SR
        tempo = max(0.85, need / target)
        if abs(tempo - 1.0) > 0.02:
            fitted = os.path.join(folder, f"chunk_{i:02d}_fit.wav")
            subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-y", "-i", src,
                            "-filter:a", f"atempo={tempo:.4f}", "-ar", str(SR), "-ac", "1", fitted], check=True)
            clip = load_wav(fitted)
        # gentle level
        peak = np.max(np.abs(clip)) + 1e-9
        clip = clip / peak * 0.82
        add(buf, clip, t0 + 0.02)
        print(f"  chunk {i}: {need:.2f}s -> {len(clip)/SR:.2f}s (tempo {tempo:.2f})")
    return buf


def main():
    folder, out = sys.argv[1], sys.argv[2]
    print("building music...")
    music = build_music()
    music = reverb(music)
    music = music / (np.max(np.abs(music)) + 1e-9) * 0.34

    print("narration...")
    voice = narration_track(folder)
    voice = voice / (np.max(np.abs(voice)) + 1e-9) * 0.92

    sfx = np.zeros(N)
    cuts = [11.60, 16.00, 17.30, 18.75, 20.30, 25.10, 26.50, 30.60, 33.50, 38.00, 49.60, 52.00, 59.00]
    for c in cuts:
        add(sfx, whoosh(amp=0.03), c - 0.30)
    for i, ts in enumerate([47.2, 48.2, 49.2]):
        add(sfx, ding(880 + i * 140, amp=0.07), ts)
    add(sfx, boom(amp=0.22), 49.55)

    mix = music + voice + sfx
    # soft limiter
    mix = np.tanh(mix * 1.15) * 0.92
    # fade out the last 0.35s
    fade = int(0.35 * SR)
    mix[-fade:] *= np.linspace(1, 0, fade)

    stereo = np.stack([mix, mix], axis=1)
    pcm = (np.clip(stereo, -1, 1) * 32767).astype(np.int16)
    with wave.open(out, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    print("wrote", out, f"{len(mix)/SR:.2f}s")


if __name__ == "__main__":
    main()

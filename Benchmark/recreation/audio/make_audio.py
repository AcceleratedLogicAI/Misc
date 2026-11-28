"""
make_audio.py -- synthesized soundtrack for the recreation.

Builds:
  * a bed of minecraft-style ambient piano pads + soft rain/wind
  * a percussive pulse during the action shots
  * typing / UI clicks for the gameplay HUD moments
  * a low riser into the drop, then a warm outro

Pure numpy -> 48 kHz stereo float32 WAV.
"""
import numpy as np

SR = 48000
DUR = 60.0
N = int(SR * DUR)


def note_hz(name):
    # name like 'A3'
    names = {'C': 0, 'C#': 1, 'D': 2, 'D#': 3, 'E': 4, 'F': 5, 'F#': 6, 'G': 7, 'G#': 8,
             'A': 9, 'A#': 10, 'B': 11}
    p = name[:-1]
    octv = int(name[-1])
    semis = names[p]
    midi = (octv + 1) * 12 + semis
    return 440.0 * 2 ** ((midi - 69) / 12.0)


def env_ad(n, a, d, curve=3.0):
    t = np.linspace(0, 1, n)
    att = np.clip(t / max(a, 1e-4), 0, 1)
    dec = np.exp(-t * d * curve)
    return att * dec


def piano(freq, dur, amp=1.0, bright=0.6, detune=1.0):
    n = int(SR * dur)
    t = np.arange(n) / SR
    sig = np.zeros(n)
    for k, w in enumerate([1.0, 0.5, 0.28, 0.16, 0.09, 0.05]):
        f = freq * (k + 1) * detune
        if f > 15000:
            break
        sig += w * bright ** k * np.sin(2 * np.pi * f * t + np.random.rand() * 6.28)
    # soft hammer attack noise
    att = np.exp(-t * 22.0)
    sig *= att
    e = np.exp(-t * (1.6 + 0.5 * freq / 220.0))
    sig *= e
    return sig * amp


def pad(freq, dur, amp=0.2):
    n = int(SR * dur)
    t = np.arange(n) / SR
    lfo = 0.5 + 0.5 * np.sin(2 * np.pi * 0.11 * t)
    s = (np.sin(2 * np.pi * freq * t) + 0.5 * np.sin(2 * np.pi * freq * 2 * t) * 0.4 +
         0.3 * np.sin(2 * np.pi * freq * 1.005 * t))
    e = np.clip(t / 1.4, 0, 1) * np.clip((dur - t) / 1.8, 0, 1)
    return s * e * amp * (0.6 + 0.4 * lfo)


def noise_burst(dur, lp=0.2, amp=0.2):
    n = int(SR * dur)
    x = np.random.randn(n)
    # cheap one-pole lowpass
    y = np.zeros(n)
    acc = 0.0
    for i in range(n):
        acc += lp * (x[i] - acc)
        y[i] = acc
    return y * amp


def noise_bed(dur, amp=0.02, cutoff=0.02, seed=1):
    rng = np.random.default_rng(seed)
    n = int(SR * dur)
    x = rng.standard_normal(n)
    # FFT lowpass
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1 / SR)
    X *= 1.0 / (1.0 + (f / 700.0) ** 2)
    y = np.fft.irfft(X, n)
    y /= (np.abs(y).max() + 1e-9)
    # slow amplitude modulation (wind)
    t = np.arange(n) / SR
    mod = 0.7 + 0.3 * np.sin(2 * np.pi * 0.07 * t + 0.4) * np.sin(2 * np.pi * 0.031 * t)
    return y * mod * amp


def add(buf, sig, at):
    i0 = int(at * SR)
    i1 = min(len(buf), i0 + len(sig))
    if i0 >= len(buf):
        return
    buf[i0:i1] += sig[:i1 - i0]


def kick(dur=0.45, amp=0.5):
    n = int(SR * dur)
    t = np.arange(n) / SR
    f = 120 * np.exp(-t * 22) + 42
    ph = 2 * np.pi * np.cumsum(f) / SR
    s = np.sin(ph) * np.exp(-t * 7.0)
    s[:120] += np.random.randn(120) * 0.15
    return s * amp


def hat(dur=0.07, amp=0.12):
    n = int(SR * dur)
    t = np.arange(n) / SR
    s = np.random.randn(n) * np.exp(-t * 60)
    # brighten
    s = np.diff(np.concatenate([[0], s]))
    return s * amp * 0.5


def click(amp=0.10):
    n = int(SR * 0.04)
    t = np.arange(n) / SR
    return (np.random.randn(n) * np.exp(-t * 90) * 0.6 +
            np.sin(2 * np.pi * 1800 * t) * np.exp(-t * 120) * 0.4) * amp


def build():
    out = np.zeros((N, 2), dtype=np.float32)

    def put(sig, at, pan=0.0):
        l = np.sqrt(0.5 * (1 - pan))
        r = np.sqrt(0.5 * (1 + pan))
        add(out[:, 0], sig * l * 1.414, at)
        add(out[:, 1], sig * r * 1.414, at)

    # ---------------- ambient bed ----------------
    bed = noise_bed(DUR, amp=0.035, seed=3)
    put(bed, 0.0)
    put(noise_bed(DUR, amp=0.012, cutoff=0.004, seed=9), 0.0, pan=0.3)

    # warm pad chords under everything (Am -> F -> C -> G)
    chords = [('A2', 'E3', 'A3'), ('F2', 'C3', 'F3'), ('C3', 'G3', 'C4'), ('G2', 'D3', 'G3')]
    t0 = 1.0
    i = 0
    while t0 < DUR - 2:
        ch = chords[i % 4]
        for name in ch:
            put(pad(note_hz(name), 4.2, amp=0.055), t0, pan=(np.random.rand() - 0.5) * 0.5)
        t0 += 3.6
        i += 1

    # ---------------- sparse piano motif ----------------
    melody = [('A4', 0.6), ('C5', 1.2), ('E5', 1.8), ('D5', 2.4), ('C5', 3.0), ('A4', 3.6),
              ('E4', 4.2), ('G4', 5.0), ('A4', 5.8), ('C5', 6.6)]
    tt = 2.0
    k = 0
    while tt < 20.0:
        name, _ = melody[k % len(melody)]
        amp = 0.10 if k % 4 else 0.135
        put(piano(note_hz(name), 2.6, amp=amp, bright=0.55), tt, pan=(k % 3 - 1) * 0.25)
        # echo
        put(piano(note_hz(name), 1.8, amp=amp * 0.35, bright=0.5), tt + 0.34, pan=0.4)
        tt += 0.62 + (0.12 if k % 2 else 0.0)
        k += 1
    # resolution chords at 24-29
    for j, name in enumerate(['A3', 'C4', 'E4']):
        put(piano(note_hz(name), 4.0, amp=0.09), 24.6 + j * 0.05, pan=(j - 1) * 0.3)
    for j, name in enumerate(['F3', 'A3', 'C4']):
        put(piano(note_hz(name), 4.0, amp=0.08), 28.2 + j * 0.05, pan=(j - 1) * 0.3)

    # ---------------- texture riser 24 -> 30 ----------------
    n = int(SR * 6.0)
    t = np.arange(n) / SR
    sw = np.random.randn(n)
    # band-pass sweep synthesized by blending two filtered noise bands
    rng = np.random.default_rng(5)
    sweep = np.zeros(n)
    block = 4096
    for b0 in range(0, n, block):
        seg = rng.standard_normal(block)
        S = np.fft.rfft(seg)
        fr = np.fft.rfftfreq(block, 1 / SR)
        center = 260 + 2600 * (b0 / n)
        S *= np.exp(-((fr - center) / (center * 0.7 + 60)) ** 2)
        seg_out = np.fft.irfft(S, block)[:len(sweep[b0:b0 + block])]
        sweep[b0:b0 + block] += seg_out
    sweep /= (np.abs(sweep).max() + 1e-9)
    sweep *= np.linspace(0.15, 1.0, n) ** 1.5 * 0.075
    put(sweep, 24.0, pan=0.0)
    # rising sine
    fr = 110 * 2 ** (np.arange(n) / n * 2.2)
    ph = 2 * np.pi * np.cumsum(fr) / SR
    put(np.sin(ph) * np.linspace(0, 1, n) ** 2 * 0.06, 24.0)

    # ---------------- percussion ----------------
    # sparse heartbeat kicks 5.5-20
    bt = 5.6
    while bt < 21.0:
        put(kick(0.5, 0.20), bt)
        put(kick(0.4, 0.13), bt + 0.30)
        bt += 2.4
    # main groove 30 -> 56
    bpm = 104.0
    beat = 60.0 / bpm
    tt = 30.0
    bi = 0
    while tt < 55.0:
        if bi % 4 == 0 or bi % 4 == 2:
            put(kick(0.5, 0.30), tt)
        if bi % 4 in (1, 3):
            put(hat(amp=0.10), tt, pan=0.25)
            put(hat(amp=0.08), tt + beat * 0.5, pan=-0.2)
        if bi % 8 == 4:  # snare-ish
            put(noise_burst(0.16, lp=0.5, amp=0.16), tt)
        tt += beat
        bi += 1
    # ---------------- UI/gameplay moments ----------------
    for tcl in [41.0, 41.6, 42.2, 42.8, 43.6, 44.4, 45.2]:
        put(click(0.05), tcl, pan=-0.1)
    # chest open: wooden thunk + sparkle
    put(kick(0.35, 0.22), 54.4)
    for i, name in enumerate(['E5', 'G5', 'B5', 'D6']):
        put(piano(note_hz(name), 1.8, amp=0.075, bright=0.8), 54.6 + i * 0.13, pan=(i - 1.5) * 0.3)
    # ---------------- outro ----------------
    for j, name in enumerate(['A2', 'A3', 'C4', 'E4']):
        put(piano(note_hz(name), 6.0, amp=0.10), 57.0 + j * 0.10, pan=(j - 1.5) * 0.25)
    # fade out the tail
    fade = np.ones(N, dtype=np.float32)
    fi = int(SR * 1.6)
    fade[-fi:] = np.linspace(1, 0, fi) ** 1.6
    out *= fade[:, None]
    # normalise and gentle limiter
    peak = np.abs(out).max()
    if peak > 0:
        out *= 0.72 / peak
    out = np.tanh(out * 1.25) * 0.92
    return out


if __name__ == '__main__':
    import wave
    buf = build()
    data = (np.clip(buf, -1, 1) * 32767).astype(np.int16)
    with wave.open('out/audio.wav', 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())
    rms = np.sqrt((buf ** 2).mean())
    print("wrote out/audio.wav  rms=%.4f peak=%.3f" % (rms, np.abs(buf).max()))

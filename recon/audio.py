"""Procedural soundtrack for the reconstruction.

The reference track is a quiet, continuous ambient bed (mono, ~-36 dBFS RMS,
broadband with strong low-mid harmonic content and no silence).  We synthesise
an original track with a similar character: soft pad + sparse piano-ish plucks
in a minor pentatonic mode, gentle noise shimmer, slow filter sweep and a
convolution reverb, mixed to the same loudness and peak level.
"""
import numpy as np
import wave

SR = 48000
DUR = 60.2333
rng = np.random.default_rng(20261128)


def adsr(n, a=0.01, d=0.2, s=0.6, r=0.4):
    env = np.ones(n, np.float32)
    na = int(a * SR); nd = int(d * SR); nr = int(r * SR)
    na = min(na, n); nd = min(nd, n - na); nr = min(nr, n - na - nd)
    if na > 0:
        env[:na] = np.linspace(0, 1, na)
    if nd > 0:
        env[na:na + nd] = np.linspace(1, s, nd)
    env[na + nd:] = s
    if nr > 0:
        env[-nr:] *= np.linspace(1, 0, nr)
    return env


def note(freq, dur, amp=0.2, kind='pluck', detune=0.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = freq * (1 + detune)
    if kind == 'pluck':
        env = adsr(n, 0.004, 0.35, 0.25, 0.5)
        x = (np.sin(2 * np.pi * f * t) * 0.6 +
             np.sin(2 * np.pi * 2 * f * t) * 0.22 +
             np.sin(2 * np.pi * 3 * f * t) * 0.10 +
             np.sin(2 * np.pi * 4.02 * f * t) * 0.05)
    elif kind == 'pad':
        env = adsr(n, 1.2, 0.8, 0.75, 1.5)
        x = (np.sin(2 * np.pi * f * t) * 0.5 +
             np.sin(2 * np.pi * (f * 1.003) * t) * 0.4 +
             np.sin(2 * np.pi * (f * 0.997) * t) * 0.4 +
             np.sin(2 * np.pi * 2 * f * t) * 0.12 +
             np.sin(2 * np.pi * 3 * f * t) * 0.06)
        # slow tremolo
        x *= (0.85 + 0.15 * np.sin(2 * np.pi * 0.13 * t + rng.random() * 6))
    elif kind == 'bell':
        env = adsr(n, 0.002, 0.6, 0.1, 1.2)
        x = np.sin(2 * np.pi * f * t) * np.exp(-t * 1.5) + 0.3 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 3)
    else:
        env = adsr(n)
        x = np.sin(2 * np.pi * f * t)
    return (x * env * amp).astype(np.float32)


def reverb(x, decay=2.2, mix=0.45):
    n = int(decay * SR)
    t = np.arange(n) / SR
    ir = rng.normal(0, 1, n).astype(np.float32) * np.exp(-t * 2.4)
    ir[:int(0.02 * SR)] *= np.linspace(0, 1, int(0.02 * SR))
    ir /= np.sqrt((ir ** 2).sum())
    wet = np.convolve(x, ir, mode='full')[:len(x)]
    return (1 - mix) * x + mix * wet


def build():
    n = int(DUR * SR)
    mix = np.zeros(n, np.float32)

    # --- harmonic pad bed: minor 9th drone chords, slowly shifting ---
    base = 146.83  # D3
    chords = [
        [1.0, 1.1892, 1.4983, 2.0],       # D minor
        [1.0, 1.2599, 1.4983, 1.7818],    # D minor7-ish
        [0.8909, 1.0, 1.3348, 1.7818],    # C-based
        [1.0, 1.1892, 1.3348, 2.0],
    ]
    seg = DUR / len(chords)
    for ci, ch in enumerate(chords):
        t0 = ci * seg - 1.2
        for k, mult in enumerate(ch):
            f = base * mult
            x = note(f, seg + 2.4, amp=0.055 / (1 + 0.3 * k), kind='pad')
            s = max(0, int(t0 * SR))
            e = min(n, s + len(x))
            if e > s:
                mix[s:e] += x[:e - s]

    # --- sparse melody: D minor pentatonic plucks ---
    scale = [293.66, 349.23, 392.00, 440.00, 523.25, 587.33, 698.46]
    t = 1.2
    while t < DUR - 1.0:
        f = scale[rng.integers(0, len(scale))]
        dur = rng.uniform(0.9, 2.2)
        amp = rng.uniform(0.05, 0.11)
        x = note(f, dur, amp=amp, kind='pluck')
        s = int(t * SR); e = min(n, s + len(x))
        mix[s:e] += x[:e - s]
        if rng.random() < 0.35:
            x2 = note(f * 2, dur * 0.8, amp=amp * 0.4, kind='bell')
            s2 = int((t + rng.uniform(0.15, 0.5)) * SR); e2 = min(n, s2 + len(x2))
            mix[s2:e2] += x2[:e2 - s2]
        t += rng.uniform(0.9, 2.4)

    # --- low bass pulses ---
    t = 0.0
    while t < DUR:
        f = base / 2 * (1.0 if rng.random() < 0.6 else 1.1892)
        x = note(f, 2.4, amp=0.055, kind='pluck')
        s = int(t * SR); e = min(n, s + len(x))
        mix[s:e] += x[:e - s]
        t += 3.0

    # --- airy noise shimmer ---
    noise = rng.normal(0, 1, n).astype(np.float32)
    # simple one-pole band-pass-ish filtering
    b = np.zeros(n, np.float32)
    prev = 0.0
    for i in range(0, n, 1):
        pass
    # vectorised low-pass + high-pass combination
    lp = np.copy(noise)
    for _ in range(3):
        lp = np.convolve(lp, np.ones(24, np.float32) / 24, mode='same')
    hp = noise - lp
    shimmer = lp * 0.06 + hp * 0.012
    lfo = 0.6 + 0.4 * np.sin(2 * np.pi * 0.08 * np.arange(n) / SR)
    mix += shimmer * lfo

    # --- reverb + gentle master shaping ---
    out = reverb(mix, decay=2.6, mix=0.42)
    # soft low shelf to add warmth
    out = np.convolve(out, np.array([0.25, 0.5, 0.25], np.float32), mode='same')
    out = np.tanh(out * 1.4) * 0.85

    # match the reference loudness: RMS ~0.0153, peak ~0.11
    rms = np.sqrt((out ** 2).mean())
    out *= (0.0153 / max(rms, 1e-9))
    peak = np.abs(out).max()
    if peak > 0.11:
        out *= 0.11 / peak
    # short fade in/out (the reference has none, but avoids clicks)
    nf = int(0.05 * SR)
    out[:nf] *= np.linspace(0, 1, nf)
    out[-nf:] *= np.linspace(1, 0, nf)
    return out.astype(np.float32)


def write_wav(path, mono):
    stereo = np.stack([mono, mono], axis=1)
    pcm = np.clip(stereo, -1, 1)
    pcm = (pcm * 32767).astype(np.int16)
    with wave.open(path, 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


if __name__ == '__main__':
    import os
    os.makedirs('recon/analysis/audio', exist_ok=True)
    m = build()
    write_wav('recon/analysis/audio/music.wav', m)
    print('wrote', len(m) / SR, 's  rms', float(np.sqrt((m ** 2).mean())), 'peak', float(np.abs(m).max()))

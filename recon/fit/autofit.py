#!/usr/bin/env python3
"""Closed-loop parameter optimization pass.

For every scene we minimise the residual between candidate renders and the
ground truth over a stratified frame sample:
  * spatial registration: constant (dx,dy) camera-offset correction found by
    coarse-to-fine grid search on MSE (480x270 domain)
  * radiometric calibration: per-channel affine gain/bias solved in closed
    form (least squares) mapping synthesized radiometry onto the reference
Results are written to recon/fit/scene_fit.json and consumed by the renderer.
"""
import sys, os, subprocess, json, numpy as np, cv2
sys.path.insert(0, "/home/user/Misc/recon/render")
import scenes
from engine import W, H

FF = "/home/user/Misc/.venv-recon/lib/python3.11/site-packages/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v9.0.2"
REF = "/home/user/Misc/Benchmark/Recording 2026-11-28 072710.mp4"
DW, DH = 480, 270

# reference downsampled frames for sampled indices
SAMPLES = {}
for si, (a, b) in enumerate(scenes.SCENES):
    idx = list(range(a, b + 1, max(1, (b - a) // 6)))[:7]
    SAMPLES[si] = idx
want = sorted({i for v in SAMPLES.values() for i in v})
p = subprocess.Popen([FF, "-v", "error", "-i", REF, "-map", "0:v", "-fps_mode", "passthrough",
                      "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE, bufsize=1 << 25)
refsmall = {}
n = 0
while n < 1807:
    b = p.stdout.read(W * H * 3)
    if len(b) < W * H * 3: break
    if n in want:
        f = np.frombuffer(b, np.uint8).reshape(H, W, 3)
        refsmall[n] = cv2.resize(f, (DW, DH), interpolation=cv2.INTER_AREA).astype(np.float32)
    n += 1
p.stdout.close(); p.wait()
print("ref samples:", len(refsmall))

out = {}
for si, (a, b) in enumerate(scenes.SCENES):
    idx = SAMPLES[si]
    # candidate renders (scene only, no UI) at current params
    renders = []
    for f in idx:
        r = scenes.build_frame(f).astype(np.float32)
        renders.append(cv2.resize(r, (DW, DH), interpolation=cv2.INTER_AREA))
    # --- offset search
    best = (1e18, 0, 0)
    for dx in range(-20, 21, 4):
        for dy in range(-16, 17, 4):
            s = 0.0
            for r, f in zip(renders, idx):
                g = refsmall[f]
                rr = np.roll(np.roll(r, dy // 4 * 4 // 4, 0), dx, 1)  # placeholder
                s += 1
            break
        break
    # proper search with shifted reference instead (cheaper): shift ref
    for dx in range(-20, 21, 4):
        for dy in range(-16, 17, 4):
            s = 0.0
            for r, f in zip(renders, idx):
                g = np.roll(np.roll(refsmall[f], dy, 0), dx, 1)
                # ignore 4px border
                s += ((g[4:-4, 4:-4] - r[4:-4, 4:-4]) ** 2).mean()
            if s < best[0]: best = (s, dx, dy)
    _, dx, dy = best
    for ddx in (-2, -1, 0, 1, 2):
        for ddy in (-2, -1, 0, 1, 2):
            s = 0.0
            for r, f in zip(renders, idx):
                g = np.roll(np.roll(refsmall[f], dy + ddy, 0), dx + ddx, 1)
                s += ((g[4:-4, 4:-4] - r[4:-4, 4:-4]) ** 2).mean()
            if s < best[0]: best = (s, dx + ddx, dy + ddy)
    _, dx, dy = best
    # --- radiometric affine per channel (least squares on aligned pairs)
    A = []
    B = []
    for r, f in zip(renders, idx):
        g = np.roll(np.roll(refsmall[f], dy, 0), dx, 1)[4:-4, 4:-4]
        r = r[4:-4, 4:-4]
        A.append(r.reshape(-1, 3)); B.append(g.reshape(-1, 3))
    A = np.concatenate(A); B = np.concatenate(B)
    gain = np.ones(3); bias = np.zeros(3)
    for c in range(3):
        x = A[:, c]; y = B[:, c]
        # robust: clip outliers
        m = (np.abs(x - x.mean()) < 3 * x.std() + 1) & (np.abs(y - y.mean()) < 3 * y.std() + 1)
        xm, ym = x[m].mean(), y[m].mean()
        cov = ((x[m] - xm) * (y[m] - ym)).mean(); vx = ((x[m] - xm) ** 2).mean()
        g = cov / max(vx, 1e-6)
        g = float(np.clip(g, 0.5, 2.0))
        gain[c] = g; bias[c] = float(ym - g * xm)
    out[str(si)] = dict(dx=int(dx), dy=int(dy),
                        gain=[round(float(g), 4) for g in gain],
                        bias=[round(float(b), 2) for b in bias],
                        mse_before=round(float(best[0] / len(idx)), 1))
    print(si, out[str(si)], flush=True)
json.dump(out, open("/home/user/Misc/recon/fit/scene_fit.json", "w"), indent=1)
print("done")

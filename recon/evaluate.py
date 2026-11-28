"""Objective evaluation of the reconstruction against the reference video.

Streams both videos at a fixed resolution, computes per-frame MSE / PSNR /
SSIM / gradient-similarity / histogram distance, and writes a report with
per-shot breakdown plus global means.
"""
import json
import os
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import imageio_ffmpeg

REF = 'Benchmark/Recording 2026-11-28 072710.mp4'
OUT = 'recon/output/benchmark_reconstructed.mp4'
W, H = 480, 270


def frames(path, w=W, h=H):
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [ff, '-v', 'error', '-i', path, '-vf', f'scale={w}:{h}',
           '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-']
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, bufsize=10 ** 8)
    n = w * h * 3
    try:
        while True:
            b = p.stdout.read(n)
            if len(b) < n:
                break
            yield np.frombuffer(b, np.uint8).reshape(h, w, 3)
    finally:
        p.stdout.close()
        p.kill()


def gaussian_kernel(size=11, sigma=1.5):
    x = np.arange(size) - size // 2
    k = np.exp(-(x ** 2) / (2 * sigma ** 2))
    k /= k.sum()
    return k


K = gaussian_kernel()


def blur(img):
    # separable gaussian on each channel
    out = np.empty_like(img, dtype=np.float32)
    for c in range(img.shape[2]):
        a = img[:, :, c].astype(np.float32)
        a = np.apply_along_axis(lambda r: np.convolve(r, K, mode='same'), 1, a)
        a = np.apply_along_axis(lambda r: np.convolve(r, K, mode='same'), 0, a)
        out[:, :, c] = a
    return out


def ssim(a, b):
    a = a.astype(np.float32)
    b = b.astype(np.float32)
    C1 = (0.01 * 255) ** 2
    C2 = (0.03 * 255) ** 2
    mu_a = blur(a)
    mu_b = blur(b)
    va = blur(a * a) - mu_a ** 2
    vb = blur(b * b) - mu_b ** 2
    cab = blur(a * b) - mu_a * mu_b
    s = ((2 * mu_a * mu_b + C1) * (2 * cab + C2)) / ((mu_a ** 2 + mu_b ** 2 + C1) * (va + vb + C2))
    return float(s.mean())


def gradients(img):
    g = img.astype(np.float32).mean(axis=2)
    gx = np.zeros_like(g); gy = np.zeros_like(g)
    gx[:, 1:-1] = (g[:, 2:] - g[:, :-2]) * 0.5
    gy[1:-1, :] = (g[2:, :] - g[:-2, :]) * 0.5
    return gx, gy


def grad_sim(ga, gb):
    ax, ay = gradients(ga)
    bx, by = gradients(gb)
    num = 2 * (ax * bx + ay * by)
    den = ax ** 2 + ay ** 2 + bx ** 2 + by ** 2 + 1e-6
    return float((num / den).mean())


def hist_dist(a, b, bins=32):
    ha, _ = np.histogramdd(a.reshape(-1, 3), bins=(bins, bins, bins), range=[(0, 255)] * 3)
    hb, _ = np.histogramdd(b.reshape(-1, 3), bins=(bins, bins, bins), range=[(0, 255)] * 3)
    ha = ha / ha.sum(); hb = hb / hb.sum()
    return float(0.5 * np.abs(ha - hb).sum())


SHOTS = [
    ('intro', 0, 350), ('forest', 351, 476), ('house_exit', 477, 562),
    ('house_wide', 563, 606), ('gate', 607, 671), ('hall', 672, 753),
    ('wall_pan', 754, 796), ('map', 797, 1003), ('castle', 1004, 1134),
    ('gp_field', 1135, 1346), ('gp_field2', 1347, 1557), ('gp_arch', 1558, 1696),
    ('gp_dark', 1697, 1806),
]


def main():
    ref = list(frames(REF))
    out = list(frames(OUT))
    n = min(len(ref), len(out))
    print(f'reference frames {len(ref)}, reconstruction frames {len(out)} -> comparing {n}')
    mse = np.zeros(n); ps = np.zeros(n); ss = np.zeros(n); gs = np.zeros(n)
    for i in range(n):
        a, b = ref[i], out[i]
        d = (a.astype(np.float32) - b.astype(np.float32))
        m = float((d ** 2).mean())
        mse[i] = m
        ps[i] = 10 * np.log10(255.0 ** 2 / max(m, 1e-9))
        ss[i] = ssim(a, b)
        gs[i] = grad_sim(a, b)
        if i % 100 == 0:
            print(f'  frame {i}/{n} mse={m:.1f} psnr={ps[i]:.2f} ssim={ss[i]:.4f}', flush=True)
    hd = hist_dist(ref[0], out[0])
    report = {
        'frames_reference': len(ref), 'frames_reconstruction': len(out),
        'compared_frames': n,
        'mse_mean': float(mse.mean()), 'psnr_mean': float(ps[i] for i in [0]), 
        'ssim_mean': float(ss.mean()), 'grad_sim_mean': float(gs.mean()),
        'per_shot': [],
    }
    report['psnr_mean'] = float(ps.mean())
    for name, f0, f1 in SHOTS:
        lo, hi = min(f0, n - 1), min(f1, n - 1)
        report['per_shot'].append({
            'shot': name, 'frames': [f0, f1],
            'ssim': float(ss[lo:hi + 1].mean()),
            'psnr': float(ps[lo:hi + 1].mean()),
            'grad_sim': float(gs[lo:hi + 1].mean()),
        })
    # colour statistics
    ref_mean = np.mean([f.reshape(-1, 3).mean(0) for f in ref[:n]], axis=0)
    out_mean = np.mean([f.reshape(-1, 3).mean(0) for f in out[:n]], axis=0)
    report['ref_mean_rgb'] = ref_mean.tolist()
    report['out_mean_rgb'] = out_mean.tolist()
    os.makedirs('recon/output', exist_ok=True)
    with open('recon/output/metrics.json', 'w') as fh:
        json.dump(report, fh, indent=2)
    print(json.dumps({k: v for k, v in report.items() if k != 'per_shot'}, indent=2))
    for row in report['per_shot']:
        print(f"{row['shot']:12s} ssim={row['ssim']:.4f} psnr={row['psnr']:.2f} grad={row['grad_sim']:.4f}")


if __name__ == '__main__':
    main()

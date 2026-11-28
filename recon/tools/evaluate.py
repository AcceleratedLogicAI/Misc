"""Compare the reconstruction against the reference recording.

Streams both videos, downsamples to 480x270, and reports per-frame SSIM / PSNR
(plus a small set of region scores).  Writes out/metrics.csv and a summary.
"""
import os, sys, json, subprocess
import numpy as np
import imageio_ffmpeg

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = os.path.join(HERE, '..', 'Benchmark', 'Recording 2026-11-28 072710.mp4')
MINE = os.path.join(HERE, 'benchmark_reconstructed.mp4')
W, H = 480, 270
WIN = 8


def frames(path):
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    p = subprocess.Popen([ff, '-v', 'error', '-i', path, '-vf', 'scale=%d:%d' % (W, H),
                          '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                         stdout=subprocess.PIPE, bufsize=1 << 20)
    n = W * H * 3
    while True:
        buf = p.stdout.read(n)
        if len(buf) < n:
            break
        yield np.frombuffer(buf, np.uint8).reshape(H, W, 3).astype(np.float32)
    p.stdout.close()
    p.wait()


def boxfilt(a, k=WIN):
    """Mean filter over k x k window using integral images (per channel)."""
    c = np.cumsum(np.cumsum(a, 0), 1)
    c = np.pad(c, ((1, 0), (1, 0), (0, 0)))
    h, w = a.shape[:2]
    out = (c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]) / (k * k)
    return out


def ssim_map(x, y):
    C1, C2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    mx, my = boxfilt(x), boxfilt(y)
    vx = boxfilt(x * x) - mx * mx
    vy = boxfilt(y * y) - my * my
    cxy = boxfilt(x * y) - mx * my
    s = ((2 * mx * my + C1) * (2 * cxy + C2)) / ((mx * mx + my * my + C1) * (vx + vy + C2))
    return s.mean(axis=2), s.mean()


def main(limit=None):
    rows = []
    g = frames(REF)
    m = frames(MINE)
    for i, (a, b) in enumerate(zip(g, m)):
        if limit and i >= limit:
            break
        _, s = ssim_map(a, b)
        mse = float(np.mean((a - b) ** 2))
        psnr = 10 * np.log10(255.0 ** 2 / max(mse, 1e-6))
        rows.append((i, s, psnr))
        if i % 60 == 0:
            print('  %4d  ssim=%.4f  psnr=%.2f' % (i, s, psnr), flush=True)
    arr = np.array(rows)
    with open(os.path.join(HERE, 'out', 'metrics.csv'), 'w') as f:
        f.write('frame,ssim,psnr\n')
        for r in rows:
            f.write('%d,%.5f,%.3f\n' % r)
    summary = dict(frames=int(len(arr)), ssim_mean=float(arr[:, 1].mean()),
                   ssim_median=float(np.median(arr[:, 1])),
                   psnr_mean=float(arr[:, 2].mean()),
                   ssim_p10=float(np.percentile(arr[:, 1], 10)),
                   ssim_p90=float(np.percentile(arr[:, 1], 90)))
    json.dump(summary, open(os.path.join(HERE, 'out', 'metrics.json'), 'w'), indent=1)
    print(json.dumps(summary, indent=1))
    return summary


if __name__ == '__main__':
    main(int(sys.argv[1]) if len(sys.argv) > 1 else None)

"""SSIM/PSNR on a sample of frames at full 1920x1080 resolution."""
import os, sys, json, subprocess
import numpy as np
import imageio_ffmpeg

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = os.path.join(HERE, '..', 'Benchmark', 'Recording 2026-11-28 072710.mp4')
MINE = os.path.join(HERE, 'benchmark_reconstructed.mp4')
W, H, STEP = 1920, 1080, 30


def read(path):
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    p = subprocess.Popen([ff, '-v', 'error', '-i', path, '-vf', 'select=not(mod(n\\,%d))' % STEP,
                          '-fps_mode', 'passthrough', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                         stdout=subprocess.PIPE, bufsize=1 << 22)
    n = W * H * 3
    while True:
        b = p.stdout.read(n)
        if len(b) < n:
            break
        yield np.frombuffer(b, np.uint8).reshape(H, W, 3).astype(np.float32)
    p.stdout.close(); p.wait()


def box(a, k=16):
    c = np.cumsum(np.cumsum(a, 0), 1)
    c = np.pad(c, ((1, 0), (1, 0), (0, 0)))
    return (c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]) / (k * k)


def ssim(x, y):
    C1, C2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    mx, my = box(x), box(y)
    vx, vy = box(x * x) - mx * mx, box(y * y) - my * my
    cxy = box(x * y) - mx * my
    s = ((2 * mx * my + C1) * (2 * cxy + C2)) / ((mx * mx + my * my + C1) * (vx + vy + C2))
    return float(s.mean())


vals = []
for i, (a, b) in enumerate(zip(read(REF), read(MINE))):
    s = ssim(a, b)
    mse = float(np.mean((a - b) ** 2))
    vals.append((i * STEP, s, 10 * np.log10(255.0 ** 2 / max(mse, 1e-6))))
arr = np.array(vals)
out = dict(frames=len(arr), step=STEP, ssim_mean=float(arr[:, 1].mean()),
           ssim_median=float(np.median(arr[:, 1])), psnr_mean=float(arr[:, 2].mean()),
           ssim_min=float(arr[:, 1].min()), ssim_max=float(arr[:, 1].max()))
json.dump(out, open(os.path.join(HERE, 'out', 'metrics_hires.json'), 'w'), indent=1)
print(json.dumps(out, indent=1))

"""Quantitative validation of the reconstruction against the reference.

Samples frames across the whole video from both the reference MP4 and the
reconstructed MP4, and reports MSE / PSNR / SSIM per scene and overall, plus
mean absolute error and a colour-histogram distance.  Frames are decoded with
ffmpeg only (no original frames are reused in the reconstruction itself; this
script is analysis-only).
"""
import subprocess, sys, os
import numpy as np
import cv2

FF = '/home/user/Misc/.venv/bin/ffmpeg'
REF = '/home/user/Misc/Benchmark/Recording 2026-11-28 072710.mp4'
OUT = '/home/user/Misc/benchmark_reconstructed.mp4'

SCENES = [("S1 village", 0, 351), ("S2 jungle", 351, 477),
          ("S3 house", 477, 563), ("S4 fight", 563, 754),
          ("S5 map", 754, 917), ("S6 label", 917, 1005),
          ("S7 town", 1005, 1141), ("S8 forest", 1141, 1251),
          ("S9 dialog", 1251, 1334), ("S10 run", 1334, 1534),
          ("S11 ruins", 1534, 1770), ("S12 dark", 1770, 1807)]


def grab(path, t):
    p = subprocess.run([FF, '-v', 'error', '-ss', f'{t:.4f}', '-i', path,
                        '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt',
                        'rgb24', '-'], capture_output=True)
    a = np.frombuffer(p.stdout, np.uint8)
    if a.size != 1920 * 1080 * 3:
        return None
    return a.reshape(1080, 1920, 3).astype(np.float32)


def ssim_gray(a, b):
    ga = cv2.cvtColor(a.astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32)
    gb = cv2.cvtColor(b.astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32)
    C1, C2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    k = 11
    win = np.ones((k, k), np.float32) / (k * k)
    from numpy.lib.stride_tricks import sliding_window_view
    ma = cv2.filter2D(ga, -1, win)
    mb = cv2.filter2D(gb, -1, win)
    sa = cv2.filter2D(ga * ga, -1, win) - ma * ma
    sb = cv2.filter2D(gb * gb, -1, win) - mb * mb
    sab = cv2.filter2D(ga * gb, -1, win) - ma * mb
    s = ((2 * ma * mb + C1) * (2 * sab + C2)) / \
        ((ma * ma + mb * mb + C1) * (sa + sb + C2))
    return float(s.mean())


def main():
    times = [i / 30.0 for i in range(15, 1807, 60)]
    rows = []
    for t in times:
        a = grab(REF, t)
        b = grab(OUT, t)
        if a is None or b is None:
            continue
        mse = float(((a - b) ** 2).mean())
        psnr = 10 * np.log10(255 ** 2 / max(mse, 1e-9))
        ss = ssim_gray(a, b)
        mae = float(np.abs(a - b).mean())
        # hue histogram distance
        ha = cv2.calcHist([a.astype(np.uint8)], [0, 1], None, [16, 16], [0, 256, 0, 256])
        hb = cv2.calcHist([b.astype(np.uint8)], [0, 1], None, [16, 16], [0, 256, 0, 256])
        cv2.normalize(ha, ha); cv2.normalize(hb, hb)
        hd = float(cv2.compareHist(ha, hb, cv2.HISTCMP_BHATTACHARYYA))
        rows.append((t, mse, psnr, ss, mae, hd))
    print(f"{'t':>6} {'MSE':>10} {'PSNR':>7} {'SSIM':>6} {'MAE':>7} {'hist':>6}")
    for t, mse, psnr, ss, mae, hd in rows:
        print(f"{t:6.2f} {mse:10.1f} {psnr:7.2f} {ss:6.3f} {mae:7.2f} {hd:6.3f}")
    if rows:
        arr = np.array([[r[1], r[2], r[3], r[4], r[5]] for r in rows])
        print('MEAN   MSE %.1f  PSNR %.2f  SSIM %.3f  MAE %.2f  hist %.3f'
              % (arr[:, 0].mean(), arr[:, 1].mean(), arr[:, 2].mean(),
                 arr[:, 3].mean(), arr[:, 4].mean()))
    # per scene
    for name, a0, a1 in SCENES:
        sel = [r for r in rows if a0 / 30 <= r[0] < a1 / 30]
        if sel:
            arr = np.array([[r[1], r[2], r[3]] for r in sel])
            print('%-12s PSNR %6.2f  SSIM %6.3f' %
                  (name, arr[:, 1].mean(), arr[:, 2].mean()))


if __name__ == '__main__':
    main()
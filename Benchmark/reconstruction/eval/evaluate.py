"""Quantitative comparison of the reconstruction against the reference video (analysis only).

Computes, for EVERY frame, MSE / PSNR (RGB, 0-255) and SSIM (luma, Gaussian window) at an evaluation
resolution (default 480x270, i.e. 1/4 linear scale, to keep the full-video pass tractable), plus a
global colour-histogram correlation.  Writes per-frame CSV and a JSON summary with per-segment stats.

usage: python3 eval/evaluate.py REF.mp4 RECON.mp4 [--w 480 --h 270] [--out eval/results]
"""
import argparse
import csv
import json
import os
import sys
import numpy as np
import cv2
import av

SEGMENTS = [
    (0, 351, 'village plaza (stylised)'), (351, 477, 'path / lightning'), (477, 513, 'porch'),
    (513, 563, 'house dolly'), (563, 607, 'teal arch'), (607, 746, 'duel'), (746, 916, 'plank wipe + map'),
    (916, 1004, 'statue'), (1004, 1141, 'arena wide'), (1141, 1248, 'dark forest'), (1248, 1332, 'difficulty button'),
    (1332, 1531, 'countdown POV'), (1531, 1770, 'run into plaza'), (1770, 1807, 'chest GUI'),
]


def frames(path, w, h):
    c = av.open(path)
    for f in c.decode(video=0):
        a = f.to_ndarray(format='rgb24')
        yield cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA)


def ssim(a, b):
    a = a.astype(np.float64)
    b = b.astype(np.float64)
    C1, C2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    k = (0, 0)
    mu_a = cv2.GaussianBlur(a, k, 1.5)
    mu_b = cv2.GaussianBlur(b, k, 1.5)
    saa = cv2.GaussianBlur(a * a, k, 1.5) - mu_a ** 2
    sbb = cv2.GaussianBlur(b * b, k, 1.5) - mu_b ** 2
    sab = cv2.GaussianBlur(a * b, k, 1.5) - mu_a * mu_b
    m = ((2 * mu_a * mu_b + C1) * (2 * sab + C2)) / ((mu_a ** 2 + mu_b ** 2 + C1) * (saa + sbb + C2))
    return float(m.mean())


def hist_corr(a, b):
    ha = cv2.calcHist([a], [0, 1, 2], None, [8, 8, 8], [0, 256] * 3).ravel()
    hb = cv2.calcHist([b], [0, 1, 2], None, [8, 8, 8], [0, 256] * 3).ravel()
    return float(cv2.compareHist(ha.astype(np.float32), hb.astype(np.float32), cv2.HISTCMP_CORREL))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('ref')
    ap.add_argument('rec')
    ap.add_argument('--w', type=int, default=480)
    ap.add_argument('--h', type=int, default=270)
    ap.add_argument('--out', default='eval/results')
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    rows = []
    for i, (a, b) in enumerate(zip(frames(args.ref, args.w, args.h), frames(args.rec, args.w, args.h))):
        mse = float(((a.astype(np.float64) - b.astype(np.float64)) ** 2).mean())
        psnr = 10 * np.log10(255 ** 2 / max(mse, 1e-9))
        ya = cv2.cvtColor(a, cv2.COLOR_RGB2GRAY)
        yb = cv2.cvtColor(b, cv2.COLOR_RGB2GRAY)
        rows.append({'frame': i, 'mse': mse, 'psnr': psnr, 'ssim': ssim(ya, yb), 'hist_corr': hist_corr(a, b),
                     'mean_abs_luma_diff': float(np.abs(ya.astype(float) - yb.astype(float)).mean())})
        if i % 200 == 0:
            print(i, rows[-1], flush=True)
    with open(os.path.join(args.out, 'per_frame.csv'), 'w', newline='') as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        wr.writeheader()
        wr.writerows(rows)
    keys = ['mse', 'psnr', 'ssim', 'hist_corr', 'mean_abs_luma_diff']

    def stats(rs):
        return {k: {'mean': float(np.mean([r[k] for r in rs])), 'median': float(np.median([r[k] for r in rs])),
                    'min': float(np.min([r[k] for r in rs])), 'max': float(np.max([r[k] for r in rs]))} for k in keys}

    ref_c = av.open(args.ref).streams.video[0]
    rec_c = av.open(args.rec).streams.video[0]
    summary = {
        'eval_resolution': [args.w, args.h], 'frames_compared': len(rows),
        'ref': {'frames': ref_c.frames, 'fps': float(ref_c.average_rate), 'size': [ref_c.codec_context.width, ref_c.codec_context.height]},
        'rec': {'frames': rec_c.frames, 'fps': float(rec_c.average_rate), 'size': [rec_c.codec_context.width, rec_c.codec_context.height]},
        'overall': stats(rows),
        'segments': [{'range': [a, b], 'name': n, **stats([r for r in rows if a <= r['frame'] < b])} for a, b, n in SEGMENTS if any(a <= r['frame'] < b for r in rows)],
    }
    with open(os.path.join(args.out, 'summary.json'), 'w') as f:
        json.dump(summary, f, indent=1)
    print(json.dumps(summary['overall'], indent=1))


if __name__ == '__main__':
    main()

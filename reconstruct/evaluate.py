"""Objective comparison between the reconstruction and the reference video.

Computes SSIM / PSNR / MSE per frame and per shot, plus per-segment colour
statistics that drive the colour-calibration pass (calibrate.py).
"""
import argparse
import json
import os
import subprocess

import numpy as np
import cv2
import imageio_ffmpeg

FF = imageio_ffmpeg.get_ffmpeg_exe()
REF = "../Benchmark/Recording 2026-11-28 072710.mp4"


def decode(path, w=480, h=270):
    p = subprocess.run([FF, "-v", "error", "-i", path, "-vf", f"scale={w}:{h}",
                        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                       capture_output=True)
    buf = np.frombuffer(p.stdout, np.uint8)
    n = buf.size // (w * h * 3)
    return buf[:n * w * h * 3].reshape(n, h, w, 3)


def ssim(a, b, sigma=1.5, s=1.0):
    a = a.astype(np.float32)
    b = b.astype(np.float32)
    C1 = (0.01 * 255) ** 2
    C2 = (0.03 * 255) ** 2
    mu1 = cv2.GaussianBlur(a, (0, 0), sigma)
    mu2 = cv2.GaussianBlur(b, (0, 0), sigma)
    s1 = cv2.GaussianBlur(a * a, (0, 0), sigma) - mu1 * mu1
    s2 = cv2.GaussianBlur(b * b, (0, 0), sigma) - mu2 * mu2
    s12 = cv2.GaussianBlur(a * b, (0, 0), sigma) - mu1 * mu2
    num = (2 * mu1 * mu2 + C1) * (2 * s12 + C2)
    den = (mu1 ** 2 + mu2 ** 2 + C1) * (s1 + s2 + C2)
    return float((num / den).mean())


def psnr(a, b):
    mse = float(((a.astype(np.float32) - b.astype(np.float32)) ** 2).mean())
    return 10 * np.log10(255.0 ** 2 / max(mse, 1e-9)), mse


SEGMENTS = [("art1", 0.0, 12.1), ("art2", 12.1, 15.9), ("art3", 15.9, 18.77),
            ("art4", 18.77, 20.23), ("game1", 20.23, 24.6), ("map", 24.6, 28.57),
            ("game2", 28.57, 33.47), ("castle", 33.47, 37.87),
            ("blur1", 37.87, 42.87), ("blur2", 42.87, 48.0),
            ("soft", 48.0, 51.0), ("pedestal", 51.0, 59.0),
            ("night", 59.0, 60.23)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mine", default="out/v1.mp4")
    ap.add_argument("--json", default="out/metrics.json")
    ap.add_argument("--calib", default="out/calib.json")
    ap.add_argument("--refstats", action="store_true")
    args = ap.parse_args()

    ref = decode(REF)
    mine = decode(args.mine)
    n = min(len(ref), len(mine))
    print(f"reference frames {len(ref)}, reconstruction frames {len(mine)}")

    per = []
    rgb_ref = {k: [] for k, _, _ in SEGMENTS}
    rgb_mine = {k: [] for k, _, _ in SEGMENTS}
    for i in range(n):
        t = i / 30.0
        seg = next((k for k, a, b in SEGMENTS if a <= t < b), SEGMENTS[-1][0])
        g1 = cv2.cvtColor(ref[i], cv2.COLOR_RGB2GRAY)
        g2 = cv2.cvtColor(mine[i], cv2.COLOR_RGB2GRAY)
        s = ssim(g1, g2)
        p, mse = psnr(ref[i], mine[i])
        per.append((i, t, seg, s, p, mse))
        rgb_ref[seg].append(ref[i].reshape(-1, 3).mean(axis=0))
        rgb_mine[seg].append(mine[i].reshape(-1, 3).mean(axis=0))

    ss = np.array([x[3] for x in per])
    pp = np.array([x[4] for x in per])
    print(f"\nmean SSIM = {ss.mean():.4f}   mean PSNR = {pp.mean():.2f} dB  "
          f"mean MSE = {np.mean([x[5] for x in per]):.1f}")
    print(f"{'segment':10s} {'frames':>7s} {'SSIM':>7s} {'PSNR':>7s} "
          f"{'ref RGB':>20s} {'mine RGB':>20s}")
    out = {}
    for k, a, b in SEGMENTS:
        idx = [i for i, x in enumerate(per) if x[2] == k]
        if not idx:
            continue
        s = np.mean([per[i][3] for i in idx])
        p = np.mean([per[i][4] for i in idx])
        cr = np.mean(rgb_ref[k], axis=0)
        cm = np.mean(rgb_mine[k], axis=0)
        print(f"{k:10s} {len(idx):7d} {s:7.4f} {p:7.2f} "
              f"({cr[0]:5.1f},{cr[1]:5.1f},{cr[2]:5.1f})   "
              f"({cm[0]:5.1f},{cm[1]:5.1f},{cm[2]:5.1f})")
        out[k] = dict(ssim=float(s), psnr=float(p), ref_mean=cr.tolist(),
                      mine_mean=cm.tolist(),
                      ref_std=np.mean([ref[i].reshape(-1, 3).std(axis=0)
                                       for i in idx[:40]], axis=0).tolist(),
                      mine_std=np.mean([mine[i].reshape(-1, 3).std(axis=0)
                                        for i in idx[:40]], axis=0).tolist())
    out["overall"] = dict(ssim=float(ss.mean()), psnr=float(pp.mean()),
                          mse=float(np.mean([x[5] for x in per])), frames=n)
    json.dump(out, open(args.json, "w"), indent=1)

    # colour calibration: per-channel affine map fitted on the segment means
    calib = {}
    for k in out:
        if k == "overall":
            continue
        cr = np.array(out[k]["ref_mean"])
        cm = np.maximum(np.array(out[k]["mine_mean"]), 1e-3)
        sr = np.array(out[k]["ref_std"])
        sm = np.maximum(np.array(out[k]["mine_std"]), 1e-3)
        gain = np.clip(cr / cm, 0.6, 1.8)
        contrast = np.clip(sr / sm, 0.7, 1.5)
        calib[k] = dict(gain=gain.tolist(), contrast=contrast.tolist(),
                        target=cr.tolist(), cur=cm.tolist())
    json.dump(calib, open(args.calib, "w"), indent=1)
    print(f"\nwrote {args.json} and {args.calib}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Closed-loop validation: bijective frame registration ref vs rec.

Streams both containers in lock-step (frame-exact, 1807 frames) and computes
per-frame MSE / PSNR / SSIM (grayscale) plus, on a stratified sample,
colour SSIM, CIEDE2000 mean deltaE, Sobel edge IoU and inter-frame flicker.
Writes aggregate telemetry to recon/validate/metrics.json.
"""
import subprocess, sys, json, numpy as np
from skimage.metrics import structural_similarity as ssim, mean_squared_error
from skimage.color import rgb2lab, deltaE_ciede2000
import cv2

FF = "/home/user/Misc/.venv-recon/lib/python3.11/site-packages/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v9.0.2"
REF = "/home/user/Misc/Benchmark/Recording 2026-11-28 072710.mp4"
REC = sys.argv[1] if len(sys.argv) > 1 else "/home/user/Misc/benchmark_reconstructed.mp4"
W, H, N = 1920, 1080, 1807

def stream(path):
    return subprocess.Popen([FF, "-v", "error", "-i", path, "-map", "0:v",
                             "-fps_mode", "passthrough", "-f", "rawvideo",
                             "-pix_fmt", "rgb24", "-"],
                            stdout=subprocess.PIPE, bufsize=1 << 25)
pa, pb = stream(REF), stream(REC)
rows = []
prev_a = prev_b = None
f = 0
while f < N:
    ba = pa.stdout.read(W * H * 3); bb = pb.stdout.read(W * H * 3)
    if len(ba) < W * H * 3 or len(bb) < W * H * 3: break
    a = np.frombuffer(ba, np.uint8).reshape(H, W, 3)
    b = np.frombuffer(bb, np.uint8).reshape(H, W, 3)
    ga = cv2.cvtColor(a, cv2.COLOR_RGB2GRAY).astype(np.float32)
    gb = cv2.cvtColor(b, cv2.COLOR_RGB2GRAY).astype(np.float32)
    mse = float(mean_squared_error(ga, gb))
    psnr = float(10 * np.log10(255 ** 2 / mse)) if mse > 0 else 99.0
    s = float(ssim(ga, gb, data_range=255))
    row = dict(f=f, mse=round(mse, 2), psnr=round(psnr, 3), ssim=round(s, 4))
    if f % 30 == 0:
        sc = float(ssim(a, b, data_range=255, channel_axis=2))
        la = rgb2lab(a.astype(np.float32) / 255.0)
        lb = rgb2lab(b.astype(np.float32) / 255.0)
        de = float(deltaE_ciede2000(la, lb).mean())
        ea = cv2.Canny(a, 60, 160) > 0; eb = cv2.Canny(b, 60, 160) > 0
        iou = float((ea & eb).sum() / max(1, (ea | eb).sum()))
        row.update(ssim_c=round(sc, 4), dE00=round(de, 2), edge_iou=round(iou, 3))
        if prev_a is not None:
            fl_a = float(np.abs(a.astype(np.int16) - prev_a).mean())
            fl_b = float(np.abs(b.astype(np.int16) - prev_b).mean())
            row.update(flick_ref=round(fl_a, 2), flick_rec=round(fl_b, 2))
    rows.append(row)
    prev_a = a.astype(np.int16); prev_b = b.astype(np.int16)
    f += 1
    if f % 300 == 0: print("validated", f, flush=True)
pa.stdout.close(); pb.stdout.close(); pa.wait(); pb.wait()

def agg(k):
    v = np.array([r[k] for r in rows if k in r], np.float64)
    return dict(mean=round(float(v.mean()), 4), median=round(float(np.median(v)), 4),
                worst=round(float(v.min() if k in ("ssim", "ssim_c", "psnr", "edge_iou") else v.max()), 4))
out = dict(frames=len(rows),
           ssim=agg("ssim"), psnr=agg("psnr"), mse=agg("mse"),
           ssim_color=agg("ssim_c"), dE00=agg("dE00"), edge_iou=agg("edge_iou"),
           per_scene={})
SC = [(0, 350, "S1 plaza cinematic"), (351, 445, "S2 corridor"), (446, 495, "S3 interior"),
      (496, 562, "S4 house"), (563, 765, "S5 stone fight"), (766, 778, "S6 planks"),
      (779, 900, "S7 map"), (901, 1004, "S8 pedestals"), (1005, 1142, "S9 sunset wide"),
      (1143, 1259, "S10 fpv fight"), (1260, 1347, "S11 difficulty"), (1348, 1557, "S12 field"),
      (1558, 1795, "S13 ruins"), (1796, 1806, "S14 chart")]
for a, b, name in SC:
    sel = [r for r in rows if a <= r["f"] <= b]
    out["per_scene"][name] = dict(
        ssim=round(float(np.mean([r["ssim"] for r in sel])), 4),
        psnr=round(float(np.mean([r["psnr"] for r in sel])), 2))
json.dump(dict(summary=out, rows=rows), open("/home/user/Misc/recon/validate/metrics.json", "w"))
print(json.dumps(out, indent=1))

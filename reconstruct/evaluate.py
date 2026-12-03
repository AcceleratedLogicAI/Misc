"""Quantitative validation of benchmark_reconstructed.mp4 against the reference.

Reports per-frame MSE / PSNR / SSIM (grayscale) for EVERY frame, plus per-scene
aggregates, and writes analysis/metrics.json + a diff-heatmap contact sheet.
Reference is used for READ-ONLY comparison; nothing is copied into the output.
"""
import argparse, json, sys
import numpy as np
import cv2
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = os.path.join(ROOT, "Benchmark", "Recording 2026-11-28 072710.mp4")
REC = os.path.join(ROOT, "benchmark_reconstructed.mp4")

SCENES = [
    (0, 100, "open"), (100, 200, "duel"), (200, 351, "chest"), (351, 477, "treefight"),
    (477, 563, "doorway"), (563, 655, "crownfight"), (655, 700, "difficulty"), (700, 908, "map"),
    (908, 920, "crossfade"), (920, 1004, "sword4000"), (1004, 1110, "cornucopia"),
    (1110, 1300, "first_person_plaza"), (1300, 1430, "loot_body"), (1430, 1520, "countdown_go"),
    (1520, 1700, "first_person_run"), (1700, 1770, "runners_trident"), (1770, 1807, "end_chest_ui"),
]

def ssim_frame(a, b):
    a = a.astype(np.float32); b = b.astype(np.float32)
    C1, C2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    mu1 = cv2.GaussianBlur(a, (11, 11), 1.5)
    mu2 = cv2.GaussianBlur(b, (11, 11), 1.5)
    mu1_sq, mu2_sq, mu1_mu2 = mu1 * mu1, mu2 * mu2, mu1 * mu2
    sigma1 = cv2.GaussianBlur(a * a, (11, 11), 1.5) - mu1_sq
    sigma2 = cv2.GaussianBlur(b * b, (11, 11), 1.5) - mu2_sq
    sigma12 = cv2.GaussianBlur(a * b, (11, 11), 1.5) - mu1_mu2
    ssim_map = ((2 * mu1_mu2 + C1) * (2 * sigma12 + C2)) / ((mu1_sq + mu2_sq + C1) * (sigma1 + sigma2 + C2))
    return float(ssim_map.mean())

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--step", type=int, default=1, help="evaluate every Nth frame (default: all)")
    ap.add_argument("--out", default=os.path.join(ROOT, "analysis", "metrics.json"))
    ap.add_argument("--heatmap", default=os.path.join(ROOT, "analysis", "diff_heatmaps.jpg"))
    args = ap.parse_args()

    cap_ref = cv2.VideoCapture(REF)
    cap_rec = cv2.VideoCapture(REC)
    n_ref = int(cap_ref.get(cv2.CAP_PROP_FRAME_COUNT))
    n_rec = int(cap_rec.get(cv2.CAP_PROP_FRAME_COUNT))
    print(f"ref frames={n_ref}  rec frames={n_rec}")

    per_frame = []
    heat_tiles = []
    i = 0
    while True:
        ok_r, fr = cap_ref.read()
        ok_c, fc = cap_rec.read()
        if not ok_r or not ok_c:
            break
        if i % args.step == 0:
            ga = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
            gb = cv2.cvtColor(fc, cv2.COLOR_BGR2GRAY)
            mse = float(np.mean((ga.astype(np.float32) - gb.astype(np.float32)) ** 2))
            psnr = 99.0 if mse == 0 else float(10 * np.log10(255 * 255 / mse))
            ssim = ssim_frame(ga, gb)
            per_frame.append(dict(frame=i, mse=round(mse, 3), psnr=round(psnr, 3), ssim=round(ssim, 4)))
            if i % 240 == 0 or i in (351, 477, 563, 607, 1004, 1770):
                heat = cv2.absdiff(ga, gb)
                heat = cv2.applyColorMap(heat, cv2.COLORMAP_TURBO)
                heat = cv2.resize(heat, (320, 180))
                cv2.putText(heat, f"f{i}", (8, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
                heat_tiles.append(heat)
        i += 1

    mses = [f["mse"] for f in per_frame]
    psnrs = [f["psnr"] for f in per_frame]
    ssims = [f["ssim"] for f in per_frame]
    def stats(v):
        return dict(mean=float(np.mean(v)), min=float(np.min(v)), max=float(np.max(v)), std=float(np.std(v)))

    scene_stats = {}
    for a, b, name in SCENES:
        sel = [f for f in per_frame if a <= f["frame"] < b]
        if sel:
            scene_stats[name] = dict(frames=len(sel),
                                     ssim=round(float(np.mean([f["ssim"] for f in sel])), 4),
                                     psnr=round(float(np.mean([f["psnr"] for f in sel])), 3),
                                     mse=round(float(np.mean([f["mse"] for f in sel])), 3))

    report = dict(
        reference=os.path.relpath(REF, ROOT),
        reconstruction=os.path.relpath(REC, ROOT),
        frames_evaluated=len(per_frame),
        ssim=stats(ssims), psnr=stats(psnrs), mse=stats(mses),
        scene_breakdown=scene_stats,
        per_frame=per_frame,
    )
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w") as fh:
        json.dump(report, fh, indent=1)

    if heat_tiles:
        cols = 4
        rows = (len(heat_tiles) + cols - 1) // cols
        sheet = np.zeros((rows * 180, cols * 320, 3), np.uint8)
        for j, t in enumerate(heat_tiles):
            r, c = divmod(j, cols)
            sheet[r * 180:(r + 1) * 180, c * 320:(c + 1) * 320] = t
        cv2.imwrite(args.heatmap, sheet)

    print(f"SSIM  mean={np.mean(ssims):.4f}  min={np.min(ssims):.4f}")
    print(f"PSNR  mean={np.mean(psnrs):.2f} dB")
    print(f"MSE   mean={np.mean(mses):.1f}")
    print(f"metrics -> {args.out}")
    print(f"heatmaps -> {args.heatmap}")

if __name__ == "__main__":
    main()

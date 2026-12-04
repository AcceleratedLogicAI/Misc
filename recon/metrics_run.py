"""metrics_run.py - PSNR/SSIM over the full video vs reference"""
import sys, os, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import compare as C

FINAL = "recon/out/final"
N = 1807

def main(every=5):
    rows = []
    t0 = time.time()
    for i in range(0, N, every):
        ref = C.load_ref(i)
        out = C.load_out(f"{FINAL}/f{i:05d}.png")
        if ref is None or out is None:
            print("missing", i, flush=True)
            continue
        p = C.psnr(ref, out)
        s = C.ssim(ref, out)
        rows.append((i, round(p, 2), round(float(s), 4)))
        if len(rows) % 40 == 0:
            print(f"...{i} psnr={p:.1f} ssim={s:.3f} t={time.time()-t0:.0f}s", flush=True)
    psnrs = [r[1] for r in rows]
    ssims = [r[2] for r in rows]
    summary = dict(
        frames_sampled=len(rows), every=every,
        psnr_mean=round(float(np.mean(psnrs)), 2),
        psnr_min=round(float(np.min(psnrs)), 2),
        psnr_max=round(float(np.max(psnrs)), 2),
        ssim_mean=round(float(np.mean(ssims)), 4),
        ssim_min=round(float(np.min(ssims)), 4),
        ssim_max=round(float(np.max(ssims)), 4),
        elapsed_s=round(time.time() - t0, 1),
    )
    out = dict(summary=summary, rows=rows)
    with open("recon/out/metrics.json", "w") as f:
        json.dump(out, f, indent=1)
    print(json.dumps(summary, indent=1))

if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 5)

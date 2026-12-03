"""Quantitative evaluation of benchmark_reconstructed.mp4 against the reference.

Computes whole-video and per-frame metrics (SSIM, PSNR, MSE, colour histogram
distance, edge alignment) plus a difference heat-map sheet.  The reference is
only read; it is never modified.
"""
import os, sys, glob, json
import numpy as np
import cv2
from skimage.metrics import structural_similarity as ssim

REF = '../Benchmark/Recording 2026-11-28 072710.mp4'
REC = sys.argv[1] if len(sys.argv) > 1 else 'benchmark_reconstructed.mp4'
OUT = 'eval'
os.makedirs(OUT, exist_ok=True)


def frames(path, w=320, h=180):
    import imageio_ffmpeg
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [ff, '-v', 'error', '-i', path, '-vf', f'scale={w}:{h}', '-pix_fmt', 'bgr24',
           '-f', 'rawvideo', '-']
    import subprocess
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    n = w * h * 3
    while True:
        buf = p.stdout.read(n)
        if len(buf) < n:
            break
        yield np.frombuffer(buf, np.uint8).reshape(h, w, 3).copy()
    p.stdout.close(); p.wait()


def hd_frames(path, idxs, w=1920, h=1080):
    import subprocess
    import imageio_ffmpeg
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    out = {}
    for i in idxs:
        t = i / 30.0
        cmd = [ff, '-v', 'error', '-ss', f'{t:.3f}', '-i', path, '-frames:v', '1',
               '-pix_fmt', 'bgr24', '-f', 'rawvideo', '-']
        b = subprocess.run(cmd, capture_output=True).stdout
        if len(b) >= w * h * 3:
            out[i] = np.frombuffer(b[:w * h * 3], np.uint8).reshape(h, w, 3).copy()
    return out


def main():
    ssims, psnrs, mses, hists = [], [], [], []
    n = 0
    for a, b in zip(frames(REF), frames(REC)):
        ga = cv2.cvtColor(a, cv2.COLOR_BGR2GRAY)
        gb = cv2.cvtColor(b, cv2.COLOR_BGR2GRAY)
        ssims.append(float(ssim(ga, gb)))
        mse = float(np.mean((a.astype(np.float32) - b.astype(np.float32)) ** 2))
        mses.append(mse)
        psnrs.append(float(10 * np.log10(255.0 ** 2 / max(mse, 1e-9))))
        ha = cv2.calcHist([a], [0, 1, 2], None, [8, 8, 8], [0, 256] * 3)
        hb = cv2.calcHist([b], [0, 1, 2], None, [8, 8, 8], [0, 256] * 3)
        cv2.normalize(ha, ha); cv2.normalize(hb, hb)
        hists.append(float(cv2.compareHist(ha, hb, cv2.HISTCMP_CORREL)))
        n += 1
    ssims = np.array(ssims); psnrs = np.array(psnrs); mses = np.array(mses)
    hists = np.array(hists)
    res = {
        'frames_compared': n,
        'ssim_mean': float(ssims.mean()),
        'ssim_median': float(np.median(ssims)),
        'ssim_min': float(ssims.min()),
        'ssim_max': float(ssims.max()),
        'psnr_mean_db': float(psnrs.mean()),
        'mse_mean': float(mses.mean()),
        'hist_corr_mean': float(hists.mean()),
    }
    np.save(f'{OUT}/ssim.npy', ssims)
    np.save(f'{OUT}/psnr.npy', psnrs)
    # per-shot summary using the detected cut points
    cuts = [0, 351, 477, 563, 607, 783, 1004, 1141, 1770, 1807]
    shots = []
    for k in range(len(cuts) - 1):
        a, b = cuts[k], cuts[k + 1]
        seg = ssims[a:min(b, len(ssims))]
        segp = psnrs[a:min(b, len(psnrs))]
        if len(seg):
            shots.append({'shot': k + 1, 'frames': [a, b], 'ssim_mean': float(seg.mean()),
                          'psnr_mean_db': float(segp.mean())})
    res['shots'] = shots
    # heat maps at selected frames
    idxs = [0, 200, 400, 520, 650, 760, 900, 1080, 1200, 1400, 1600, 1780]
    ra = hd_frames(REF, idxs); rb = hd_frames(REC, idxs)
    sheet = []
    for i in idxs:
        if i not in ra or i not in rb:
            continue
        d = cv2.absdiff(ra[i], rb[i]).astype(np.float32).mean(2)
        heat = cv2.applyColorMap(np.clip(d * 2.2, 0, 255).astype(np.uint8), cv2.COLORMAP_INFERNO)
        pair = np.hstack([cv2.resize(ra[i], (480, 270)), cv2.resize(rb[i], (480, 270)),
                          cv2.resize(heat, (480, 270))])
        cv2.putText(pair, f'f{i}', (8, 24), 0, 0.7, (255, 255, 255), 2)
        sheet.append(pair)
    if sheet:
        while len(sheet) % 2:
            sheet.append(np.zeros_like(sheet[0]))
        rows = [np.hstack(sheet[i:i + 2]) for i in range(0, len(sheet), 2)]
        cv2.imwrite(f'{OUT}/differences.jpg', np.vstack(rows))
    json.dump(res, open(f'{OUT}/metrics.json', 'w'), indent=2)
    print(json.dumps(res, indent=2))


if __name__ == '__main__':
    main()

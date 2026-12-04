"""compare.py - SSIM/PSNR metrics + diff heatmaps between render and reference"""
import numpy as np
import cv2
import os

REF_DIR = ".cache/benchmark/frames"


def load_ref(idx):
    return cv2.imread(os.path.join(REF_DIR, f"f{idx+1:05d}.jpg"), cv2.IMREAD_COLOR)


def load_out(path):
    return cv2.imread(path, cv2.IMREAD_COLOR)


def psnr(a, b):
    a = a.astype(np.float64); b = b.astype(np.float64)
    mse = np.mean((a - b) ** 2)
    if mse < 1e-10:
        return 99.0
    return 10.0 * np.log10(255.0 ** 2 / mse)


def _gauss_window(size=11, sigma=1.5):
    x = np.arange(size) - size // 2
    g = np.exp(-(x ** 2) / (2 * sigma ** 2))
    g /= g.sum()
    return g


def ssim(a, b, size=11, sigma=1.5):
    """mean SSIM over channels (grayscale approx on luma + color)"""
    a = a.astype(np.float64)
    b = b.astype(np.float64)
    if a.ndim == 3:
        # luma
        al = a[:, :, 2] * 0.299 + a[:, :, 1] * 0.587 + a[:, :, 0] * 0.114
        bl = b[:, :, 2] * 0.299 + b[:, :, 1] * 0.587 + b[:, :, 0] * 0.114
        s_l = _ssim_map(al, bl, size, sigma)
        # color channels crude
        s_c = []
        for c in range(3):
            s_c.append(_ssim_map(a[:, :, c], b[:, :, c], size, sigma))
        return float(np.mean([s_l] + s_c))
    return float(_ssim_map(a, b, size, sigma).mean())


def _ssim_map(a, b, size, sigma):
    g = _gauss_window(size, sigma)
    def filt(img):
        # separable via cv2
        return cv2.filter2D(cv2.filter2D(img, -1, g[:, None]), -1, g[None, :])
    mu_a = filt(a); mu_b = filt(b)
    mu_a2 = mu_a ** 2; mu_b2 = mu_b ** 2; mu_ab = mu_a * mu_b
    sa2 = filt(a * a) - mu_a2
    sb2 = filt(b * b) - mu_b2
    sab = filt(a * b) - mu_ab
    C1 = (0.01 * 255) ** 2
    C2 = (0.03 * 255) ** 2
    s = ((2 * mu_ab + C1) * (2 * sab + C2)) / ((mu_a2 + mu_b2 + C1) * (sa2 + sb2 + C2))
    return s


def compare_pair(ref, out, heatmap_path=None):
    if ref.shape != out.shape:
        out = cv2.resize(out, (ref.shape[1], ref.shape[0]))
    p = psnr(ref, out)
    s = ssim(ref, out)
    if heatmap_path:
        d = np.mean(np.abs(ref.astype(np.int16) - out.astype(np.int16)), axis=2)
        hm = cv2.applyColorMap(np.clip(d * 3, 0, 255).astype(np.uint8), cv2.COLORMAP_JET)
        cv2.imwrite(heatmap_path, hm)
    return p, s


def compare_seq(out_paths, start_idx, out_dir=None, every=1):
    """out_paths[i] corresponds to ref frame start_idx+i"""
    rows = []
    for i, op in enumerate(out_paths):
        idx = start_idx + i
        if i % every:
            continue
        ref = load_ref(idx)
        out = load_out(op)
        if ref is None or out is None:
            continue
        p, s = compare_pair(ref, out,
                            os.path.join(out_dir, f"hm_{idx:05d}.png") if out_dir else None)
        rows.append((idx, p, s))
    return rows


if __name__ == "__main__":
    import sys
    a, b = sys.argv[1], sys.argv[2]
    ref = load_ref(int(sys.argv[3])) if len(sys.argv) > 3 else load_out(a)
    out = load_out(b)
    print("PSNR %.2f SSIM %.4f" % compare_pair(ref, out))

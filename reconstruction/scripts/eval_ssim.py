import os, sys, glob
import numpy as np
import cv2
REF = sys.argv[1] if len(sys.argv) > 1 else None
FRAMES = '/home/user/Misc/reconstruction/output/frames'
# sample every 15th frame (2 fps) to keep eval fast
files = sorted(glob.glob(os.path.join(FRAMES, 'f_*.png')))[::15]
cap = cv2.VideoCapture(REF)
assert cap.isOpened(), REF
total_n, total_s, total_p = 0, 0.0, 0.0
n = 0
def psnr(a, b):
    mse = np.mean((a.astype(np.float64) - b.astype(np.float64)) ** 2)
    return 99.0 if mse <= 1e-10 else 20 * np.log10(255.0 / np.sqrt(mse))
for f in files:
    idx = int(os.path.basename(f)[2:6])
    cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
    ok, ref = cap.read()
    if not ok:
        print('ref frame missing', idx); continue
    rec = cv2.imread(f)
    ref = cv2.resize(ref, (rec.shape[1], rec.shape[0]))
    recg, refg = cv2.cvtColor(rec, cv2.COLOR_BGR2GRAY), cv2.cvtColor(ref, cv2.COLOR_BGR2GRAY)
    ssim_val = cv2.quality.QualitySSIM_compute(refg, recg)[0] if hasattr(cv2, 'quality') else None
    if ssim_val is None:
        # manual SSIM via gaussian filter
        from scipy.ndimage import gaussian_filter
        R, V = refg.astype(np.float64), recg.astype(np.float64)
        C1, C2 = (0.01*255)**2, (0.03*255)**2
        muR, muV = gaussian_filter(R, 1.5), gaussian_filter(V, 1.5)
        sR, sV = gaussian_filter(R*R, 1.5) - muR**2, gaussian_filter(V*V, 1.5) - muV**2
        sRV = gaussian_filter(R*V, 1.5) - muR*muV
        ssim_map = ((2*muR*muV + C1) * (2*sRV + C2)) / ((muR**2 + muV**2 + C1) * (sR + sV + C2))
        ssim_val = float(ssim_map.mean())
    total_s += ssim_val; total_p += psnr(ref, rec); n += 1
    if n % 10 == 0: print(n, 'frames done')
print(f'RESULT frames={n} SSIM={total_s/n:.4f} PSNR={total_p/n:.2f}dB')

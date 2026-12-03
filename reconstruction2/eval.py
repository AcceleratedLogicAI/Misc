import numpy as np, cv2, json, sys, time
from skimage.metrics import structural_similarity as ssim
CAP_R = cv2.VideoCapture('/home/user/Misc/Benchmark/Recording 2026-11-28 072710.mp4')
CAP_C = cv2.VideoCapture('/home/user/Misc/reconstruction2/out/benchmark_reconstructed.mp4')
N = 1807; FPS = 30.0
rows = []
for f in range(0, N, 6):
    CAP_R.set(cv2.CAP_PROP_POS_FRAMES, f); ok1, r = CAP_R.read()
    CAP_C.set(cv2.CAP_PROP_POS_FRAMES, f); ok2, c = CAP_C.read()
    if not (ok1 and ok2): break
    r = cv2.cvtColor(r, cv2.COLOR_BGR2RGB).astype(np.float32)/255
    c = cv2.cvtColor(c, cv2.COLOR_BGR2RGB).astype(np.float32)/255
    if r.shape != c.shape:
        c = cv2.resize(c, (r.shape[1], r.shape[0]), interpolation=cv2.INTER_AREA)
    mse = float(((r-c)**2).mean())
    psnr = float(10*np.log10(1.0/max(mse, 1e-12)))
    ss = float(ssim(r, c, channel_axis=2, data_range=1.0))
    rows.append((f, mse, psnr, ss))
    if f % 120 == 0: print(f'{f} mse={mse:.4f} psnr={psnr:.2f} ssim={ss:.4f}', flush=True)
a = np.array([r[1:] for r in rows])
print('MEAN mse=%.4f psnr=%.2f ssim=%.4f  n=%d' % (a[:,0].mean(), a[:,1].mean(), a[:,2].mean(), len(a)))
json.dump({'per_frame': [[int(f), round(m,5), round(p,3), round(s,4)] for f,m,p,s in rows],
           'mean_mse': float(a[:,0].mean()), 'mean_psnr': float(a[:,1].mean()), 'mean_ssim': float(a[:,2].mean())},
          open('/home/user/Misc/reconstruction2/out/eval_metrics.json','w'), indent=1)

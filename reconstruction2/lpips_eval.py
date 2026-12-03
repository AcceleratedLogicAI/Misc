import torch, lpips, numpy as np, cv2, json, sys
loss = lpips.LPIPS(net='alex', verbose=False)
CAP_R = cv2.VideoCapture('/home/user/Misc/Benchmark/Recording 2026-11-28 072710.mp4')
CAP_C = cv2.VideoCapture('/home/user/Misc/reconstruction2/out/benchmark_reconstructed.mp4')
vals = []
with torch.no_grad():
    for f in range(0, 1807, 15):
        CAP_R.set(cv2.CAP_PROP_POS_FRAMES, f); ok1, r = CAP_R.read()
        CAP_C.set(cv2.CAP_PROP_POS_FRAMES, f); ok2, c = CAP_C.read()
        if not (ok1 and ok2): break
        r = cv2.resize(cv2.cvtColor(r, cv2.COLOR_BGR2RGB), (480, 270), interpolation=cv2.INTER_AREA)
        c = cv2.resize(cv2.cvtColor(c, cv2.COLOR_BGR2RGB), (480, 270), interpolation=cv2.INTER_AREA)
        def tens(x): return torch.from_numpy(x.astype(np.float32)/127.5 - 1.0).permute(2,0,1)[None]
        d = loss(tens(r), tens(c)).item()
        vals.append([f, d]); print(f, round(d,4), flush=True)
a = np.array([v[1] for v in vals])
print('LPIPS mean=%.4f min=%.4f max=%.4f n=%d' % (a.mean(), a.min(), a.max(), len(a)))
json.dump({'per_frame': vals, 'mean': float(a.mean())}, open('/home/user/Misc/reconstruction2/out/eval_lpips.json','w'), indent=1)

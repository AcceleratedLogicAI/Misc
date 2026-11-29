import sys, time, importlib, numpy as np, cv2, av
sys.path.insert(0, '.')
mod = importlib.import_module('shots.' + sys.argv[1])
frames = [int(x) for x in sys.argv[2:]]
s = mod.Shot(); t0 = time.time(); s.prepare(); print('build', time.time() - t0)
small = np.load('/home/user/Misc/.cache/small.npy', mmap_mode='r')
for fi in frames:
    t0 = time.time(); img = s.render_frame(fi); print('frame', fi, time.time() - t0)
    ref = cv2.imread(f'/home/user/Misc/.cache/full/{fi:04d}.png')
    out = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
    if ref is None:
        ref = cv2.resize(cv2.cvtColor(np.ascontiguousarray(small[fi]), cv2.COLOR_RGB2BGR), (1920, 1080))
    both = np.vstack([cv2.resize(ref, (960, 540)), cv2.resize(out, (960, 540))])
    cv2.imwrite(f'/home/user/Misc/.cache/cmp_{sys.argv[1]}_{fi}_{int(time.time())%100000}.jpg', both)

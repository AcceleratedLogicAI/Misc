import sys, time, importlib, numpy as np, cv2
sys.path.insert(0, '.')
modname, cls = sys.argv[1].split(':')
mod = importlib.import_module('shots.' + modname)
frames = [int(x) for x in sys.argv[2:]]
s = getattr(mod, cls)(); t0 = time.time(); s.prepare(); print('build', time.time() - t0)
small = np.load('/home/user/Misc/.cache/small.npy', mmap_mode='r')
tag = int(time.time()) % 100000
for fi in frames:
    t0 = time.time(); img = s.render_frame(fi); print('frame', fi, time.time() - t0)
    ref = cv2.imread(f'/home/user/Misc/.cache/full/{fi:04d}.png')
    if ref is None:
        ref = cv2.resize(cv2.cvtColor(np.ascontiguousarray(small[fi]), cv2.COLOR_RGB2BGR), (1920, 1080))
    both = np.vstack([cv2.resize(ref, (960, 540)), cv2.resize(cv2.cvtColor(img, cv2.COLOR_RGB2BGR), (960, 540))])
    cv2.imwrite(f'/home/user/Misc/.cache/cmp_{cls}_{fi}_{tag}.jpg', both)

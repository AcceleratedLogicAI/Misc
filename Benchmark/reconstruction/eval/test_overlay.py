"""Visual check of the overlay layer: reference frame (top) vs overlay over a neutral background (bottom)."""
import sys, time, numpy as np, cv2
sys.path.insert(0, '.')
from overlay import timeline as TL
tag = int(time.time()) % 100000
for fi in [int(x) for x in sys.argv[1:]]:
    ref = cv2.cvtColor(cv2.imread(f'/home/user/Misc/.cache/full/{fi:04d}.png'), cv2.COLOR_BGR2RGB)
    base = cv2.GaussianBlur(ref, (0, 0), 25)  # analysis only: neutral backdrop for alignment check
    t0 = time.time(); out = TL.compose(fi, base); print(fi, round(time.time() - t0, 2))
    both = np.vstack([ref, out])
    cv2.imwrite(f'/home/user/Misc/.cache/ov_{fi}_{tag}.jpg', cv2.cvtColor(cv2.resize(both, (960, 1080)), cv2.COLOR_RGB2BGR))

import sys
sys.path.insert(0, '.')
import numpy as np, cv2
from PIL import Image
from overlay import youtube as Y
def soft(m): return cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.2)
def ref(fi, y0, y1):
    a = np.asarray(Image.open(f'/home/user/Misc/.cache/full/{fi:04d}.png')).astype(np.float32)
    m = np.clip((a.min(axis=2) - 150) / 100, 0, 1); m[:y0] = 0; m[y1:] = 0; m[:, :400] = 0; m[:, 1300:] = 0
    return soft(m)
def cand(lines, bottom, y0, y1):
    arr = Y.caption_layer(None, lines, 1.0, bottom).astype(np.float32)
    m = np.clip((arr[..., 0] - 150) / 100, 0, 1) * (arr[..., 3] / 255); m[:y0] = 0; m[y1:] = 0
    return soft(m)
def score(a, b):
    return (a * b).sum() / np.sqrt((a * a).sum() * (b * b).sum() + 1e-9)
cases = [(1400, ['only one life, 3 years of preparation', 'was about to be put to the test.'], 920, 1080, 1052),
         (0, ['For years, people have joined Minecraft', 'servers claiming to be the deadliest'], 850, 1010, 981)]
R = [ref(c[0], c[2], c[3]) for c in cases]
best = None
for size in [47, 48, 49]:
  for lh in [57, 58, 59]:
    for left in range(400, 412, 2):
      for asc in [3, 5, 7]:
        Y.CAP.update(size=size, line_h=lh, left=left, asc=asc)
        tot = 0; bs = []
        for (fi, lines, y0, y1, b0), r in zip(cases, R):
            bb = max((score(r, cand(lines, b, y0, y1)), b) for b in range(b0 - 4, b0 + 5))
            tot += bb[0]; bs.append(bb)
        if best is None or tot > best[0]:
            best = (tot, size, lh, left, asc, bs); print(best, flush=True)

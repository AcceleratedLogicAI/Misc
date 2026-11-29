"""Fit caption font size / layout by maximising IoU of the white text mask with reference frames.
(Analysis only: reference pixels are used to score candidate parameters, never copied.)"""
import sys, itertools
sys.path.insert(0, '.')
import numpy as np
from PIL import Image
from overlay import youtube as Y

def ref_mask(fi, y0, y1):
    a = np.asarray(Image.open(f'/home/user/Misc/.cache/full/{fi:04d}.png')).astype(int)
    m = (a.min(axis=2) > 200)
    m[:y0] = False; m[y1:] = False; m[:, :400] = False; m[:, 1300:] = False
    return m

def cand_mask(lines, bottom, y0, y1):
    arr = Y.caption_layer(None, lines, 1.0, bottom)
    m = (arr[..., 3] > 0) & (arr[..., 0] > 128)
    m[:y0] = False; m[y1:] = False
    return m

def iou(a, b):
    return (a & b).sum() / max((a | b).sum(), 1)

cases = [(1400, ['only one life, 3 years of preparation', 'was about to be put to the test.'], 'bottom_hidden', 920, 1080),
         (0, ['For years, people have joined Minecraft', 'servers claiming to be the deadliest'], 'bottom_shown', 850, 1010)]
best = None
for size in [41, 42, 43, 44]:
    for lh in [57, 58, 59]:
        Y.CAP['size'] = size; Y.CAP['line_h'] = lh
        for asc in [6, 8, 10]:
            Y.CAP['asc'] = asc
            for left in [404, 407, 410]:
                Y.CAP['left'] = left
                tot = 0
                res = {}
                for fi, lines, key, y0, y1 in cases:
                    R = ref_mask(fi, y0, y1)
                    bb = None
                    for bottom in range(Y.CAP[key] - 12, Y.CAP[key] + 13, 3):
                        v = iou(R, cand_mask(lines, bottom, y0, y1))
                        if bb is None or v > bb[0]: bb = (v, bottom)
                    tot += bb[0]; res[key] = bb
                if best is None or tot > best[0]:
                    best = (tot, size, lh, asc, left, res); print(best, flush=True)
print('BEST', best)

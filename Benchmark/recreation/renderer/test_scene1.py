import math, time, sys
import numpy as np
from PIL import Image
import voxelcore as vc
import props

def save(img, path, exposure=1.0):
    a = np.clip(img, 0, 1)
    a = (a ** (1/2.2) * 255).astype(np.uint8)
    # cheap 2x2 box downsample for AA
    Image.fromarray(a).save(path)

sc = vc.Scene(step=2.5)
sc.sky = (0.42, 0.62, 0.92)
sc.fog = (0.62, 0.74, 0.86)
sc.fogd = 150.0
sc.sun = (1.35, 1.28, 1.12)
sc.set_sun((0.45, 0.72, 0.42))
sc.amb = 0.72
props.build_town(sc, (0, 0, 0))
props.build_character(sc, 'checkers', (2.2, 1.3, 3.5), 0.35, scale=1.6)
props.build_character(sc, 'scarlet', (-2.4, 1.3, 3.0), -0.4, scale=1.6)
props.build_character(sc, 'demon_king', (-5.0, 1.3, 0.0), 0.9, scale=1.7, cape=props.P['red'])
t0 = time.time()
sc.build()
print("build %.2fs boxes=%d ncell=%d edges=%d glob=%d" % (time.time()-t0, len(sc.boxes), sc.ncell, len(sc.ebox),
      int((sc.gnxt > -1).sum())))

W, H = int(sys.argv[1]) if len(sys.argv) > 1 else 480, 270
eye = (0.0, 3.2, 14.0)
tgt = (0.0, 2.6, 0.0)
t0 = time.time()
img = sc.render(eye, tgt, W, H, fov_deg=55, want_depth=True)
print("render %.2fs" % (time.time()-t0))
save(img, "/tmp/scene1.png")

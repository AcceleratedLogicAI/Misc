import math, time, sys
import numpy as np
from PIL import Image
import voxelcore as vc
import props

def save(img, path):
    a = np.clip(img,0,1)
    a = (a**(1/2.2)*255).astype(np.uint8)
    Image.fromarray(a).save(path)

def make_town():
    sc = vc.Scene(step=2.5)
    sc.sky = (0.42, 0.62, 0.92); sc.fog = (0.62, 0.74, 0.86); sc.fogd = 150.0
    sc.sun = (1.35, 1.28, 1.12); sc.set_sun((0.45, 0.72, 0.42)); sc.amb = 0.72
    props.build_town(sc, (0, 0, 0))
    return sc

sc = make_town()
pairs = [('checkers', 1.0), ('scarlet', -0.6), ('demon_king', 0.4), ('purple_mage', 2.2), ('herobrine', -1.2)]
pos = [(2.0,3.6),(-2.2,3.0),(-5.2,0.2),(4.6,0.6),(0.2,5.6)]
for (p, yaw), (px, pz) in zip(pairs, pos):
    props.build_character(sc, p, (px, 0.2, pz), yaw, scale=1.0)
sc.build()
t0=time.time()
img = sc.render((0.0, 3.0, 13.0), (0.0, 2.4, 0.0), 960, 540, fov_deg=58)
print("render %.2fs"%(time.time()-t0))
save(img, "/tmp/t2.png")

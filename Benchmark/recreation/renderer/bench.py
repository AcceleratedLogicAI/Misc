import numpy as np, time
from PIL import Image
import voxelcore as vc

sc = vc.Scene(step=4.0)
# ground
sc.add((-40, -2, -40), (40, 0, 40), (0.32, 0.55, 0.18), tex=vc.TX_GRASS_TOP, pitch=1.0)
# some structures
import random
random.seed(3)
for i in range(40):
    x = random.uniform(-30, 30); z = random.uniform(-30, 30)
    h = random.uniform(3, 12)
    sc.add((x, 0, z), (x+4, h, z+4), (0.62, 0.58, 0.52), tex=vc.TX_COBBLE if i%2 else vc.TX_PLANKS, bevel=0.15)
# trees
for i in range(10):
    x = random.uniform(-25, 25); z = random.uniform(-25, 25)
    sc.add((x, 0, z), (x+1.2, 8, z+1.2), (0.30, 0.22, 0.14), tex=vc.TX_LOG)
    sc.add((x-3, 7, z-3), (x+4.2, 13, z+4.2), (0.16, 0.42, 0.12), tex=vc.TX_LEAVES, bevel=0.0)
t0=time.time()
sc.build()
print("build", round(time.time()-t0,2), "boxes", len(sc.boxes), "ncell", sc.ncell)
for W,H in [(320,180),(640,360),(960,540)]:
    t0=time.time()
    img = sc.render((0, 6, 45), (0, 6, 0), W, H, fov_deg=60)
    dt = time.time()-t0
    print(f"{W}x{H}: {dt:.2f}s  ({W*H/dt/1000:.0f} kpx/s)")
    Image.fromarray((np.clip(img,0,1)**(1/2.2)*255).astype(np.uint8)).save(f"/tmp/bench_{W}.png")

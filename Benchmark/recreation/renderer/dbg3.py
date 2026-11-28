import numpy as np, importlib.util, faulthandler, sys
import os
os.environ["NUMBA_BOUNDSCHECK"]="1"
faulthandler.enable()
spec=importlib.util.spec_from_file_location("vc","voxelcore.py")
vc=importlib.util.module_from_spec(spec); spec.loader.exec_module(vc)
import random
sc = vc.Scene(step=4.0)
sc.add((-40, -2, -40), (40, 0, 40), (0.32, 0.55, 0.18), tex=vc.TX_GRASS_TOP, pitch=1.0)
random.seed(3)
for i in range(40):
    x = random.uniform(-30, 30); z = random.uniform(-30, 30); h = random.uniform(3, 12)
    sc.add((x, 0, z), (x+4, h, z+4), (0.62, 0.58, 0.52), tex=vc.TX_COBBLE if i%2 else vc.TX_PLANKS, bevel=0.15)
sc.build(); print("built1", flush=True)
out=np.zeros((8,8,3))
sc.render((0,6,45),(0,6,0),8,8,out=out); print("r1 ok", flush=True)
for i in range(10):
    x = random.uniform(-25, 25); z = random.uniform(-25, 25)
    sc.add((x, 0, z), (x+1.2, 8, z+1.2), (0.30, 0.22, 0.14), tex=vc.TX_LOG)
    sc.add((x-3, 7, z-3), (x+4.2, 13, z+4.2), (0.16, 0.42, 0.12), tex=vc.TX_LEAVES, bevel=0.0)
sc.build(); print("built2", flush=True)
sc.render((0,6,45),(0,6,0),8,8,out=out); print("r2 ok", flush=True)
for W,H in [(320,180),(640,360),(960,540)]:
    sc.render((0,6,45),(0,6,0),W,H); print("r",W,"ok", flush=True)

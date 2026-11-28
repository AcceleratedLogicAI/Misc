import math, time, sys
import numpy as np
import voxelcore as vc
import props

sc = vc.Scene(step=2.5)
sc.sky = (0.42, 0.62, 0.92); sc.fog = (0.62, 0.74, 0.86); sc.fogd = 150.0
sc.sun = (1.35, 1.28, 1.12); sc.set_sun((0.45, 0.72, 0.42)); sc.amb = 0.72
props.build_town(sc, (0, 0, 0))
print("after town", len(sc.boxes), flush=True)
props.build_character(sc, 'checkers', (2.2, 1.3, 3.5), 0.35, scale=1.6)
print("after char1", len(sc.boxes), flush=True)
props.build_character(sc, 'scarlet', (-2.4, 1.3, 3.0), -0.4, scale=1.6)
print("after char2", len(sc.boxes), flush=True)
props.build_character(sc, 'demon_king', (-5.0, 1.3, 0.0), 0.9, scale=1.7, cape=props.P['red'])
print("after char3", len(sc.boxes), flush=True)
sc.build()
print("edges", len(sc.ebox), "globals", int((sc.gnxt>-1).sum()), flush=True)
for W,H in [(160,90),(480,270)]:
    for i in range(2):
        t0=time.time(); sc.render((0,3.2,14),(0,2.6,0),W,H); print(W,H,"%.2fs"%(time.time()-t0), flush=True)

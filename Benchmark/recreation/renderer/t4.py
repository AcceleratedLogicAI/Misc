import numpy as np
import voxelcore as vc
sc = vc.Scene(step=2.0)
sc.add((-20,-1,-20),(20,0,20),(0.45,0.65,0.25),tex=vc.TX_GRASS_TOP)
sc.add((-2,0,-2),(2,3,2),(0.8,0.3,0.3),tex=vc.TX_SOLID,bevel=0.1)
sc.build()
sun = vc.norm((0.5,0.8,0.35))
print("sun", sun)
# ground point in the shadow region (opposite the sun horizontally)
p = (-3.0, 0.001, -2.1)
head, ebox, enext = sc.head, sc.ebox, sc.enext
for pt in [(-3.0,0.001,-2.1), (-3.5,0.001,-2.5), (6,0.001,6), (-6,0.001,4)]:
    v = vc._shadow(pt[0],pt[1],pt[2], 0.0,1.0,0.0, sun[0],sun[1],sun[2],
                   head, ebox, enext, np.ascontiguousarray(sc.boxes_arr.reshape(-1)), sc.ghead, sc.gnxt,
                   sc.ncell, sc.cmin[0], sc.cmin[1], sc.cmin[2], sc.step, 140.0)
    print(pt, "shadow vis", v)

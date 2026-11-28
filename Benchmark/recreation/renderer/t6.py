import numpy as np, math
import voxelcore as vc
sc = vc.Scene(step=2.0)
sc.sky=(0.42,0.62,0.95); sc.fog=(0.62,0.74,0.9); sc.fogd=300
sc.sun=(1.45,1.35,1.15); sc.set_sun((0.55,0.7,0.45)); sc.amb=0.45
sc.gnd=(0.30,0.28,0.24)
sc.add((-30,-1,-30),(30,0,30),(0.30,0.52,0.16),tex=vc.TX_GRASS_TOP)
sc.add((-2,0,-2),(2,3.2,2),(0.72,0.30,0.26),tex=vc.TX_SOLID,bevel=0.06)
sc.build()
boxes = np.ascontiguousarray(sc.boxes_arr.reshape(-1))
eye = np.array([-9.,9.,16.]); tgt=np.array([0.,0.2,0.])
W,H=720,405; fov=50.
_, f, r, u = vc.look_at(eye, tgt)
fpx = (W*0.5)/math.tan(math.radians(fov)*0.5)
for (xx,yy) in [(430,300),(500,320),(350,330)]:
    ndc_x = ((xx+0.5)-W*0.5)/fpx; ndc_y = -((yy+0.5)-H*0.5)/fpx
    d = f + r*ndc_x + u*ndc_y; d/=np.linalg.norm(d)
    best = np.empty(3); best[0]=1e30; best[1]=-1; best[2]=0
    vc._trace(eye[0],eye[1],eye[2], d[0],d[1],d[2], boxes, sc.head, sc.ebox, sc.enext, sc.ghead, sc.gnxt, sc.ncell, sc.cmin[0],sc.cmin[1],sc.cmin[2], sc.step, best)
    t=best[0]; px,py,pz = eye + d*t
    ax=int(best[2]); n=[0.,0.,0.]; n[ax]= 1.0 if d[ax]<=0 else -1.0
    sun=sc.sun_dir
    sh = vc._shadow(px+n[0]*0.003, py+n[1]*0.003, pz+n[2]*0.003, n[0],n[1],n[2], sun[0],sun[1],sun[2],
                   sc.head, sc.ebox, sc.enext, boxes, sc.ghead, sc.gnxt, sc.ncell, sc.cmin[0],sc.cmin[1],sc.cmin[2], sc.step, 140.0)
    print((xx,yy), "hit box", int(best[1]), "axis", ax, "P", np.round([px,py,pz],2), "normal", n, "sh", round(float(sh),3))

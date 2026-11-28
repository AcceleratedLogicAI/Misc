import numpy as np, math
from PIL import Image
import voxelcore as vc
sc = vc.Scene(step=2.0)
sc.sun=(1.02,0.94,0.78); sc.set_sun((0.42,0.84,0.36)); sc.amb=0.17
sc.sky=(0.30,0.50,0.86); sc.fog=(0.56,0.70,0.90); sc.fogd=230
sc.gnd=(0.10,0.12,0.08)
sc.add((-30,-1,-30),(30,0,30),(0.30,0.56,0.16),tex=vc.TX_GRASS_TOP,pitch=1.0)
sc.build()
W,H=200,120
img = sc.render((0,3,10),(0,1,0),W,H,fov_deg=60)
g=np.clip(img,0,1)**(1/2.2)
print("grass patch:", (g[100,100]*255).astype(int))
print("grass near:", (g[115,100]*255).astype(int))
print("raw linear:", img[100,100])
# what does the shading math predict for a north-facing ground pixel?
sun=sc.sun_dir
ndl=0*sun[0]+1*sun[1]+0*sun[2]
dv=max(0,ndl*0.5+0.5); dv2=dv*dv
albedo = np.array([0.30,0.56,0.16])**2.2
tex = 0.82+0.26*0.5+0.10*0.5
hemi=1.0
amb_r = sc.gnd[0] + (sc.sky[0]-sc.gnd[0])*hemi
lin = albedo*tex*(np.array(sc.sun)*dv2 + np.array([amb_r, sc.gnd[1]+(sc.sky[1]-sc.gnd[1]), sc.gnd[2]+(sc.sky[2]-sc.gnd[2])])*sc.amb)
print("predicted linear", lin, "-> display", (lin**(1/2.2)*255).astype(int))

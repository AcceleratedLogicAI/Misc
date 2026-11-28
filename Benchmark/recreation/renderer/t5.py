import numpy as np
from PIL import Image
import voxelcore as vc
sc = vc.Scene(step=2.0)
sc.sky=(0.42,0.62,0.95); sc.fog=(0.62,0.74,0.9); sc.fogd=300
sc.sun=(1.45,1.35,1.15); sc.set_sun((0.55,0.7,0.45)); sc.amb=0.45
sc.gnd=(0.30,0.28,0.24)
sc.add((-30,-1,-30),(30,0,30),(0.30,0.52,0.16),tex=vc.TX_GRASS_TOP)
sc.add((-2,0,-2),(2,3.2,2),(0.72,0.30,0.26),tex=vc.TX_SOLID,bevel=0.06)
sc.build()
img = sc.render((-9,9,16),(0,0.2,0),720,405,fov_deg=50)
Image.fromarray((np.clip(img,0,1)**(1/2.2)*255).astype(np.uint8)).save('/tmp/t5.png')
g = (np.clip(img,0,1)**(1/2.2))
print("ground lit sample", g[320, 500]*255, "shadow sample", g[300,430]*255)

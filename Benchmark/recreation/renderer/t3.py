import numpy as np, time
from PIL import Image
import voxelcore as vc
sc = vc.Scene(step=2.0)
sc.sky=(0.4,0.6,0.9); sc.fog=(0.6,0.7,0.85); sc.fogd=200
sc.sun=(1.3,1.25,1.1); sc.set_sun((0.5,0.8,0.35)); sc.amb=0.5
sc.add((-20,-1,-20),(20,0,20),(0.45,0.65,0.25),tex=vc.TX_GRASS_TOP)
sc.add((-2,0,-2),(2,3,2),(0.8,0.3,0.3),tex=vc.TX_SOLID,bevel=0.1)
sc.add((5,0,3),(7,1.2,5),(0.3,0.3,0.8),tex=vc.TX_SOLID)
sc.build()
img = sc.render((-8,6,12),(0,0.5,0),480,270,fov_deg=55)
Image.fromarray((np.clip(img,0,1)**(1/2.2)*255).astype(np.uint8)).save('/tmp/t3.png')
print('ok')

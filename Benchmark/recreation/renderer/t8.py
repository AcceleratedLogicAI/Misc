import numpy as np
from PIL import Image
import voxelcore as vc
sc = vc.Scene(step=2.0)
sc.sun=(0.95,0.88,0.74); sc.set_sun((0.55,0.72,0.42)); sc.amb=0.13
sc.sky=(0.30,0.46,0.72); sc.fog=(0.5,0.62,0.8); sc.fogd=250
sc.gnd=(0.13,0.11,0.09)
sc.add((-30,-1,-30),(30,0,30),(0.42,0.44,0.40),tex=vc.TX_TILE,pitch=0.5)
sc.add((-2,0,-2),(2,3.2,2),(0.72,0.30,0.26),tex=vc.TX_SOLID,bevel=0.06)
sc.build()
img = sc.render((-7,5,14),(0,0.5,0),720,405,fov_deg=52)
Image.fromarray((np.clip(img,0,1)**(1/2.2)*255).astype(np.uint8)).save('/tmp/t8.png')
print('lit', (np.clip(img,0,1)**(1/2.2))[380,520]*255, 'shadow', (np.clip(img,0,1)**(1/2.2))[330,300]*255)

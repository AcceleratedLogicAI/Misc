import math, numpy as np
from PIL import Image
import voxelcore as vc, props, overlay as ov

def make(phase, filename):
    sc = vc.Scene(step=2.0)
    sc.sky=(0.30,0.50,0.88); sc.fog=(0.56,0.70,0.90); sc.fogd=260
    sc.sun=(1.00,0.94,0.78); sc.set_sun((0.40,0.82,0.42)); sc.amb=0.18
    sc.gnd=(0.10,0.11,0.08)
    sc.add((-30,-1,-30),(30,0,30),(0.30,0.56,0.16),tex=vc.TX_GRASS_TOP,pitch=0.8)
    props.build_character(sc, 'scarlet', (0,0,0), 0.25, scale=1.0, anim=dict(phase=phase, swing=0.7))
    sc.build()
    img = sc.render((0.9, 1.6, 4.2), (0, 1.0, 0), 320, 480, fov_deg=40)
    Image.fromarray(ov.to_display(img)).save(filename)

for i, ph in enumerate([0.0, 0.6, 1.2, 1.8, 2.4, 3.0]):
    make(ph, '/tmp/walk%d.png' % i)
print('done')

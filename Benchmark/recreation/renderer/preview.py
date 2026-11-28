"""render one still from a shot to inspect"""
import sys, math, time
import numpy as np
from PIL import Image
import voxelcore as vc
import overlay as ov
import shots

name = sys.argv[1]; tt = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0
W = int(sys.argv[3]) if len(sys.argv) > 3 else 960
H = int(W * 9 / 16)
t0 = time.time()
fn = {'glade': shots.shot_glade, 'arena': shots.shot_arena, 'alley': shots.shot_alley,
      'corridor': shots.shot_corridor, 'close': shots.shot_close, 'map': shots.shot_map,
      'castle': shots.shot_castle, 'podium': shots.shot_podium,
      'gp1': shots.shot_gameplay_1, 'gp2': shots.shot_gameplay_2,
      'gp3': shots.shot_gameplay_3, 'gp4': shots.shot_gameplay_4}[name]
sc, cam = fn(tt)
print("build %.1fs boxes=%d edges=%d" % (time.time()-t0, len(sc.boxes), len(sc.ebox)), flush=True)
t0 = time.time()
img = sc.render(cam['eye'], cam['target'], W, H, fov_deg=cam['fov'], want_depth=True)
print("render %.1fs" % (time.time()-t0), flush=True)
pil = Image.fromarray(ov.to_display(img))
if name == 'map':
    ctx = dict(scene=sc, cam=cam)
    pil = shots.map_overlay(tt, pil, W, H, ctx)
pil.save('/tmp/prev_%s.png' % name)
print("saved")

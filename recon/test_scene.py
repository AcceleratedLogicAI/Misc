import numpy as np, subprocess, sys, time
import mc

A = mc.Atlas()
S = mc.Scene(A, 640, 360, 2)
S.sky['top'] = (0.35, 0.62, 0.92)
S.sky['bot'] = (0.72, 0.86, 0.97)
S.begin(px=0, py=1.7, pz=10, yaw=0, pitch=-6, fov=70)
mc.ground(S, -18, 18, -8, 26, 'grass_top', 'dirt')
mc.ground_far(S, -120, 120, 24, 160, 'grass_top', extra=0.95)
mc.clouds(S, y=40, count=10, spread=100, seed=3)
mc.tree(S, -4, 0, height=6, kind='oak')
mc.tree(S, 5, 2, height=5, kind='spruce')
mc.character(S, 'clown', (0, 0, 0), yaw=180, scale=1.05,
             pose=dict(arm_l=0.2, arm_r=-0.3, leg_l=0.3, leg_r=-0.3))
mc.character(S, 'enderman', (-2.2, 0, 3), yaw=150, scale=1.25)
for i in range(30):
    mc.plant(S, np.random.uniform(-12, 12), np.random.uniform(-6, 20), kind='grass_plant', h=0.7)
S.end()
S.write('out/test.bin')

t0 = time.time()
p = subprocess.run(['renderer/render', 'out/test.bin', 'assets/atlas.raw', '2'], capture_output=True)
print('render time', time.time() - t0, 'err', p.stderr.decode()[:500])
from PIL import Image
img = np.frombuffer(p.stdout, np.uint8).reshape(360, 640, 3)
Image.fromarray(img).save('out/test.png')

#!/usr/bin/env python3
"""S8: first-person forest fight, frames 1141-1309 (38.0-43.6s)."""
import math, sys
sys.path.insert(0, '/home/user/Misc/reconstruction/scripts')
import numpy as np
import vox, rig
import scene_common as sc
T = sc.T

def smooth(a, b, x):
    t = np.clip((x-a)/(b-a), 0, 1)
    return t*t*(3-2*t)

SPRUCES = [(-4.2,-2.6,1.25), (-6.0,-5.0,1.5), (-2.2,-6.5,1.2), (4.4,-2.8,1.35),
           (6.2,-6.0,1.3), (1.8,-8.5,1.55), (-4.8,-9.0,1.4), (7.5,-9.5,1.25),
           (-7.8,-1.5,1.15), (8.2,0.5,1.2), (-1.0,-12.5,1.5), (4.2,-13.5,1.35)]
OAKS = [(-2.8,-4.2,0.85), (3.0,-5.2,0.8)]

def build(t, scene: vox.Scene):
    sc.grass_floor(scene, -18, 18, -18, 14, path='z', path_w=2.1, y=-0.5)
    # darken the ground with shadow patches
    for (x, z, w, d) in [(-2, -2, 5, 3), (3, -5, 4, 4), (-4, -8, 6, 4)]:
        scene.box(x, 0.03, z, w, 0.06, d, [T('gravel')]*6, tint=0.42)
    for (x, z, s) in SPRUCES:
        sc.spruce_tree(scene, x, z, trunk_h=2.3*s, tiers=4, s=s*0.8)
    for (x, z, s) in OAKS:
        sc.oak_tree(scene, x, z, trunk_h=3.6*s, canopy=1.35*s)
    sc.scatter_tufts(scene, 50, -9, 9, -10, 4, seed=99)
    # torch pillars flanking the fight
    for (tx, tz) in ((-1.7, -1.1), (2.2, -0.7)):
        scene.box(tx, 0.75, tz, 0.62, 1.5, 0.62, [T('cobblestone')]*6, tint=0.8)
        scene.box(tx, 1.52, tz, 0.4, 0.18, 0.4, [T('stone')]*6, tint=0.75)
        scene.box(tx, 1.72, tz, 0.16, 0.34, 0.16, [T('log_side')]*6, tint=0.5)
        scene.box(tx, 1.95, tz, 0.2, 0.16, 0.2, [T('gold_block')]*6, tint=2.7)
    # enemy: diamond armor, red helmet band — faces player
    hit = smooth(39.55, 39.75, t) * (1 - smooth(40.0, 40.6, t))
    ft = t*1.6
    lean = -0.38*hit
    bob = 0.05*abs(math.sin(t*2.3))
    rig.add_character(scene, (0.42 + 0.25*math.sin(ft*0.6), bob, -2.6 - 0.15*math.sin(ft*0.8)),
        8, 'diamond',
        pose={'legL': 0.22*math.sin(ft*1.6), 'legR': -0.22*math.sin(ft*1.6),
              'armL': 0.55 + 0.35*math.sin(ft*2.3), 'armR': 0.75 + 0.3*math.cos(ft*2.1),
              'torsoRx': 0.16 + lean, 'headRx': -0.08 + lean*0.7}, scale=1.02)
    # hit sparks
    if 39.6 < t < 40.3:
        import numpy as _np
        rr = _np.random.default_rng(int(t*90)+5)
        for _ in range(8):
            a = rr.uniform(0, 2*_np.pi); r = rr.uniform(0.2, 0.9)
            scene.box(0.42 + _np.cos(a)*r, 1.5 + rr.uniform(-0.5, 0.7), -2.2 + _np.sin(a)*r*0.6,
                      0.09, 0.09, 0.09, [T('gold_block')]*6, tint=2.5)
    sway = math.sin(t*0.9)*0.10
    shake = 0.14*math.sin(t*47) if 39.6 < t < 40.1 else 0.0
    scene.cam = (sway, 1.62 + 0.045*math.sin(t*2.6) + shake*0.4, 1.9,
                 0.35 + sway*0.5, 1.32 + shake, -2.7, 67, math.radians(0.4*math.sin(t*1.1)))
    scene.sun = (0.5, 0.75, 0.4, 0.33, 0.72)
    scene.fog = (0.27, 0.36, 0.29, 0.02)
    scene.sky = (0.13, 0.21, 0.22, 0.32, 0.42, 0.37)

def main():
    t = float(sys.argv[1]); out = sys.argv[2]
    s = vox.Scene(); build(t, s)
    s.render_raw(1280, 720, out)
    print('boxes', len(s.boxes))

if __name__ == '__main__':
    main()

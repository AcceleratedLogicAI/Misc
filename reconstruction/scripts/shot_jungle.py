#!/usr/bin/env python3
"""S2: jungle-path chase with lightning, frames 351-476 (11.70-15.87s t)."""
import math, sys
sys.path.insert(0, '/home/user/Misc/reconstruction/scripts')
import numpy as np
import vox, rig
import scene_common as sc

def smooth(a, b, x):
    t = np.clip((x-a)/(b-a), 0, 1)
    return t*t*(3-2*t)

def build(t, scene: vox.Scene):  # t = global seconds
    T = sc.T
    # ground: sand path along z (view direction), grass sides
    sc.grass_floor(scene, -16, 16, -22, 10, path='z', path_w=4.6)
    sc.scatter_tufts(scene, 46, -12, 12, -18, 8, seed=11)
    sc.scatter_flowers(scene, 8, -12, 12, -14, 6, seed=12)

    # castle ruin ahead (gate)
    sb = T('stone_bricks'); moss = T('mossy_cobble')
    scene.box(0, 2.2, -16.5, 9.5, 4.4, 1.4, [sb]*6, tint=1.15)          # wall
    scene.box(-5.2, 3.4, -16.5, 2.2, 6.8, 2.0, [sb]*6, tint=1.25)        # left tower
    scene.box(5.2, 3.4, -16.5, 2.2, 6.8, 2.0, [sb]*6, tint=1.25)         # right tower
    scene.box(0, 5.0, -16.6, 3.2, 1.2, 1.2, [sb]*6, tint=1.2)            # lintel block
    scene.box(-5.2, 7.1, -16.5, 2.6, 0.6, 2.4, [moss]*6)
    scene.box(5.2, 7.1, -16.5, 2.6, 0.6, 2.4, [moss]*6)
    # dark gate opening
    scene.box(0, 1.6, -15.9, 2.4, 3.2, 0.4, [T('spruce_log_side')]*6, tint=0.15)

    # wheat/crop rows mid-field
    hay = T('hay')
    for row in range(3):
        z = -9.5 - row*1.6
        for x in np.arange(-7.5, 7.5, 0.55):
            scene.box(x, 0.32, z, 0.42, 0.65, 0.42, [hay]*6, tint=1.25)

    # big trees left and right
    sc.oak_tree(scene, -7.0, -4.0, trunk_h=4, canopy=1.9)
    sc.oak_tree(scene, 7.5, -6.0, trunk_h=4.5, canopy=2.0)
    sc.oak_tree(scene, -11.5, -12.0, trunk_h=3.4, canopy=1.5)
    sc.oak_tree(scene, 11.5, -13.5, trunk_h=3.8, canopy=1.6)
    sc.oak_tree(scene, -4.5, 4.0, trunk_h=3.2, canopy=1.5)
    # right foreground tree with axe embedded
    sc.oak_tree(scene, 6.2, 5.5, trunk_h=5.5, canopy=2.1)
    log = T('spruce_log_side'); cob = T('conveyor_stone')
    scene.box(6.2, 2.6, 4.6, 0.16, 1.3, 0.16, [log]*6, ry=0, rx=55, tint=1.4)   # axe handle
    scene.box(6.2, 3.25, 4.15, 0.75, 0.32, 0.18, [cob]*6, rx=55, tint=1.7)       # axe head

    # wooden crate left-mid
    plank = T('planks')
    scene.box(-4.6, 0.55, -2.2, 1.1, 1.1, 1.1, [plank]*6, tint=0.8)

    # ---- characters ----
    lt = t  # local time == global (11.70-15.87)
    chase = smooth(11.7, 13.2, t)
    # snake runner: starts far, sprints toward camera
    sz = -8.0 + 11.0*chase
    run = math.sin(t*9.5)
    rig.add_character(scene, (0.3*math.sin(t*2.0), abs(math.sin(t*9.5))*0.08, sz), 8, 'snake',
        pose={'legL': 0.85*run, 'legR': -0.85*run, 'armL': -0.9*run, 'armR': 0.9*run,
              'torsoRx': 0.22, 'headRx': -0.1})
    # blackred chasing behind-left
    rig.add_character(scene, (-1.9, 0, sz - 2.6), 18, 'blackred',
        pose={'legL': 0.8*math.sin(t*9.5+0.6), 'legR': -0.8*math.sin(t*9.5+0.6),
              'armL': -0.8*math.sin(t*9.5+0.6), 'armR': 0.8*math.sin(t*9.5+0.6), 'torsoRx': 0.2})
    # zebra behind-right
    rig.add_character(scene, (2.1, 0.25*abs(math.sin(t*8.0)), sz - 4.4), -14, 'zebra',
        pose={'legL': 0.75*math.sin(t*8.0+1.2), 'legR': -0.75*math.sin(t*8.0+1.2),
              'armL': -0.75*math.sin(t*8.0+1.2), 'armR': 0.75*math.sin(t*8.0+1.2)})

    # lightning bolt at ~14.85-15.35s
    if 14.80 < t < 15.45:
        strength = 1.0 if t < 15.0 else max(0.0, 1.0 - (t-15.0)/0.45)
        beam = T('quartz_block')
        scene.box(-3.4, 6.0, -14.0, 0.75, 12.0, 0.75, [beam]*6, tint=3.2*strength + 0.4)
        scene.box(-3.4, 0.3, -14.0, 2.6, 0.6, 2.6, [beam]*6, tint=2.0)

    # camera: low, slight pull-back
    back = smooth(11.7, 15.9, t)
    scene.cam = (0.4 + 0.3*math.sin(t*0.8), 1.35 + 0.05*math.sin(t*1.7), 6.8 + 1.4*back,
                 0.2, 1.15, -6.0, 47, math.radians(0.5*math.sin(t*1.1)))
    scene.sun = (0.5, 0.68, 0.42, 1.1, 0.6)
    scene.fog = (0.78, 0.82, 0.70, 0.005)
    scene.sky = (0.40, 0.70, 0.90, 0.74, 0.92, 0.98)

def main():
    t = float(sys.argv[1]); out = sys.argv[2]
    s = vox.Scene(); build(t, s)
    s.render_raw(1280, 720, out)
    print('boxes', len(s.boxes))

if __name__ == '__main__':
    main()

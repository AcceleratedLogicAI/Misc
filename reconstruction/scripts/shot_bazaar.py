#!/usr/bin/env python3
"""S5: bazaar alley pedestal-sword shot, frames 607-778 (20.23-25.93s)."""
import math, sys
sys.path.insert(0, '/home/user/Misc/reconstruction/scripts')
import numpy as np
import vox, rig
import scene_common as sc

def smooth(a, b, x):
    t = np.clip((x-a)/(b-a), 0, 1)
    return t*t*(3-2*t)

def build(t, scene: vox.Scene):
    T = sc.T
    tiles = T('tiles')
    # tile floor (large slab, tiles texture)
    scene.box(0, -0.25, 0, 22, 0.5, 18, [T('gravel')]*6, tint=0.9)
    scene.box(0, 0.02, 0, 18, 0.06, 14, [tiles]*6, tint=1.1)

    # left arch building
    log = T('log_side'); qu = T('quartz_block'); sb = T('stone_bricks')
    sst = T('sandstone_bricks')
    scene.box(-7.6, 2.6, -2.0, 4.2, 5.2, 7.5, [log]*6, tint=0.6)
    scene.box(-5.35, 2.1, -2.0, 1.5, 3.6, 3.4, [T('spruce_log_side')]*6, tint=0.16)  # dark arch opening
    scene.box(-7.6, 5.5, -2.0, 4.5, 0.6, 8.0, [T('bricks')]*6, tint=0.4)              # roof slab
    # stairs up left
    for i in range(4):
        scene.box(-4.9 - i*0.42, 0.25 + i*0.28, 2.6, 0.8, 0.5, 1.6, [sb]*6, tint=0.8)

    # right teal wall with ledge + chests
    teal = T('teal_stone')
    scene.box(6.6, 2.8, -1.0, 2.6, 5.6, 11.0, [teal]*6, tint=1.0)
    scene.box(5.15, 2.0, 1.2, 0.55, 0.18, 4.6, [log]*6, tint=0.7)   # ledge
    for cz in (0.1, 1.6):
        scene.box(5.05, 2.5, cz, 0.8, 0.8, 0.8, [T('planks')]*6, tint=0.8)
        scene.box(4.62, 2.6, cz, 0.09, 0.24, 0.18, [T('gold_block')]*6, tint=1.5)  # latches

    # center-back stepped pedestal
    scene.box(0.0, 0.28, -4.6, 3.6, 0.56, 3.6, [sst]*6, tint=1.05)
    scene.box(0.0, 0.82, -4.6, 2.4, 0.55, 2.4, [sst]*6, tint=1.15)
    scene.box(0.0, 1.22, -4.6, 1.5, 0.3, 1.5, [sst]*6, tint=1.05)

    # legendary sword planted on pedestal (until grabbed ~23.4s)
    grabbed = t > 23.45
    if not grabbed:
        glow = T('conveyor_stone')
        scene.box(0.0, 2.1, -4.6, 0.34, 1.35, 0.10, [glow]*6, tint=1.9, rz=12)
        scene.box(0.0, 2.9, -4.6, 0.12, 0.5, 0.12, [glow]*6, tint=2.3, rz=12)
        scene.box(0.0, 1.5, -4.6, 0.5, 0.1, 0.14, [T('planks')]*6, tint=1.4, rz=12)

    # ---- characters ----
    p = smooth(20.3, 22.9, t)          # king walks in from left
    kx = -5.0 + 4.0*p
    bob = abs(math.sin(t*7.2))*0.07*(1 if p < 1 else 0)
    swing = smooth(23.2, 23.6, t) - smooth(23.6, 24.2, t)
    rig.add_character(scene, (kx, bob, 3.0 - 4.4*p), -35, 'pking',
        pose={'legL': 0.6*math.sin(t*7.2)*(1-p*0.9), 'legR': -0.6*math.sin(t*7.2)*(1-p*0.9),
              'armR': (-0.6 - 2.0*swing) if grabbed or swing > 0 else -0.7,
              'swordR': grabbed, 'sword_tex': 'legendary', 'crown': True,
              'torsoRx': 0.1}, tint=1.0)
    # white king follows behind
    p2 = smooth(20.6, 23.4, t)
    rig.add_character(scene, (-5.9 + 4.2*p2, 0, 4.2 - 3.6*p2), -25, 'wking',
        pose={'legL': 0.55*math.sin(t*6.6), 'legR': -0.55*math.sin(t*6.6),
              'armL': 0.4, 'armR': -0.4, 'crown': True})

    # camera: tracking shot following king, arcing to pedestal
    ck = smooth(20.3, 24.8, t)
    scene.cam = (-3.1 + 3.4*ck, 1.75 - 0.2*ck, 6.6 - 1.4*ck,
                 -0.2 + 1.2*ck, 1.32, -3.6 - 1.0*ck, 47, math.radians(-0.7 + 1.5*ck))
    scene.sun = (0.75, 0.55, 0.35, 0.95, 0.55)  # strong warm rim from right
    scene.fog = (0.30, 0.38, 0.40, 0.004)
    scene.sky = (0.26, 0.45, 0.55, 0.55, 0.62, 0.60)

def main():
    t = float(sys.argv[1]); out = sys.argv[2]
    s = vox.Scene(); build(t, s)
    s.render_raw(1280, 720, out)
    print('boxes', len(s.boxes))

if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""S1: village-square battle, frames 0-350 (0-11.67s)."""
import math, sys
sys.path.insert(0, '/home/user/Misc/reconstruction/scripts')
import numpy as np
import vox, rig
import scene_common as sc

def smooth(a, b, x):
    t = np.clip((x-a)/(b-a), 0, 1)
    return t*t*(3-2*t)

def build(t, scene: vox.Scene):
    sc.grass_floor(scene, -18, 18, -18, 18, path='x', path_w=3.2)
    sc.scatter_tufts(scene, 60, -14, 14, -14, 14, seed=1)
    sc.scatter_flowers(scene, 10, -14, 14, -10, 14, seed=2)

    # --- buildings ---
    sc.timber_house(scene, 8.5, -4.5, w=7, d=6, levels=2, big=True)
    # annex block right-front
    sc.timber_house(scene, 12.0, 2.5, w=4.5, d=4, levels=1)
    # distant castle towers (bright, foggy)
    T = sc.T
    sb = T('stone_bricks')
    for (cx, cz, h, w) in [(-15, -30, 10, 3.4), (-8, -34, 13, 2.8), (-23, -36, 8, 4.6), (14, -32, 9, 3.0)]:
        scene.box(cx, h/2, cz, w, h, w, [sb]*6, tint=1.35)
        scene.box(cx, h+0.7, cz, w*1.15, 1.4, w*1.15, [sb]*6, tint=1.5)
    # big oak center-left
    sc.oak_tree(scene, -3.5, -7.5, trunk_h=4, canopy=1.6)
    sc.oak_tree(scene, 4.2, -9.0, trunk_h=3.2, canopy=1.3)
    sc.oak_tree(scene, -9.0, -11.0, trunk_h=3.5, canopy=1.4)
    sc.spruce_tree(scene, -12.5, -6.0)
    sc.spruce_tree(scene, 11.0, -10.0)

    # stone blocks & pedestals (scattered cover)
    moss = T('mossy_cobble'); st = T('stone_bricks'); cob = T('cobblestone')
    scene.box(-4.5, 0.5, 2.0, 1.2, 1.0, 1.2, [moss]*6)
    scene.box(-3.6, 0.4, 2.2, 0.9, 0.8, 0.9, [st]*6, tint=0.9)
    scene.box(4.6, 0.6, 3.2, 1.3, 1.2, 1.3, [cob]*6)
    scene.box(4.6, 1.8, 3.2, 0.9, 1.2, 0.9, [cob]*6, tint=1.1)
    scene.box(-6.5, 0.5, -1.0, 1.1, 1.0, 1.1, [moss]*6)

    # fence posts + sign
    log = T('log_side')
    scene.box(1.8, 0.8, -3.4, 0.18, 1.6, 0.18, [log]*6, tint=0.7)
    scene.box(1.8, 1.35, -3.15, 0.9, 0.28, 0.12, [log]*6, tint=1.0)

    # --- characters ---
    # Zack: stands center-left, swaying
    bob = math.sin(t*1.7)*0.02
    rig.add_character(scene, (-1.6, bob, 1.6), 18, 'zack',
        pose={'legL': 0.05*math.sin(t*1.7), 'legR': -0.05*math.sin(t*1.7),
              'armL': 0.12*math.sin(t*1.7+1), 'armR': -0.12*math.sin(t*1.7),
              'headRy': math.radians(6*math.sin(t*0.6))})

    # Redcap: right side, pacing slightly
    rig.add_character(scene, (2.6 + 0.15*math.sin(t*0.9), 0, 2.2), -12, 'redcap',
        pose={'legL': -0.08*math.sin(t*0.9), 'legR': 0.08*math.sin(t*0.9),
              'armL': 0.1, 'armR': -0.1})

    # Whitehood: walks in from left at ~1.7s, lunging; knocked down at ~4.6s
    enter = smooth(1.6, 2.6, t)
    wx = -8.0 + 6.3*enter
    fall = smooth(4.5, 5.4, t)
    wh_pose = {'legL': 0.7*math.sin(t*7)*(1-fall), 'legR': -0.7*math.sin(t*7)*(1-fall),
               'armL': 1.2*fall - 0.4, 'armR': -1.3*fall + 0.6,
               'torsoRx': -0.9*fall, 'rootDy': 0.0 if fall < 1 else 0.25,
               'headRx': -0.4*fall}
    if enter > 0:
        rig.add_character(scene, (wx, -0.75*fall + 0.0, 2.6 + 0.4*fall), 62, 'whitehood', pose=wh_pose)

    # Purple king: swoops in from right at ~2.0s with sword
    kin = smooth(1.9, 2.8, t)
    kx = 9.0 - 4.6*kin
    swing = smooth(2.6, 3.1, t) - smooth(3.1, 3.7, t)
    rig.add_character(scene, (kx, abs(math.sin(t*2.4))*0.02 + 0.15*math.sin(kin*math.pi), 1.8), -55, 'pking',
        pose={'legL': -0.5*kin, 'legR': 0.5*kin, 'armR': -0.9 - 1.4*swing, 'swordR': True,
              'crown': True, 'torsoRx': 0.15})

    # Blackred: foreground left, big in frame
    br = smooth(0.0, 0.6, t)
    raise_sword = smooth(5.2, 6.0, t) - smooth(6.6, 7.3, t)
    rig.add_character(scene, (-4.3, 0, 4.0), 33, 'blackred',
        pose={'armR': -0.3 - 2.1*raise_sword, 'legL': 0.04, 'legR': -0.04,
              'armLz': 0.15})

    # Zebra: background jumper at ~6.5s
    zj = smooth(6.3, 6.8, t) - smooth(6.8, 7.4, t)
    if 4.0 < t < 8.5:
        rig.add_character(scene, (-1.2, 1.1*zj, -4.5), 10, 'zebra',
            pose={'legL': 1.2, 'legR': -0.8, 'armL': -2.0, 'armR': 1.5, 'torsoRx': 0.2})

    # Pumpkin: on pedestal in the back
    if t > 0:
        scene.box(0.2, 0.6, -5.6, 1.0, 1.2, 1.0, [sc.T('stone_bricks')]*6)
        rig.add_character(scene, (0.2, 1.2, -5.6), -8, 'pumpkin',
            pose={'armL': 0.7, 'armR': -0.7, 'headRx': 0.15*math.sin(t*1.3)})

    # White king (wking) appears center at ~8.8s with crown
    wk = smooth(8.6, 9.4, t)
    if wk > 0:
        rig.add_character(scene, (0.6 - 1.2*wk, 0, 1.0), -30, 'wking',
            pose={'legL': 0.35, 'legR': -0.35, 'armL': 0.6, 'armR': -0.6, 'crown': True})

    # camera: slow push-in with slight handheld sway
    dolly = smooth(0, 11.0, t)*1.6
    sway = math.sin(t*0.9)*0.06
    scene.cam = (3.2 - dolly*0.4 + sway, 1.62 + 0.04*math.sin(t*1.3), 9.6 - dolly,
                 0.2, 1.35, -2.0, 49, math.radians(0.4*math.sin(t*0.7)))
    # warm sun low from left-front; teal sky
    scene.sun = (0.55, 0.62, 0.55, 1.05, 0.58)
    scene.fog = (0.80, 0.82, 0.72, 0.0062)
    scene.sky = (0.40, 0.70, 0.90, 0.74, 0.92, 0.98)

def main():
    import sys
    t = float(sys.argv[1]) if len(sys.argv) > 1 else 0.0
    out = sys.argv[2] if len(sys.argv) > 2 else '/tmp/s1.rgb'
    s = vox.Scene()
    build(t, s)
    depth = s.render_raw(1280, 720, out)
    print('boxes', len(s.boxes))

if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""S4: big-house farm wide shot, frames 563-606 (18.77-20.2s)."""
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
    # base ground
    sc.grass_floor(scene, -22, 22, -16, 14, path=None)
    sc.scatter_tufts(scene, 70, -16, 16, -10, 12, seed=31)
    sc.scatter_flowers(scene, 14, -14, 14, -6, 10, seed=32)
    # wheat field rows front-left
    hay = T('hay'); dirt = T('dirt')
    for row in range(6):
        z = 7.5 - row*1.5
        for x in np.arange(-11.0, -2.0, 0.55):
            scene.box(x, 0.3, z, 0.4, 0.6, 0.4, [hay]*6, tint=1.3)
    # dirt strips in field
    for row in range(7):
        scene.box(-6.5, 0.02, 8.2 - row*1.5, 9.2, 0.05, 0.5, [dirt]*6, tint=1.0)

    # big Japanese-style house center-back
    log = T('log_side'); sb = T('stone_bricks'); brick = T('bricks'); plank = T('planks'); qu = T('quartz_block')
    hx, hz = 0.0, -6.5
    # foundation
    scene.box(hx, 0.7, hz, 10.5, 1.4, 7.5, [sb]*6, tint=1.0)
    # main hall walls (brown)
    scene.box(hx, 2.35, hz, 9.6, 1.9, 6.6, [log]*6, tint=0.62)
    # white gable ends
    scene.box(hx-3.4, 3.4, hz, 2.0, 1.5, 6.7, [qu]*6, tint=1.15)
    scene.box(hx+3.4, 3.4, hz, 2.0, 1.5, 6.7, [qu]*6, tint=1.15)
    # lower roof tier (dark rows)
    for i in range(4):
        scene.box(hx, 3.6 + i*0.5, hz, 11.6 - i*0.9, 0.5, 8.6 - i*0.7, [brick]*6, tint=0.32)
    # upper tier
    scene.box(hx, 5.6, hz, 6.4, 1.5, 4.6, [log]*6, tint=0.58)
    for i in range(3):
        scene.box(hx, 6.6 + i*0.5, hz, 7.4 - i*0.8, 0.5, 5.4 - i*0.7, [brick]*6, tint=0.28)
    # ridge decor (small gold)
    scene.box(hx, 8.0, hz, 1.4, 0.35, 0.35, [T('gold_block')]*6, tint=1.3)
    # warm door + windows
    door = T('spruce_log_side')
    scene.box(hx-2.6, 1.35, hz+3.35, 1.1, 1.4, 0.15, [door]*6, tint=0.3)
    for wx in (-3.3, -1.0, 1.4, 3.3):
        scene.box(hx+wx, 2.2, hz+3.32, 0.75, 0.8, 0.12, [qu]*6, tint=2.0)
    # chimney
    scene.box(hx+4.6, 5.5, hz-1.5, 0.9, 4.0, 0.9, [sb]*6, tint=0.85)

    # stone wall + trees + path
    for x in np.arange(-16, 17, 2.1):
        scene.box(x, 0.5, 10.5, 1.9, 1.0, 0.8, [T('cobblestone')]*6, tint=0.9)
    sc.oak_tree(scene, -13.5, -2.0, trunk_h=4.5, canopy=2.0)
    sc.oak_tree(scene, 13.0, -3.5, trunk_h=4.0, canopy=1.8)
    sc.oak_tree(scene, -8.0, -8.5, trunk_h=3.5, canopy=1.5)
    sc.spruce_tree(scene, 9.5, -9.5)
    sc.spruce_tree(scene, -15.0, -8.0)

    # small farmers in field
    dig = math.sin(t*2.2)
    rig.add_character(scene, (-6.4, 0, 4.2), 90, 'redcap',
        pose={'torsoRx': 0.55 + 0.1*dig, 'armR': -0.9, 'armL': -0.9}, scale=1.0)
    rig.add_character(scene, (-4.2, 0, 5.6), -120, 'wking',
        pose={'torsoRx': 0.5 - 0.1*dig, 'armR': -0.8, 'armL': -1.0}, scale=1.0)

    # camera: elevated slow push-in
    p = smooth(18.77, 20.3, t)
    scene.cam = (10.5 - 2.0*p, 5.4 - 1.4*p, 13.5 - 2.6*p,
                 -1.5, 1.9, -4.0, 46, math.radians(0.3*math.sin(t)))
    scene.sun = (0.6, 0.75, 0.35, 1.15, 0.6)
    scene.fog = (0.74, 0.80, 0.70, 0.0052)
    scene.sky = (0.40, 0.70, 0.90, 0.74, 0.92, 0.98)

def main():
    t = float(sys.argv[1]); out = sys.argv[2]
    s = vox.Scene(); build(t, s)
    s.render_raw(1280, 720, out)
    print('boxes', len(s.boxes))

if __name__ == '__main__':
    main()

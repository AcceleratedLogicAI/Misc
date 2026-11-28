#!/usr/bin/env python3
"""S3: doorway close-up, frames 477-562 (15.90-18.73s)."""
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
    # house facade wall (brown stucco) with brick columns; door at center
    plank = T('planks'); qu = T('quartz_block'); brick = T('bricks'); log = T('log_side')
    st = T('stone_bricks')
    # main wall left and right of door
    scene.box(-3.6, 1.6, -2.0, 6.4, 3.2, 1.0, [T('planks')]*6, tint=0.52)   # left wall (warm brown)
    scene.box(4.6, 1.6, -2.0, 4.8, 3.2, 1.0, [T('planks')]*6, tint=0.46)    # right wall
    # brick columns
    for cx in (-0.9, 2.4):
        scene.box(cx, 1.5, -1.8, 0.9, 3.0, 1.1, [brick]*6, tint=0.8)
    # white quartz panels (the bright white wall sections in ref)
    scene.box(-1.5, 1.9, -1.75, 1.0, 1.9, 0.18, [qu]*6, tint=1.25)
    scene.box(3.6, 1.9, -1.75, 1.2, 1.9, 0.18, [qu]*6, tint=1.22)
    # top beam (dark wood)
    scene.box(0.8, 3.35, -1.8, 9.5, 0.5, 1.15, [log]*6, tint=0.5)
    # interior: dark room with warm glow: oven boxes at back
    scene.box(0.8, 1.2, -3.4, 3.2, 2.4, 1.0, [log]*6, tint=0.22)   # back wall dark
    # oven (stone box with black mouth)
    scene.box(0.1, 0.7, -2.85, 1.15, 1.15, 0.8, [st]*6, tint=0.7)
    scene.box(0.1, 0.55, -2.42, 0.55, 0.5, 0.1, [T('spruce_log_side')]*6, tint=0.12)  # mouth
    scene.box(0.1, 0.42, -2.35, 0.32, 0.16, 0.06, [T('quartz_block')]*6, tint=1.8)     # fire glow
    # shelf left with chest
    scene.box(-1.9, 1.15, -2.6, 1.3, 0.14, 0.6, [plank]*6, tint=0.6)
    # chest
    cob = T('gravel')
    scene.box(-4.6, 0.62, 0.4, 0.85, 0.75, 0.85, [plank]*6, tint=0.75)
    scene.box(-4.6, 0.72, 0.82, 0.2, 0.14, 0.04, [T('gold_block')]*6, tint=1.4)  # latch
    # stone step at door
    scene.box(0.8, 0.18, -1.2, 3.0, 0.36, 1.4, [st]*6, tint=0.85)
    # ground
    sc.grass_floor(scene, -8, 10, -1, 12, path='z', path_w=3.0)
    sc.scatter_tufts(scene, 12, -6, 8, 2, 10, seed=21)

    # door (open inward): a dark panel rotated inside
    door_swing = smooth(16.0, 16.8, t)  # opens
    # redcap character walks toward/into door
    approach = smooth(15.9, 17.6, t)
    enter2 = smooth(17.6, 18.7, t)
    cxx = 1.4 - 0.7*approach
    czz = 5.0 - 3.4*approach - 3.6*enter2
    walk = math.sin(t*7.0)*(1-enter2*0.9)
    rig.add_character(scene, (cxx, 0.0, czz), 180, 'redcap',
        pose={'legL': 0.55*walk, 'legR': -0.55*walk, 'armL': -0.4*walk, 'armR': 0.4*walk,
              'torsoRx': 0.12, 'rootDy': 0})

    # camera
    scene.cam = (2.9 + 0.08*math.sin(t*0.6), 1.55, 7.4 - 0.9*approach - 1.4*enter2,
                 0.5, 1.32, -2.2, 45, 0)
    scene.sun = (0.62, 0.85, 0.30, 1.15, 0.55)   # warm side light
    scene.fog = (0.55, 0.45, 0.35, 0.002)
    scene.sky = (0.55, 0.62, 0.70, 0.80, 0.72, 0.60)

def main():
    t = float(sys.argv[1]); out = sys.argv[2]
    s = vox.Scene(); build(t, s)
    s.render_raw(1280, 720, out)
    print('boxes', len(s.boxes))

if __name__ == '__main__':
    main()

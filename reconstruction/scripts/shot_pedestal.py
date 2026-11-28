#!/usr/bin/env python3
"""S6b: third-person 'Sword4000' on pedestal, frames 916-1003 (30.5-33.43s)."""
import math, sys
sys.path.insert(0, '/home/user/Misc/reconstruction/scripts')
import numpy as np
import vox, rig
import town
import scene_common as sc
T = sc.T

def build(t, scene: vox.Scene):
    town.build_town(scene, t=t)
    sb = T('stone_bricks')
    # grand pedestal center-frame
    scene.box(0, 0.30, 5.6, 2.1, 0.6, 2.1, [sb]*6, tint=0.78)
    scene.box(0, 0.95, 5.6, 1.4, 0.75, 1.4, [sb]*6, tint=0.85)
    scene.box(0, 1.42, 5.6, 1.65, 0.22, 1.65, [T('conveyor_stone')]*6, tint=0.9)
    idle = math.sin(t*1.35)
    rig.add_character(scene, (0, 1.53, 5.6), -12, 'redcap',
        pose={'legL': 0.02, 'legR': -0.02, 'armL': 0.10 + 0.05*idle, 'armR': -0.08,
              'headRx': 0.05*math.sin(t*0.9), 'headRy': 0.08*math.sin(t*0.7)}, scale=0.97)
    p = np.clip((t - 30.5)/2.9, 0, 1)
    scene.cam = (2.0 + 0.7*p, 3.35 - 0.3*p, 14.6,
                 0.0, 1.7, 5.4, 52, 0)
    scene.sun = (0.5, 0.8, 0.4, 0.35, 1.02)
    scene.fog = (0.70, 0.80, 0.92, 0.004)
    scene.sky = (0.42, 0.66, 0.94, 0.72, 0.83, 0.98)

def main():
    t = float(sys.argv[1]); out = sys.argv[2]
    s = vox.Scene(); build(t, s)
    s.render_raw(1280, 720, out)
    print('boxes', len(s.boxes))

if __name__ == '__main__':
    main()

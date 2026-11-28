#!/usr/bin/env python3
"""S7: vanilla-style town aerial push-in, frames 1004-1135 (33.47-37.83s)."""
import math, sys
sys.path.insert(0, '/home/user/Misc/reconstruction/scripts')
import numpy as np
import vox
import town

def smooth(a, b, x):
    t = np.clip((x-a)/(b-a), 0, 1)
    return t*t*(3-2*t)

def build(t, scene: vox.Scene):
    town.build_town(scene, t=t)
    town.pedestal_scatter(scene, t)
    p = smooth(33.5, 37.9, t)
    # slow push-in from high/far to lower/closer
    scene.cam = (3.2 - 2.2*p, 10.5 - 4.5*p, 30.5 - 8.0*p,
                 0.0, 2.4, -7.5, 54, 0)
    # vanilla flat lighting: high ambient, no strong directional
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

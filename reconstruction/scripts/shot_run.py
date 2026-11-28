#!/usr/bin/env python3
"""S10: first-person sprint into spawn colonnade, frames 1527-1769 (50.9-58.97s)."""
import math, sys
sys.path.insert(0, '/home/user/Misc/reconstruction/scripts')
import numpy as np
import vox, rig
import town

def smooth(a, b, x):
    t = np.clip((x-a)/(b-a), 0, 1)
    return t*t*(3-2*t)

def build(t, scene: vox.Scene):
    town.build_town(scene, t=t)
    # camera path: third-person sprint, field -> through colonnade, veer toward mansion entrance
    p1 = smooth(51.0, 54.2, t)   # field -> gate
    p2 = smooth(54.2, 58.97, t)  # gate -> plaza (stop short of mansion steps)
    cx = 0.2 + 1.9*p2
    cz = 17.0 - 15.2*p1 - 1.0*p2   # ends at z ≈ +0.8, just inside colonnade
    bob = 0.085*math.sin(t*10.5)*(1-p2*0.55)
    fov = 72 + 3.0*math.sin(t*10.5*0.5)**2
    scene.cam = (cx + 0.3*math.sin(t*0.7), 1.92 + bob, cz,
                 cx + 0.4*math.sin(t*0.45), 1.62, cz - 10.0, fov, 0)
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

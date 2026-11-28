#!/usr/bin/env python3
"""S9: field + countdown, frames 1326-1526 (44.2-50.87s)."""
import math, sys
sys.path.insert(0, '/home/user/Misc/reconstruction/scripts')
import numpy as np
import vox
import town

def build(t, scene: vox.Scene):
    town.build_town(scene, t=t)
    town.pedestal_scatter(scene, t)
    # camera: third-person from behind player, slight sway
    scene.cam = (0.4*math.sin(t*0.5), 1.95 + 0.05*math.sin(t*1.3), 19.5,
                 0.0, 2.2, -8.0, 68, math.radians(0.3*math.sin(t*0.8)))
    scene.sun = (0.5, 0.8, 0.4, 0.35, 1.02)
    scene.fog = (0.70, 0.80, 0.92, 0.0035)
    scene.sky = (0.42, 0.66, 0.94, 0.72, 0.83, 0.98)

def main():
    t = float(sys.argv[1]); out = sys.argv[2]
    s = vox.Scene(); build(t, s)
    s.render_raw(1280, 720, out)
    print('boxes', len(s.boxes))

if __name__ == '__main__':
    main()

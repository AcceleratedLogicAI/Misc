#!/usr/bin/env python3
"""S11: dim interior behind chest GUI, frames 1770-1806 (59.0-60.23s)."""
import math, sys
sys.path.insert(0, '/home/user/Misc/reconstruction/scripts')
import numpy as np
import vox, rig
import scene_common as sc
T = sc.T

def build(t, scene: vox.Scene):
    cob = T('cobblestone'); pk = T('planks')
    # floor tiles
    for gx in range(-7, 8):
        for gz in range(-7, 6):
            shade = 0.85 if (gx+gz) % 2 == 0 else 0.72
            scene.box(gx+0.5, -0.5, gz+0.5, 1, 1, 1, [cob]*6, tint=shade*0.62)
    # side walls (enclose interior so no sky pixels show)
    scene.box(-7.6, 1.8, -0.8, 0.6, 5.4, 12.0, [pk]*6, tint=0.24)
    scene.box(7.6, 1.8, -0.8, 0.6, 5.4, 12.0, [pk]*6, tint=0.24)
    # back wall (wood)
    scene.box(0, 1.55, -4.6, 15.5, 4.6, 0.6, [pk]*6, tint=0.30)
    scene.box(0, 4.0, -4.6, 15.5, 0.5, 0.8, [T('spruce_log_side')]*6, tint=0.35)
    # cobble pillars
    for px in (-2.35, 2.35):
        scene.box(px, 1.5, -1.1, 1.0, 3.9, 1.0, [cob]*6, tint=0.55)
        scene.box(px, 0.18, -1.1, 1.3, 0.42, 1.3, [cob]*6, tint=0.5)
        scene.box(px, 3.55, -1.1, 1.28, 0.3, 1.28, [T('stone')]*6, tint=0.55)
    # ceiling beams + roof slab
    for bz in (-3.4, -1.2, 1.0):
        scene.box(0, 3.35, bz, 15.5, 0.35, 0.55, [pk]*6, tint=0.32)
    scene.box(0, 3.85, -1.4, 15.5, 0.35, 6.4, [T('spruce_log_side')]*6, tint=0.22)
    # torch on right pillar
    scene.box(2.35, 1.72, -0.55, 0.17, 0.36, 0.17, [T('log_side')]*6, tint=0.45)
    scene.box(2.35, 1.97, -0.55, 0.22, 0.18, 0.22, [T('gold_block')]*6, tint=2.8)
    # dark figure on the right ('InProper'), near the chest
    rig.add_character(scene, (4.35, 0.0, -2.55), 218, 'blackred',
        pose={'legL': 0.12, 'legR': -0.1, 'armL': -0.35, 'armR': 0.55, 'torsoRx': 0.22,
              'swordR': True, 'sword_tex': 'legendary'}, scale=1.0)
    # chest block by the wall (brown box hint)
    scene.box(0.2, 0.52, -3.9, 1.15, 0.72, 0.75, [T('log_side')]*6, tint=0.55)
    scene.box(0.2, 0.72, -3.52, 0.18, 0.14, 0.06, [T('gold_block')]*6, tint=1.5)
    drift = np.clip((t - 59.0)/1.25, 0, 1)
    scene.cam = (-0.15 - 0.4*drift, 1.58, 3.7,
                 0.15, 1.30, -2.2, 63, 0)
    scene.sun = (0.4, 0.7, 0.5, 0.10, 0.32)
    scene.fog = (0.05, 0.065, 0.10, 0.013)
    scene.sky = (0.03, 0.05, 0.09, 0.06, 0.09, 0.14)

def main():
    t = float(sys.argv[1]); out = sys.argv[2]
    s = vox.Scene(); build(t, s)
    s.render_raw(1280, 720, out)
    print('boxes', len(s.boxes))

if __name__ == '__main__':
    main()

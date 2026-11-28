#!/usr/bin/env python3
"""Spawn-town environment shared by S7 (aerial), S9 (countdown), S10 (run)."""
import math
import numpy as np
import vox, rig
import scene_common as sc
T = sc.T

def build_town(scene, detail='full', t=None):
    log = T('log_side'); sb = T('stone_bricks'); brick = T('bricks'); qu = T('quartz_block')
    plank = T('planks'); twall = T('timber_wall')
    # grass base
    sc.grass_floor(scene, -38, 38, -34, 34, path=None)
    # dirt patches
    for (x, z, w, d) in [(6, 8, 4.5, 1.6), (-7, 12, 3.2, 1.3), (12, 2, 2.6, 2.2)]:
        scene.box(x, 0.02, z, w, 0.05, d, [T('gravel')]*6, tint=0.75)
    sc.scatter_tufts(scene, 80, -22, 22, -16, 20, seed=41)

    # ---------- mansion ----------
    mz, mw, md = -9.0, 13.0, 9.0
    # foundation terrace
    scene.box(0, 0.45, mz, mw+3.5, 0.9, md+3.0, [sb]*6, tint=0.82)
    scene.box(0, 1.05, mz, mw+2.0, 0.5, md+1.6, [T('tiles')]*6, tint=1.0)
    # main hall (timber-framed plaster)
    scene.box(0, 2.6, mz, mw, 2.6, md, [twall]*6, tint=1.0)
    # timber gable ends
    scene.box(-mw/2+0.8, 3.35, mz, 1.5, 2.3, md+0.05, [twall]*6, tint=0.92)
    scene.box(mw/2-0.8, 3.35, mz, 1.5, 2.3, md+0.05, [twall]*6, tint=0.92)
    # big steep main roof (dark, 5 stepped tiers)
    for i in range(5):
        scene.box(0, 4.35 + i*0.55, mz, mw+1.4 - i*1.35, 0.55, md+1.0 - i*1.05, [brick]*6, tint=0.22)
    # ---- side wings (timber, own gabled roofs) ----
    for wside, wz in ((-1, mz+0.6), (1, mz-0.4)):
        wx = wside*(mw/2 + 2.7)
        scene.box(wx, 2.35, wz, 5.4, 2.7, 7.2, [twall]*6, tint=0.96)
        for i in range(3):
            scene.box(wx, 4.0 + i*0.5, wz, 6.1 - i*1.5, 0.5, 7.9 - i*1.7, [brick]*6, tint=0.2)
        # dormer gable facing front
        scene.box(wx, 4.35, wz+3.6, 1.4, 1.1, 0.9, [twall]*6, tint=0.9)
        scene.box(wx, 5.0, wz+3.6, 1.6, 0.35, 1.1, [brick]*6, tint=0.2)
        for wdx in (-1.4, 1.4):
            scene.box(wx+wdx, 2.5, wz+3.63, 0.75, 0.9, 0.08, [qu]*6, tint=2.0)
    # ---- central tower ----
    twd = 4.0
    scene.box(0, 4.6, mz, twd+0.6, 1.0, twd+0.6, [sb]*6, tint=0.72)      # stone base band
    scene.box(0, 5.9, mz, twd, 2.0, twd, [log]*6, tint=0.45)             # timber shaft
    scene.box(0, 7.0, mz, twd+0.35, 0.35, twd+0.35, [sb]*6, tint=0.75)
    # clock face on tower front
    scene.box(0, 6.1, mz+twd/2+0.03, 1.35, 1.35, 0.07, [qu]*6, tint=1.35)
    scene.box(0, 6.1, mz+twd/2+0.08, 0.14, 1.0, 0.03, [brick]*6, tint=0.12)   # minute hand
    scene.box(-0.32, 5.95, mz+twd/2+0.08, 0.75, 0.14, 0.03, [brick]*6, tint=0.12)  # hour hand
    # spire: 4 tiers + gold vane
    for i in range(4):
        scene.box(0, 7.4 + i*0.62, mz, twd+0.8 - i*1.0, 0.62, twd+0.8 - i*1.0, [brick]*6, tint=0.18)
    scene.box(0, 10.15, mz, 0.3, 1.0, 0.3, [sb]*6, tint=0.9)
    scene.box(0, 10.75, mz, 0.16, 0.4, 0.7, [T('gold_block')]*6, tint=1.6)
    # ---- secondary spire, right of center ----
    s2x = 4.9
    scene.box(s2x, 5.1, mz+0.4, 2.1, 1.6, 2.1, [log]*6, tint=0.5)
    scene.box(s2x, 6.1, mz+0.4, 2.35, 0.3, 2.35, [sb]*6, tint=0.72)
    for i in range(3):
        scene.box(s2x, 6.4 + i*0.5, mz+0.4, 2.4 - i*0.75, 0.5, 2.4 - i*0.75, [brick]*6, tint=0.16)
    scene.box(s2x, 8.15, mz+0.4, 0.55, 0.4, 0.55, [T('gold_block')]*6, tint=1.35)
    # warm windows: front face rows
    fw = md/2  # front offset
    for wx in (-4.2, -2.1, 2.1, 4.2):
        scene.box(wx, 2.75, mz+fw+0.03, 0.8, 0.95, 0.08, [qu]*6, tint=2.1)
    scene.box(0, 2.5, mz+fw+0.05, 1.6, 1.9, 0.1, [T('spruce_log_side')]*6, tint=0.3)  # door
    # tower windows
    for wy in (5.35, 6.75):
        scene.box(0, wy, mz+twd/2+0.03, 0.7, 0.7, 0.08, [qu]*6, tint=2.0)
        scene.box(0, wy, mz-twd/2-0.03, 0.7, 0.7, 0.08, [qu]*6, tint=1.6)
    # ---- chimney smoke (animated) ----
    chx, chy, chz = 3.4, 5.6, mz-1.0
    scene.box(chx, chy, chz, 0.85, 1.6, 0.85, [brick]*6, tint=0.3)
    if t is not None:
        for i in range(9):
            age = (t*0.26 + i*0.111) % 1.0
            rise = age*7.0
            swx = math.sin(i*2.7 + t*0.8)*0.45*age
            swz = math.cos(i*1.9 + t*0.6)*0.4*age
            sz = 0.22 + age*0.72
            tint = 1.45 - age*0.75
            scene.box(chx + swx, chy+0.9 + rise, chz + swz, sz, sz*0.75, sz, [sb]*6, tint=tint)

    # ---------- colonnade arcs (left/right of plaza) ----------
    for side in (-1, 1):
        for i in range(6):
            px = side*(5.6 + i*0.12)
            pz = 3.4 - i*2.35
            scene.box(px, 1.35, pz, 0.95, 2.7, 0.95, [sb]*6, tint=0.88)
            scene.box(px, 2.85, pz, 1.25, 0.35, 1.25, [sb]*6, tint=1.05)
        # long beam over pillars
        scene.box(side*5.75, 3.25, -2.4, 0.7, 0.5, 13.6, [sb]*6, tint=0.78)

    # ---------- outer wall ring ----------
    for x in np.arange(-21, 22, 2.05):
        if abs(x) < 3.4: continue  # gate gap south
        scene.box(x, 0.75, 15.5, 1.95, 1.5, 1.0, [T('cobblestone')]*6, tint=0.92)
    for z in np.arange(-14, 15.5, 2.05):
        scene.box(-21, 0.75, z, 1.0, 1.5, 1.95, [T('cobblestone')]*6, tint=0.92)
        scene.box(21, 0.75, z, 1.0, 1.5, 1.95, [T('cobblestone')]*6, tint=0.92)

    # ---------- trees ----------
    spruce_positions = [(-10.5, 5.5), (10.5, 5.0), (-13.5, -1.0), (13.0, -1.5), (-9, -6.0), (9, -6.5),
                        (-16.5, 6.5), (16.5, 6.0), (-17.5, -6.5), (17.0, -7.5), (-9.5, 11.5), (9.5, 12.0)]
    for (x, z) in spruce_positions:
        sc.spruce_tree(scene, x, z, trunk_h=2.4, tiers=3, s=0.82)
    sc.oak_tree(scene, -13.5, 10.5, trunk_h=3.2, canopy=1.5)
    sc.oak_tree(scene, 14.5, 11.0, trunk_h=3.0, canopy=1.4)

    # ---------- distant hazy tower (silhouette) ----------
    scene.box(-19, 4.0, -30, 3.0, 8.0, 3.0, [sb]*6, tint=1.5)
    scene.box(-19, 8.6, -30, 1.9, 1.3, 1.9, [sb]*6, tint=1.65)

    # ---------- flower beds at colonnade ----------
    for side in (-1, 1):
        for i in range(5):
            scene.box(side*5.6, 0.32, 2.4 - i*2.35, 1.1, 0.64, 1.15, [T('stone_bricks')]*6, tint=0.75)
            scene.box(side*5.6, 0.72, 2.4 - i*2.35, 0.85, 0.28, 0.9, [T('leaves')]*6, tint=1.1)

def pedestal_row(scene, t, start_x=-7.0, step=2.0, z=9.0):
    """Line of stone pedestals with tiny players (S7/S9 foreground)."""
    skins = ['teal', 'orange', 'zack', 'green', 'cyan', 'pink', 'yellow', 'redcap']
    sb = T('stone_bricks')
    for i, sk in enumerate(skins):
        x = start_x + i*step
        bob = 0.03*math.sin(t*1.4 + i*1.7)
        scene.box(x, 0.42, z, 0.75, 0.84, 0.75, [sb]*6, tint=0.82)
        scene.box(x, 0.88, z, 0.6, 0.1, 0.6, [T('conveyor_stone')]*6, tint=0.9)
        rig.add_character(scene, (x, 0.93 + bob, z), (i*47) % 360 - 180, sk,
                          pose={'legL': 0.04, 'legR': -0.04, 'armL': 0.12, 'armR': -0.12}, scale=0.92)

# scattered pedestal players (S7/S9/S10): near-wall arc, matches spawn-map layout
_SCATTER = [(-13.5, 11.0, 15), (-9.5, 13.0, -10), (-6.0, 10.0, 30), (-2.2, 13.5, -25),
            (1.6, 10.2, 5), (5.2, 13.0, 45), (8.8, 10.5, -35), (12.5, 13.0, 20), (16.0, 11.0, -15)]
_SCATTER_SKINS = ['teal', 'orange', 'zack', 'green', 'cyan', 'pink', 'yellow', 'redcap', 'blackred']

def pedestal_scatter(scene, t, span=1.0, zbase=0.0, skins=None):
    import rig, math as m
    skins = skins or _SCATTER_SKINS
    sb = T('stone_bricks')
    for i, (x, z, ry) in enumerate(_SCATTER):
        if abs(x) > 17*span:  continue
        bob = 0.03*m.sin(t*1.3 + i*1.9)
        scene.box(x, 0.40, z + zbase, 0.78, 0.8, 0.78, [sb]*6, tint=0.8)
        scene.box(x, 0.85, z + zbase, 0.62, 0.12, 0.62, [T('conveyor_stone')]*6, tint=0.88)
        rig.add_character(scene, (x, 0.91 + bob, z + zbase), ry, skins[i % len(skins)],
                          pose={'legL': 0.03, 'legR': -0.03, 'armL': 0.10, 'armR': -0.10}, scale=0.92)

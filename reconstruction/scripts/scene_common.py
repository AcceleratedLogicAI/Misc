#!/usr/bin/env python3
"""Shared environment builders for the Minecraft world."""
import math
import vox

def T(name): return vox.tex_id(name, 'tex')
def S(name): return vox.tex_id(name, 'skins')

def grass_floor(scene, x0=-16, x1=16, z0=-16, z1=16, path=None, path_dir='x', path_w=2.4, y=-0.5):
    """Ground of grass blocks with optional dirt path along an axis."""
    gt, gs, dirt = T('grass_top'), T('grass_side'), T('dirt')
    sand = T('sand_path')
    for gx in range(x0, x1):
        for gz in range(z0, z1):
            is_path = False
            if path == 'x': is_path = abs(gz - (z0+z1)/2) < path_w/2
            elif path == 'z': is_path = abs(gx - (x0+x1)/2) < path_w/2
            top = sand if is_path else gt
            shade = 1.0 if (gx+gz) % 2 == 0 else 0.92
            scene.box(gx+0.5, y, gz+0.5, 1, 1, 1, [gs, gs, top, dirt, gs, gs], tint=shade)

def scatter_tufts(scene, n=40, x0=-12, x1=12, z0=-12, z1=12, seed=1):
    import numpy as np
    rng = np.random.default_rng(seed)
    g = T('grass_top')
    for _ in range(n):
        x = rng.uniform(x0, x1); z = rng.uniform(z0, z1)
        h = rng.uniform(0.3, 0.75)
        shade = rng.uniform(0.85, 1.35)
        scene.box(x, h/2, z, 0.32, h, 0.32, [g]*6, tint=shade)

def scatter_flowers(scene, n=12, x0=-12, x1=12, z0=-12, z1=12, seed=2):
    import numpy as np
    rng = np.random.default_rng(seed)
    fy, fr = T('flower_yellow'), T('flower_red')
    g = T('grass_top')
    for _ in range(n):
        x = rng.uniform(x0, x1); z = rng.uniform(z0, z1)
        scene.box(x, 0.35, z, 0.14, 0.7, 0.14, [g]*6, tint=1.1)
        scene.box(x, 0.75, z, 0.3, 0.18, 0.3, [fy if rng.random()<0.5 else fr]*6, tint=1.3)

def oak_tree(scene, x, z, trunk_h=3, canopy=2, s=1.0):
    log = T('log_side'); lt = T('log_top'); leaf = T('leaves')
    scene.box(x, trunk_h/2, z, 1.0*s, trunk_h, 1.0*s, [log, log, lt, lt, log, log])
    cy = trunk_h + canopy/2 - 0.2
    scene.box(x, cy, z, canopy*1.6*s, canopy*1.1, canopy*1.6*s, [leaf]*6, tint=1.0)
    scene.box(x, cy + canopy*0.8, z, canopy*1.1*s, canopy*0.7, canopy*1.1*s, [leaf]*6, tint=1.15)

def spruce_tree(scene, x, z, trunk_h=2, tiers=3, s=1.0):
    log = T('spruce_log_side'); leaf = T('spruce_leaves')
    scene.box(x, trunk_h/2, z, 0.9*s, trunk_h, 0.9*s, [log]*6)
    y = trunk_h - 0.3
    for i in range(tiers):
        w = ((tiers - i) * 1.0 + 0.7)*s
        scene.box(x, y + i*1.05*s, z, w, 1.15*s, w, [leaf]*6, tint=0.9+0.12*i)

def timber_house(scene, x, z, w=6, d=5, levels=2, yaw=0, facade='south', big=False):
    """Timber-frame building: stone base, plaster upper, brown roof. yaws: 0 (facing +z)."""
    sb = T('stone_bricks'); qu = T('quartz_block'); log = T('log_side')
    plank = T('planks'); brick = T('bricks'); cut = T('cut_sandstone')
    # stone base level
    scene.box(x, 0.85, z, w, 1.7, d, [sb]*6, ry=yaw)
    # plaster upper levels with timber frame
    for lvl in range(levels-1):
        y = 1.7 + lvl*1.5 + 0.75
        scene.box(x, y, z, w, 1.5, d, [qu]*6, ry=yaw, tint=1.05)
        # timber corner posts + beams (slightly larger thin boxes)
        for cx, cz in [(-w/2,-d/2),(w/2,-d/2),(-w/2,d/2),(w/2,d/2)]:
            scene.box(x+cx, y, z+cz, 0.36, 1.5, 0.36, [log]*6, ry=yaw, tint=0.5)
        scene.box(x, y+0.75, z, w+0.1, 0.3, d+0.1, [log]*6, ry=yaw, tint=0.55)
        # warm window on front face (+z local)
        win = T('quartz_block')
        wy = y + 0.1
        for wx in (-w*0.28, w*0.28):
            if yaw == 0:
                scene.box(x+wx, wy, z + d/2 + 0.06, 0.72, 0.85, 0.12, [win]*6, tint=1.9)
        if yaw == 0:
            scene.box(x, wy, z + d/2 + 0.06, 0.72, 0.85, 0.12, [win]*6, tint=1.9)
    # roof: stepped brick slabs
    top_y = 1.7 + (levels-1)*1.5
    rows = int(d*1.4)
    for i in range(rows):
        inset = i*0.32
        yy = top_y + 0.15 + i*0.42
        if inset*2 >= d: break
        scene.box(x, yy, z, w+1.2 - inset*0.4, 0.42, d - inset*1.1, [brick]*6, ry=yaw, tint=0.68)
    return

def stone_arch(scene, x, y, z, ry=0):
    sb = T('stone_bricks')
    # simple colonnade pillar
    scene.box(x, y+1.5, z, 0.9, 3.0, 0.9, [sb]*6, ry=ry, tint=0.9)
    scene.box(x, y+3.2, z, 1.2, 0.4, 1.2, [sb]*6, ry=ry, tint=1.05)

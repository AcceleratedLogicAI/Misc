"""The Hunger Games spawn arena (gameplay look) shared by shots 8, 9, 12, 13 and 14.

Layout (top view, centre C=(80, 80), ground top at y=G):
  * central village: tower with spire + timber-framed houses with dark roofs
  * colonnade ring (stone brick pillars + slab beams) r ~ 17
  * low stone-brick wall/planters ring r ~ 21, stone floor inside
  * pedestal ring r ~ 31 (players start on pedestals)
  * spruce forest outside, short grass everywhere, coarse dirt patches
"""
import math
import numpy as np
from engine.world import World, standard_blocks, make_env, blocky_clouds, add_color_block
from engine import textures as T
from engine.textures import hexc

C = 100
G = 12
RW = 27.0   # plaza wall radius
RC = 21.0   # colonnade radius
RP = 41.0   # pedestal ring radius

MC_PAL = {
    'grass_top': '#5f9d3f', 'tall_grass': '#5f9b3d', 'dirt': '#79553a', 'stone_bricks': '#7b7b7b',
    'smooth_stone': '#9e9e9e', 'cobble': '#7a7a7a', 'spruce_log': '#3b2a17', 'spruce_log_dark': '#2b1e10',
    'spruce_leaves': '#2f5b2a', 'spruce_planks': '#6b4e2f', 'spruce_planks_dark': '#4d3820', 'oak_log': '#6a5332',
    'oak_leaves': '#4f8a33', 'coarse_dirt': '#7a5a3e', 'roof': '#3d3330', 'quartz': '#d8d0c0', 'andesite': '#888889',
    'white': '#dcd6c8', 'path': '#9a7f50', 'glass_pane': '#b8d4e0', 'glass_frame': '#4d3820',
}


def build(seed=5):
    w = World(200, 80, 200)
    standard_blocks(w, MC_PAL)
    L = w.lib
    L.add_tex('stone_brick_floor', T.stone_bricks(hexc('#a3a3a3'), 70))
    L.add_block('floor', 1, 'stone_brick_floor')
    add_color_block(w, 'dark_oak', '#3e2b18', 0.10, 71)
    add_color_block(w, 'plaster', '#e2dccb', 0.03, 72)
    add_color_block(w, 'pedestal_top', '#8f8f8f', 0.05, 73)
    L.add_tex('chiseled', T.stone_bricks(hexc('#8a8a8a'), 74))
    L.add_block('chiseled', 1, 'chiseled')
    L.add_tex('azalea', T.leaves(hexc('#6a9a3a'), 75, hole=0.12))
    L.add_block('azalea', 2, 'azalea')
    add_color_block(w, 'blue_wool', '#2f3fa0', 0.05, 76)
    rng = np.random.default_rng(seed)

    # terrain
    w.fill(0, 200, 0, G - 3, 0, 200, 'stone')
    w.fill(0, 200, G - 3, G - 1, 0, 200, 'dirt')
    w.fill(0, 200, G - 1, G, 0, 200, 'grass')
    # gentle hills far away
    for _ in range(30):
        x, z = rng.integers(0, 200, 2)
        if math.hypot(x - C, z - C) > 70:
            r = rng.integers(5, 12)
            h = rng.integers(1, 4)
            for k in range(h):
                rr = r - 2 * k
                for dx in range(-rr, rr + 1):
                    for dz in range(-rr, rr + 1):
                        if dx * dx + dz * dz <= rr * rr:
                            w.set(x + dx, G + k, z + dz, 'grass')
    # coarse dirt patches and paths
    for _ in range(140):
        x, z = rng.integers(20, 180, 2)
        d = math.hypot(x - C, z - C)
        if RW + 1 < d < RP + 8:
            w.fill(x, x + rng.integers(1, 4), G - 1, G, z, z + rng.integers(1, 4), 'coarse_dirt')

    # plaza floor r<21
    for x in range(int(C - RW - 3), int(C + RW + 4)):
        for z in range(int(C - RW - 3), int(C + RW + 4)):
            d = math.hypot(x - C + 0.5, z - C + 0.5)
            if d < RW + 0.5:
                w.set(x, G - 1, z, 'floor' if rng.random() < 0.85 else 'smooth_stone')
            if RW - 0.5 <= d < RW + 0.6:
                # low wall with planters, gaps at four entrances
                ang = math.degrees(math.atan2(z - C, x - C)) % 90
                if not (ang < 10 or ang > 80):
                    w.set(x, G, z, 'stone_bricks')
                    w.set(x, G + 1, z, 'stone_bricks')
            if RW - 1.5 <= d < RW - 0.5:
                ang = math.degrees(math.atan2(z - C, x - C)) % 90
                if not (ang < 10 or ang > 80):
                    w.set(x, G, z, 'stone_bricks')
                    if rng.random() < 0.8:
                        w.set(x, G + 1, z, 'azalea')
    # entrance stairs (slabs) outward at 4 entrances
    for ang in (0, 90, 180, 270):
        a = math.radians(ang)
        for r in range(int(RW), int(RW) + 4):
            for t in range(-3, 4):
                x = int(round(C + r * math.cos(a) - t * math.sin(a)))
                z = int(round(C + r * math.sin(a) + t * math.cos(a)))
                w.set(x, G - 1, z, 'smooth_stone')
                if r == int(RW) + 1:
                    w.set(x, G, z, 'stone_slab')

    # colonnade ring r~17: pillars every ~4 blocks, beams on top
    R = RC
    n = 32
    for k in range(n):
        a = 2 * math.pi * k / n
        x = int(round(C + R * math.cos(a)))
        z = int(round(C + R * math.sin(a)))
        w.fill(x, x + 1, G, G + 5, z, z + 1, 'stone_bricks')
        w.set(x, G, z, 'chiseled')
    for k in range(720):
        a = 2 * math.pi * k / 720
        for rr in (R - 0.6, R, R + 0.6):
            x = int(round(C + rr * math.cos(a)))
            z = int(round(C + rr * math.sin(a)))
            w.set(x, G + 5, z, 'stone_bricks')
            w.set(x, G + 6, z, 'stone_slab')

    # central buildings
    def house(x0, z0, sx, sz, h, roof_h, axis='x'):
        w.fill(x0, x0 + sx, G, G + 1, z0, z0 + sz, 'stone_bricks')
        w.fill(x0, x0 + sx, G + 1, G + h, z0, z0 + sz, 'plaster')
        # timber frame
        for x in range(x0, x0 + sx, 3):
            w.fill(x, x + 1, G + 1, G + h, z0, z0 + 1, 'dark_oak')
            w.fill(x, x + 1, G + 1, G + h, z0 + sz - 1, z0 + sz, 'dark_oak')
        for z in range(z0, z0 + sz, 3):
            w.fill(x0, x0 + 1, G + 1, G + h, z, z + 1, 'dark_oak')
            w.fill(x0 + sx - 1, x0 + sx, G + 1, G + h, z, z + 1, 'dark_oak')
        w.fill(x0, x0 + sx, G + h - 1, G + h, z0, z0 + sz, 'dark_oak')
        # windows
        for x in range(x0 + 1, x0 + sx - 1, 3):
            w.fill(x, x + 1, G + 3, G + 5, z0, z0 + 1, 'glass')
            w.fill(x, x + 1, G + 3, G + 5, z0 + sz - 1, z0 + sz, 'glass')
        # gable roof
        for k in range(roof_h):
            if axis == 'x':
                w.fill(x0 - 1, x0 + sx + 1, G + h + k, G + h + k + 1, z0 - 1 + k, z0 + sz + 1 - k, 'roof')
                w.fill(x0, x0 + sx, G + h + k, G + h + k + 1, z0 + k, z0 + sz - k, 'plaster' if k < roof_h - 1 else 'roof')
            else:
                w.fill(x0 - 1 + k, x0 + sx + 1 - k, G + h + k, G + h + k + 1, z0 - 1, z0 + sz + 1, 'roof')
                w.fill(x0 + k, x0 + sx - k, G + h + k, G + h + k + 1, z0, z0 + sz, 'plaster' if k < roof_h - 1 else 'roof')

    house(C - 16, C - 8, 11, 15, 8, 7, 'x')
    house(C + 5, C - 9, 11, 16, 9, 7, 'x')
    house(C - 8, C + 5, 15, 10, 7, 6, 'z')
    house(C - 7, C - 17, 13, 9, 7, 5, 'z')
    house(C + 4, C + 8, 10, 9, 6, 5, 'x')
    # tower with spire
    tx, tz = C - 1, C - 1
    w.fill(tx - 3, tx + 4, G, G + 26, tz - 3, tz + 4, 'stone_bricks')
    w.fill(tx - 3, tx + 4, G + 18, G + 26, tz - 3, tz + 4, 'plaster')
    for k in range(-3, 4, 3):
        w.fill(tx + k, tx + k + 1, G + 18, G + 26, tz - 3, tz - 2, 'dark_oak')
        w.fill(tx + k, tx + k + 1, G + 18, G + 26, tz + 3, tz + 4, 'dark_oak')
    w.fill(tx - 1, tx + 2, G + 21, G + 24, tz - 4, tz - 3, 'glass')
    w.fill(tx - 4, tx + 5, G + 26, G + 27, tz - 4, tz + 5, 'dark_oak')
    for k in range(12):
        r = max(0, 4 - k // 3)
        w.fill(tx - r, tx + r + 1, G + 27 + k, G + 28 + k, tz - r, tz + r + 1, 'roof')
    w.fill(tx, tx + 1, G + 39, G + 44, tz, tz + 1, 'roof')
    # second smaller spire
    sx_, sz_ = C + 7, C + 2
    w.fill(sx_ - 2, sx_ + 3, G + 8, G + 15, sz_ - 2, sz_ + 3, 'plaster')
    for k in range(7):
        r = max(0, 3 - k // 2)
        w.fill(sx_ - r, sx_ + r + 1, G + 15 + k, G + 16 + k, sz_ - r, sz_ + r + 1, 'roof')
    # blue awning/market
    w.fill(C - 12, C - 6, G + 3, G + 4, C + 5, C + 10, 'blue_wool')

    # pedestals ring r ~ 30.5 (24 pedestals)
    peds = []
    for k in range(32):
        a = 2 * math.pi * (k + 0.5) / 32
        x = int(round(C + RP * math.cos(a)))
        z = int(round(C + RP * math.sin(a)))
        w.set(x, G, z, 'chiseled')
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            w.set(x + dx, G, z + dz, 'stone_slab')
        peds.append((x + 0.5, G + 1, z + 0.5, a))

    # spruce trees
    trees = []
    for _ in range(700):
        x, z = rng.uniform(4, 196, 2)
        d = math.hypot(x - C, z - C)
        if d < RP + 4:
            continue
        ang = math.degrees(math.atan2(z - C, x - C)) % 360
        if 105 < ang < 128 and d < 75:   # sight line of the wide establishing shot
            continue
        p = 0.35 if d < RP + 10 else 0.9
        if rng.random() > p:
            continue
        ok = all((x - tx_) ** 2 + (z - tz_) ** 2 > 16 for tx_, tz_ in trees)
        if not ok:
            continue
        trees.append((x, z))
        h = int(rng.integers(11, 20))
        w.spruce(int(x), G, int(z), h=h, rmax=3 if h > 12 else 2)
    for k in range(12):
        a = 2 * math.pi * (k + 0.25) / 12
        x, z = C + (RW + 6) * math.cos(a), C + (RW + 6) * math.sin(a)
        if abs(math.degrees(a) - 95.6) < 16:
            continue
        trees.append((x, z))
        w.spruce(int(x), G, int(z), h=int(rng.integers(14, 20)), rmax=3)
    # a few trees inside the plaza planters (oak-ish with azalea)
    for (x, z) in [(C + 17, C - 11), (C - 18, C + 12), (C + 12, C + 17), (C - 12, C - 18)]:
        w.oak(x, G, z, h=6, log='oak_log', leaf='oak_leaves', r=2)
    # short grass
    for _ in range(12000):
        x, z = rng.integers(2, 198, 2)
        d = math.hypot(x - C, z - C)
        if d > RW + 1.5 and w.get(x, G, z) == 0 and w.get(x, G - 1, z) == L['grass']:
            w.set(x, G, z, 'tall_grass')

    clouds = blocky_clouds(48, 0.28, seed=11, smooth=4)
    env = make_env(sun_dir=(0.3, 0.9, 0.2), sun_col=(0.0, 0.0, 0.0), amb=(1.0, 1.0, 1.0),
                   face=(1.0, 0.62, 0.82, 0.5), horizon='#aec8f4', zenith='#7299ec', sky_exp=0.45,
                   fog=(0.012, '#b4cbee', 45.0), clouds=clouds,
                   cloud_params=[G + 110, 12.0, 0, 0, 0.92, 1.0, 1.0, 1.0, 0.08], shadows=0.0, ao=0.55, maxdist=260)
    return w, env, peds

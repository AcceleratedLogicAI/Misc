"""Shots 2-13: forest, village, house, courtyard, map, aerial, gameplay."""
import math
import numpy as np

import mc
from shots import (lerp, clamp01, ease_io, ramp, wall_building, castle_tower,
                   hedgerow, scatter_plants, conifer, broadleaf, big_tree, FPS)


# ---------------------------------------------------------------- helpers
def tile_ground(S, x0, x1, z0, z1, tex='grass_top', seed=0, tint=None, var=0.03):
    A = S.A
    rng = np.random.default_rng(seed)
    for i in range(int(x1 - x0)):
        for k in range(int(z1 - z0)):
            cx, cz = x0 + i + 0.5, z0 + k + 0.5
            sh = S.shade_for_normal((0, 1, 0), 1.0 + rng.normal(0, var), tint)
            S.quad([cx - .5, 0, cz + .5], [cx + .5, 0, cz + .5],
                   [cx + .5, 0, cz - .5], [cx - .5, 0, cz - .5], A[tex], sh)


def grass_field(S, x0, x1, z0, z1, seed=0, tint=None, path=None):
    A = S.A
    rng = np.random.default_rng(seed)
    for i in range(int(x1 - x0)):
        for k in range(int(z1 - z0)):
            cx, cz = x0 + i + 0.5, z0 + k + 0.5
            tex = 'grass_top'
            if path is not None and path(cx, cz):
                tex = 'terracotta'
            sh = S.shade_for_normal((0, 1, 0), 1.0 + rng.normal(0, 0.04), tint)
            S.quad([cx - .5, 0, cz + .5], [cx + .5, 0, cz + .5],
                   [cx + .5, 0, cz - .5], [cx - .5, 0, cz - .5], A[tex], sh)


def stone_wall(S, x0, x1, z, h=4.0, tint=None, y=0.0, tex='stonebrick', crenel=True):
    A = S.A
    S.box([(x0 + x1) / 2, y + h / 2, z], [x1 - x0, h, 1.0], A[tex], tint=tint)
    if crenel:
        n = int((x1 - x0) / 1.5)
        for i in range(n):
            bx = x0 + (i + 0.5) * (x1 - x0) / n
            S.box([bx, y + h + 0.4, z], [(x1 - x0) / n * 0.6, 0.8, 1.0], A[tex], tint=tint)


def spruce_forest(S, x0, x1, z0, z1, n=14, seed=0, hmin=8, hmax=15, tint=None):
    rng = np.random.default_rng(seed)
    for _ in range(n):
        x = rng.uniform(x0, x1)
        z = rng.uniform(z0, z1)
        conifer(S, x, z, h=rng.uniform(hmin, hmax), tint=tint)


# ==================================================================== SHOT 2
# 11.7 - 15.9 : forest path in front of castle, purple knight walking up
def shot2(S, f):
    t = f / FPS
    p = clamp01((t - 11.7) / 4.2)
    cam = dict(px=lerp(-0.6, 0.4, p), py=2.05, pz=lerp(3.0, 1.4, p),
               yaw=lerp(-2.0, 1.0, p), pitch=lerp(-1.0, -2.0, p), fov=67, near=0.05)
    S.begin(**cam)
    if S.static is None:
        A = S.A
        S.sky['top'] = (0.40, 0.66, 0.90)
        S.sky['bot'] = (0.74, 0.88, 0.95)
        S.fog = dict(r=0.78, g=0.87, b=0.93, start=40, end=160)
        S.ambient = 0.95
        S.diffuse = 0.32
        S.light_color = np.array([1.0, 0.98, 0.92])
        grass_field(S, -34, 34, -40, 8, seed=3,
                    path=lambda x, z: abs(x - 1.2 + 0.15 * z) < 2.2)
        # sandy path edge
        grass_field(S, -2.0, 5.0, -46, -14, seed=4)
        # castle wall behind
        stone_wall(S, -22, 22, -34, h=7.0, tint=(0.92, 0.94, 0.98))
        S.box([-6, 9.0, -40], [16, 8, 3], A['stonebrick'], tint=(0.95, 0.96, 1.0))
        for (tx, tz, r, h) in [(-14, -38, 1.6, 15), (14, -40, 1.8, 17)]:
            castle_tower(S, tx, tz, r, h, tint=(1.0, 1.0, 1.0))
        # crenellations visible above path
        for i in np.arange(-20, 20, 2.0):
            S.box([i, 8.0, -33.5], [1.6, 1.2, 1.2], A['stonebrick'], tint=(0.9, 0.92, 0.96))
        # trees
        for (tx, tz, hh) in [(-6.0, -18.0, 14), (-13.0, -22.0, 16), (8.0, -20.0, 15),
                             (14.0, -26.0, 17), (-18.0, -30.0, 13), (3.0, -30.0, 12),
                             (-10.0, -12.0, 10), (12.0, -14.0, 11)]:
            conifer(S, tx, tz, h=hh, tint=(0.95, 1.0, 0.95))
        broadleaf(S, -4.0, -12.0, h=9.0)
        # huge trunk right foreground
        S.box([7.0, 8.0, -6.5], [2.2, 16.0, 2.2], A['log'])
        # light beam
        S.box([-0.5, 10.0, -24.0], [0.55, 20.0, 0.55], A['white'], flags=mc.F_ADD, alpha=26)
        # plants, flowers, crate
        scatter_plants(S, -18, 18, -22, 2, n=90, seed=21, h=1.5, tint=(1.0, 1.0, 0.9))
        for (px, pz) in [(-3.0, -6.0), (2.0, -9.0), (5.5, -4.0)]:
            S.box([px, 0.35, pz], [0.8, 0.7, 0.8], A['flowers'], flags=mc.F_ALPHATEST)
        S.box([-5.5, 0.55, -8.0], [1.2, 1.1, 1.2], A['planks'])
        S.box([-5.5, 1.15, -8.0], [1.26, 0.14, 1.26], A['log'])
        mc.clouds(S, y=44, count=16, spread=170, seed=8)
        S.freeze()
        S.begin(**cam)
    # purple knight walking toward camera
    ph = t * 4.2
    walk = math.sin(ph) * 0.55
    bob = abs(math.cos(ph)) * 0.06
    mc.character(S, 'purpleking', (0.6, bob, -7.0 + p * 1.2), yaw=178, scale=1.6,
                 pose=dict(leg_l=walk, leg_r=-walk, arm_l=-walk * 0.7, arm_r=walk * 0.7))
    mc.held_item(S, 'purpleking', item='sword_diamond',
                 pos=(0.6 + 0.55, 1.1, -7.0 + p * 1.2), yaw=178, scale=1.5)
    mc.character(S, 'shadow', (-4.5, 0, -16.0), yaw=150, scale=1.5,
                 pose=dict(leg_l=walk * .5, leg_r=-walk * .5))


# ==================================================================== SHOT 3
# 15.9 - 17.1 : doorway close-up, clown at the door
def shot3(S, f):
    t = f / FPS
    p = clamp01((t - 15.9) / 1.2)
    cam = dict(px=lerp(-0.2, 0.1, p), py=1.95, pz=lerp(6.4, 5.6, p),
               yaw=lerp(0.5, -0.5, p), pitch=lerp(-0.5, 0.6, p), fov=64, near=0.05)
    S.begin(**cam)
    if S.static is None:
        A = S.A
        S.sky['top'] = (0.36, 0.64, 0.90)
        S.sky['bot'] = (0.70, 0.85, 0.95)
        S.fog = dict(r=0.8, g=0.88, b=0.94, start=40, end=140)
        S.ambient = 0.94
        S.diffuse = 0.32
        S.light_color = np.array([1.0, 0.96, 0.90])
        tile_ground(S, -18, 18, -20, 10, 'stone', seed=5, tint=(0.95, 0.97, 1.05))
        # house facade: white plaster + timber + big door
        S.box([0, 3.6, -4.0], [14, 7.2, 3.0], A['quartz'], tint=(0.86, 0.86, 0.88))
        S.box([0, 1.2, -2.4], [14, 1.6, 0.4], A['stonebrick'], tint=(0.85, 0.9, 1.0))
        S.box([0, 7.6, -3.0], [15, 1.2, 4.4], A['planks'], tint=(1.0, 0.86, 0.72))
        for bx in (-5.6, -3.2, 3.2, 5.6):
            S.box([bx, 3.8, -2.4], [0.7, 7.6, 0.8], A['log'], tint=(1.05, 0.86, 0.7))
        # door
        S.box([0.1, 1.65, -2.35], [2.8, 3.4, 0.25], A['planks_pale'], tint=(1.05, 1.02, 0.95))
        S.box([0.1, 2.95, -2.2], [1.9, 1.2, 0.07], A['window'])
        S.box([0.1, 1.30, -2.2], [1.9, 1.5, 0.07], A['window'])
        S.box([1.35, 1.5, -2.2], [0.12, 0.12, 0.12], A['gold'])
        # windows on facade
        for wx in (-3.8, 3.8):
            S.box([wx, 2.7, -2.42], [1.9, 1.7, 0.1], A['window'])
            S.box([wx, 5.1, -2.42], [1.9, 1.6, 0.1], A['window'])
        # chest on the left
        S.box([-4.6, 0.45, -1.2], [1.1, 0.9, 1.0], A['planks'], tint=(1.1, 0.9, 0.7))
        S.box([-4.6, 0.95, -1.2], [1.16, 0.12, 1.06], A['log'])
        # stone/wood porch
        S.box([0, 0.15, -0.6], [7, 0.3, 2.4], A['stone'], tint=(0.9, 0.95, 1.05))
        S.box([3.6, 0.5, -0.2], [1.4, 1.0, 1.4], A['grass_top'])
        # plants
        scatter_plants(S, -8, 8, -1.0, 4.0, n=18, seed=31, h=1.1, tint=(1.0, 1.0, 0.8))
        # trees left
        broadleaf(S, -8.5, -6.0, h=11.0)
        mc.clouds(S, y=44, count=12, spread=170, seed=9)
        S.freeze()
        S.begin(**cam)
    ph = t * 2.0
    mc.character(S, 'clown', (0.2, 0, -1.4), yaw=182, scale=1.30,
                 pose=dict(leg_l=0.12, leg_r=-0.12, arm_l=0.2, arm_r=-0.2))


# ==================================================================== SHOT 4/5
# 17.1 - 20.2 : wide shot of the big timber house / courtyard
def shot4(S, f):
    t = f / FPS
    p = clamp01((t - 17.1) / 3.1)
    cam = dict(px=lerp(-3.0, 1.5, p), py=lerp(6.0, 4.4, p), pz=lerp(22.0, 17.0, p),
               yaw=lerp(3.0, -1.0, p), pitch=lerp(-3.0, -1.0, p), fov=64, near=0.05)
    S.begin(**cam)
    if S.static is None:
        A = S.A
        S.sky['top'] = (0.36, 0.62, 0.92)
        S.sky['bot'] = (0.78, 0.90, 0.97)
        S.fog = dict(r=0.82, g=0.90, b=0.96, start=60, end=200)
        S.ambient = 0.95
        S.diffuse = 0.30
        S.light_color = np.array([1.0, 0.98, 0.94])
        grass_field(S, -60, 60, -10, 40, seed=6)
        # wheat field in front
        for i in range(-26, 26, 2):
            for k in range(10, 20):
                if abs(i) < 24:
                    S.box([i, 0.55, k], [1.9, 1.1, 1.0], A['wheat'], flags=mc.F_ALPHATEST,
                          tint=(1.0, 1.0, 0.85))
        # main house (asian style)
        S.box([0, 4.0, 0], [22, 8.0, 12], A['quartz'], tint=(1.02, 1.0, 0.96))
        S.box([0, 1.4, 0], [22.2, 2.8, 12.2], A['planks'], tint=(1.0, 0.86, 0.7))
        for bx in np.arange(-10, 11, 2.0):
            S.box([bx, 6.8, -6.1], [0.35, 5.6, 0.35], A['log'], tint=(1.0, 0.85, 0.7))
        # windows
        for wx in np.arange(-9, 10, 2.6):
            S.box([wx, 4.6, -6.05], [1.9, 2.6, 0.16], A['glass'], flags=mc.F_BLEND, alpha=235)
        # roof (dark tiles, tiered)
        S.box([0, 8.6, 0], [25, 1.2, 14.5], A['roof_dark'])
        S.box([0, 9.9, 0], [22, 1.4, 12.0], A['roof_dark'])
        S.box([0, 11.2, 0], [18, 1.2, 9.0], A['roof_dark'])
        S.box([0, 12.3, 0], [13, 1.0, 6.0], A['roof_dark'])
        # walls/garden
        for i in np.arange(-30, 31, 2.0):
            S.box([i, 0.6, 12.0], [1.9, 1.2, 1.0], A['stonebrick'], tint=(1.05, 1.05, 1.02))
        for (tx, tz, hh) in [(-16, 6, 13), (16, 4, 14), (-11, 14, 11), (13, 15, 12),
                             (-22, 10, 12), (22, 9, 13)]:
            conifer(S, tx, tz, h=hh, tint=(0.95, 1.0, 0.95))
        # characters in garden
        S.freeze()
        S.begin(**cam)
    for (skin, x, z, yaw) in [('trader', -5.0, 8.0, 170), ('kingwhite', 6.0, 9.0, 190),
                              ('enderman', -9.0, 11.0, 175)]:
        mc.character(S, skin, (x, 0, z), yaw=yaw, scale=1.2)


# ==================================================================== SHOT 6
# 20.2 - 26.1 : castle courtyard, archway, fight
def shot6(S, f):
    t = f / FPS
    p = clamp01((t - 20.2) / 5.9)
    cam = dict(px=lerp(-1.2, 0.8, p), py=2.1, pz=lerp(6.0, 4.6, p),
               yaw=lerp(2.0, -1.5, p), pitch=lerp(-1.0, -1.6, p), fov=66, near=0.05)
    S.begin(**cam)
    if S.static is None:
        A = S.A
        S.sky['top'] = (0.40, 0.66, 0.90)
        S.sky['bot'] = (0.76, 0.88, 0.96)
        S.fog = dict(r=0.8, g=0.88, b=0.94, start=30, end=120)
        S.ambient = 0.74
        S.diffuse = 0.30
        S.light_color = np.array([1.0, 0.93, 0.82])
        # checkered stone floor
        rng = np.random.default_rng(9)
        for i in range(-24, 24):
            for k in range(-24, 14):
                cx, cz = i + 0.5, k + 0.5
                tex = 'stone' if (i + k) % 2 == 0 else 'stonebrick'
                sh = S.shade_for_normal((0, 1, 0), 0.95 + rng.normal(0, 0.02))
                S.quad([cx - .5, 0, cz + .5], [cx + .5, 0, cz + .5],
                       [cx + .5, 0, cz - .5], [cx - .5, 0, cz - .5], A[tex], sh)
        # walls
        S.box([0, 5.0, -14.0], [40, 10.0, 2.0], A['cobble'], tint=(0.72, 0.74, 0.82))
        S.box([-14.0, 5.0, -4.0], [2.0, 10.0, 24.0], A['cobble'], tint=(0.74, 0.76, 0.84))
        S.box([14.0, 5.0, -4.0], [2.0, 10.0, 24.0], A['bricks'], tint=(1.0, 0.9, 0.85))
        # archway
        S.box([0, 2.0, -13.0], [7.0, 4.0, 1.2], A['terracotta_tile'], tint=(0.92, 0.88, 0.85))
        S.box([-3.4, 4.6, -13.0], [1.4, 5.2, 1.3], A['terracotta'], tint=(0.9, 0.86, 0.84))
        S.box([3.4, 4.6, -13.0], [1.4, 5.2, 1.3], A['terracotta'], tint=(0.9, 0.86, 0.84))
        S.box([0, 7.3, -13.0], [8.2, 1.4, 1.4], A['terracotta'], tint=(0.9, 0.86, 0.84))
        # central pillar
        S.box([1.5, 2.6, -6.0], [3.2, 5.2, 2.4], A['terracotta'], tint=(1.02, 0.96, 0.9))
        S.box([1.5, 5.4, -6.0], [3.6, 0.5, 2.8], A['stonebrick'], tint=(0.9, 0.9, 0.92))
        # dark timber upper wall
        S.box([0, 9.0, -8.0], [26, 4.0, 1.6], A['planks_dark'], tint=(0.55, 0.55, 0.6))
        # door + crates
        S.box([-5.0, 1.1, -12.2], [2.0, 2.2, 0.3], A['planks_dark'], tint=(0.7, 0.65, 0.6))
        S.box([-6.5, 0.4, -9.0], [1.4, 0.8, 1.2], A['planks_dark'])
        S.box([9.0, 0.4, -9.5], [1.6, 0.8, 1.2], A['planks_dark'])
        # sky glimpse / distant greenery over the wall
        S.box([0, 12.0, -26], [60, 8.0, 3], A['leaves_dark'], flags=mc.F_ALPHATEST,
              tint=(0.95, 1.0, 0.95))
        S.freeze()
        S.begin(**cam)
    ph = t * 5.0
    sw = math.sin(ph)
    mc.character(S, 'kingwhite', (-4.2 + 0.3 * sw, 0, -6.5), yaw=70, scale=1.62,
                 pose=dict(arm_r=-1.1 + 0.5 * sw, arm_l=0.2, leg_l=0.2 * sw, leg_r=-0.2 * sw))
    mc.held_item(S, 'kingwhite', item='sword_iron', pos=(-3.5, 1.15, -6.2), yaw=70, scale=1.4,
                 raise_=20)
    mc.character(S, 'enderman', (3.6, 0, -7.5), yaw=-70, scale=1.66,
                 pose=dict(arm_r=-1.0, arm_l=0.3, leg_l=-0.2 * sw, leg_r=0.2 * sw))
    mc.held_item(S, 'enderman', item='sword_dark', pos=(3.0, 1.2, -7.2), yaw=-70, scale=1.5)


# ==================================================================== SHOT 7
# 26.1 - 33.4 : framed map on a wooden wall
def shot7(S, f):
    t = f / FPS
    p = clamp01((t - 26.1) / 7.3)
    cam = dict(px=lerp(-0.5, 0.5, p), py=2.0, pz=lerp(7.4, 6.6, p),
               yaw=lerp(0.8, -0.8, p), pitch=-1.0, fov=62, near=0.05)
    S.begin(**cam)
    if S.static is None:
        A = S.A
        S.sky['top'] = (0.2, 0.16, 0.12)
        S.sky['bot'] = (0.28, 0.2, 0.14)
        S.fog = dict(r=0.3, g=0.22, b=0.15, start=20, end=60)
        S.ambient = 1.0
        S.diffuse = 0.15
        S.light_color = np.array([1.0, 0.92, 0.82])
        # plank wall filling the view
        for i in range(-22, 22):
            for k in range(-8, 8):
                S.box([i + 0.5, 2.4 + k * 0.9, -1.5], [1.02, 0.9, 0.5], A['planks'],
                      tint=(1.05, 0.92, 0.76))
        # frame + map
        S.box([0, 2.05, -1.05], [6.4, 4.6, 0.2], A['planks_dark'], tint=(1.0, 0.9, 0.75))
        S.box([0, 2.05, -0.92], [5.6, 3.8, 0.16], A['map_wall'], tint=(1.0, 1.0, 1.0))
        S.box([0, 2.05, -0.88], [5.5, 3.7, 0.1], A['map_wall'], tint=(1.0, 1.0, 1.0))
        S.freeze()
        S.begin(**cam)
    # map canvas drawn as overlay instead (texture detail) -> nothing per frame


# ==================================================================== SHOT 8
# 33.4 - 37.9 : aerial view of the village
def shot8(S, f):
    t = f / FPS
    p = clamp01((t - 33.4) / 4.5)
    cam = dict(px=lerp(0.0, 1.5, p), py=lerp(38.0, 35.0, p), pz=lerp(78.0, 72.0, p),
               yaw=lerp(1.0, -1.0, p), pitch=lerp(-25.0, -24.0, p), fov=60, near=0.05)
    S.begin(**cam)
    if S.static is None:
        A = S.A
        S.sky['top'] = (0.42, 0.68, 0.95)
        S.sky['bot'] = (0.80, 0.91, 0.99)
        S.fog = dict(r=0.82, g=0.90, b=0.98, start=90, end=320)
        S.ambient = 0.98
        S.diffuse = 0.26
        S.light_color = np.array([1.0, 0.99, 0.96])
        grass_field(S, -70, 70, -20, 70, seed=8,
                    path=lambda x, z: (abs(x - 18 * math.sin(z * 0.055)) < 2.0) or (abs(z - 4) < 1.6))
        # perimeter walls with towers
        stone_wall(S, -46, 46, -6, h=3.0, tint=(1.0, 1.0, 1.05), crenel=False)
        stone_wall(S, -46, 46, 40, h=3.0, tint=(1.0, 1.0, 1.05), crenel=False)
        for x0 in (-46, 46):
            stone_wall(S, x0, x0 + 1, -6, h=3.0, crenel=False)
        for (tx, tz, r, hh) in [(-30, 34, 2.2, 20), (-20, 34, 1.8, 16), (26, 36, 2.0, 18),
                                (36, 30, 1.6, 14), (10, 38, 1.7, 15)]:
            castle_tower(S, tx, tz, r, hh, tint=(1.02, 1.0, 0.98))
        # main keep
        S.box([0, 7.0, 10], [16, 14, 14], A['planks'], tint=(1.0, 0.88, 0.74))
        S.box([0, 7.0, 10], [16.4, 14.4, 14.4], A['planks'], tint=(1.0, 0.9, 0.78)) if False else None
        for bx in np.arange(-8, 9, 2.0):
            S.box([bx, 7.0, 2.9], [0.4, 14, 0.4], A['log'])
        S.box([0, 15.0, 10], [13, 2.0, 11], A['roof_dark'])
        S.box([0, 16.6, 10], [9, 1.6, 8], A['roof_dark'])
        # tall spired tower
        S.box([2, 19.0, 12], [3.0, 14, 3.0], A['planks_dark'], tint=(1.05, 0.95, 0.85))
        S.box([2, 26.2, 12], [2.4, 3.4, 2.4], A['roof_dark'])
        S.box([2, 28.4, 12], [1.5, 1.8, 1.5], A['roof_dark'])
        S.box([2, 29.8, 12], [0.5, 1.8, 0.5], A['black'])
        # secondary houses
        for (hx, hz, hw, hd, hh) in [(-22, 6, 10, 8, 8), (20, 2, 12, 9, 9), (-14, 22, 9, 9, 7),
                                     (26, 20, 10, 8, 8), (-32, 16, 8, 7, 6), (14, 26, 9, 8, 7)]:
            S.box([hx, hh / 2, hz], [hw, hh, hd], A['planks'], tint=(1.0, 0.88, 0.75))
            S.box([hx, hh + 0.6, hz], [hw + 1.0, 1.2, hd + 1.0], A['roof_dark'])
            for bx in np.arange(hx - hw / 2, hx + hw / 2, 2.0):
                S.box([bx, hh * 0.5, hz - hd / 2 - 0.1], [0.35, hh, 0.35], A['log'])
        # spruce trees
        spruce_forest(S, -44, 44, -4, 40, n=42, seed=12, hmin=9, hmax=18, tint=(0.95, 1.0, 0.95))
        # stone plaza in front of keep
        for i in range(-10, 11):
            for k in range(2, 8):
                S.quad([i - .5, 0.02, k + .5], [i + .5, 0.02, k + .5],
                       [i + .5, 0.02, k - .5], [i - .5, 0.02, k - .5], A['stonebrick'],
                       S.shade_for_normal((0, 1, 0), 1.0))
        mc.clouds(S, y=64, count=22, spread=240, seed=14)
        S.freeze()
        S.begin(**cam)
    # tiny characters in the meadow
    for i, (sk, x, z) in enumerate([('cyan', -14, 26), ('clown', -10, 27), ('purpleking', -6, 26),
                                    ('redbaron', 0, 27), ('kingwhite', 6, 26), ('trader', 12, 27)]):
        mc.character(S, sk, (x, 0, z), yaw=180 + i * 6, scale=1.0)

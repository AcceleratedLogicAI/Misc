"""Shots 9-13: Minecraft gameplay section (37.9 - 60.2s)."""
import math
import numpy as np

import mc
from shots import (lerp, clamp01, ease_io, ramp, conifer, broadleaf, scatter_plants,
                   hedgerow, FPS)
from shots_part2 import grass_field, stone_wall, spruce_forest, tile_ground


def _forest_ground(S, seed=0, path=True):
    grass_field(S, -34, 34, -40, 10, seed=seed,
                path=(lambda x, z: abs(x + 8 - 3 * math.sin(z * 0.2)) < 2.4) if path else None)


# ==================================================================== SHOT 9
# 37.9 - 39.8 : forest gameplay, third person player
def shot9(S, f):
    t = f / FPS
    p = clamp01((t - 37.9) / 1.9)
    cam = dict(px=lerp(-1.0, 0.2, p), py=2.6, pz=lerp(6.0, 3.4, p),
               yaw=lerp(6.0, 2.0, p), pitch=lerp(-6.0, -4.0, p), fov=70, near=0.05)
    S.begin(**cam)
    if S.static is None:
        A = S.A
        S.sky['top'] = (0.26, 0.44, 0.72)
        S.sky['bot'] = (0.52, 0.68, 0.84)
        S.fog = dict(r=0.38, g=0.50, b=0.58, start=20, end=95)
        S.ambient = 0.78
        S.diffuse = 0.30
        S.light_color = np.array([0.95, 0.95, 1.0])
        _forest_ground(S, seed=11)
        for (tx, tz, hh) in [(-9, -8, 16), (-3, -14, 18), (6, -6, 20), (12, -16, 17),
                             (-14, -18, 15), (2, -22, 19), (16, -26, 16), (-20, -10, 14)]:
            conifer(S, tx, tz, h=hh, tint=(0.9, 0.95, 0.9))
        broadleaf(S, -6.0, -5.0, h=13.0, leaf='leaves_dark')
        S.box([5.5, 9.0, -3.0], [3.0, 18.0, 3.0], A['log'])
        scatter_plants(S, -20, 20, -24, 4, n=120, seed=41, h=0.9, tint=(0.9, 1.0, 0.9))
        S.freeze()
        S.begin(**cam)
    mc.character(S, 'cyan', (0.3, 0, -3.4), yaw=200, scale=1.45,
                 pose=dict(arm_l=0.2, arm_r=-0.3, leg_l=0.1, leg_r=-0.1))


# ==================================================================== SHOT 10
# 39.8 - 51.1 : gameplay montage with difficulty cards
def shot10_env(S, variant=0):
    A = S.A
    S.ambient = 0.80
    S.diffuse = 0.26
    S.light_color = np.array([0.95, 0.96, 1.0])
    if variant == 0:
        S.sky['top'] = (0.30, 0.48, 0.76)
        S.sky['bot'] = (0.56, 0.72, 0.88)
        S.fog = dict(r=0.42, g=0.54, b=0.62, start=18, end=85)
    _forest_ground(S, seed=13)
    for (tx, tz, hh) in [(-8, -9, 17), (5, -7, 19), (11, -15, 16), (-15, -16, 15),
                         (0, -20, 18), (18, -24, 17)]:
        conifer(S, tx, tz, h=hh, tint=(0.92, 0.96, 0.92))
    S.box([7.0, 9.0, -4.0], [3.2, 18.0, 3.2], A['log'])
    S.box([-11.0, 7.0, -12.0], [2.4, 14.0, 2.4], A['log'])
    scatter_plants(S, -18, 18, -22, 2, n=100, seed=44, h=0.9, tint=(0.9, 1.0, 0.9))
    # background village + ruins for depth
    for (hx, hz, hw, hd, hh) in [(-12, -30, 9, 7, 8), (2, -34, 12, 8, 9), (16, -31, 8, 7, 7)]:
        S.box([hx, hh / 2, hz], [hw, hh, hd], A['planks'], tint=(1.0, 0.9, 0.8))
        S.box([hx, hh + 0.7, hz], [hw + 1.4, 1.4, hd + 1.4], A['roof_dark'])
    for cx in np.arange(-22, 23, 4.5):
        S.box([cx, 2.0, -20.0], [1.4, 4.0, 1.4], A['stonebrick'])
    S.box([0, 4.4, -20.0], [46, 0.8, 2.0], A['stonebrick'])
    _rng = np.random.default_rng(45)
    for _ in range(18):
        S.box([_rng.uniform(-20, 20), 0.25, _rng.uniform(-18, -2)],
              [1.2, 0.5, 1.2], A['stone'])


def shot10(S, f):
    t = f / FPS
    # sub-shots inside the montage
    if f < 1236:
        k = 0
        cam = dict(px=lerp(0.0, 1.0, clamp01((t - 39.8) / 1.4)), py=2.4, pz=4.0,
                   yaw=lerp(2, -2, clamp01((t - 39.8) / 1.4)), pitch=-5, fov=70)
    elif f < 1281:      # Easy card
        k = 1
        cam = dict(px=0.4, py=2.2, pz=3.0, yaw=3.0, pitch=-3, fov=68)
    elif f < 1329:      # Hardcore card
        k = 2
        cam = dict(px=-0.5, py=2.4, pz=3.6, yaw=-4.0, pitch=-2, fov=68)
    else:
        k = 3
        q = clamp01((t - 44.3) / 6.8)
        cam = dict(px=lerp(-1.5, 0.5, q), py=2.3, pz=lerp(4.5, 3.2, q),
                   yaw=lerp(4, 0, q), pitch=-4, fov=69)
    S.begin(**cam)
    if S.static is None:
        shot10_env(S, 0)
        S.freeze()
        S.begin(**cam)
    if k in (0, 3):
        ph = t * 4.0
        sw = math.sin(ph)
        mc.character(S, 'cyan', (-1.4, 0, -3.4), yaw=205, scale=1.25,
                     pose=dict(arm_l=0.3, arm_r=-0.4, leg_l=0.2 * sw, leg_r=-0.2 * sw))
        mc.character(S, 'shadow', (2.6, 0, -7.0), yaw=160, scale=1.3)
    else:
        mc.character(S, 'cyan', (-1.2, 0, -3.0), yaw=190, scale=1.25)


# ==================================================================== SHOT 11
# 51.1 - 51.9 : field with "Go"
def shot11(S, f):
    t = f / FPS
    p = clamp01((t - 51.1) / 0.8)
    cam = dict(px=lerp(0.0, 0.3, p), py=2.4, pz=lerp(5.0, 4.2, p),
               yaw=lerp(1.0, -1.0, p), pitch=lerp(-3.0, -2.0, p), fov=70, near=0.05)
    S.begin(**cam)
    if S.static is None:
        A = S.A
        S.sky['top'] = (0.40, 0.62, 0.92)
        S.sky['bot'] = (0.74, 0.86, 0.97)
        S.fog = dict(r=0.7, g=0.80, b=0.88, start=70, end=220)
        S.ambient = 0.95
        S.diffuse = 0.26
        S.light_color = np.array([1.0, 0.99, 0.95])
        grass_field(S, -60, 60, -30, 40, seed=15,
                    path=lambda x, z: abs(x + 14 - 0.3 * z) < 1.6)
        # distant hills with trees
        for i, (hx, hz) in enumerate([(-40, -10), (-25, -14), (40, -12), (25, -16), (0, -22)]):
            S.box([hx, 1.2, hz], [16, 2.4, 5], A['leaves_dark'], flags=mc.F_ALPHATEST,
                  tint=(0.95, 1.0, 0.95))
        spruce_forest(S, -50, 50, -26, -8, n=26, seed=16, hmin=6, hmax=12, tint=(0.95, 1.0, 0.95))
        # stone rubble blocks scattered
        rng = np.random.default_rng(17)
        for _ in range(26):
            x, z = rng.uniform(-24, 24), rng.uniform(-14, 2)
            S.box([x, 0.2, z], [rng.uniform(.8, 1.6), 0.4, rng.uniform(.8, 1.4)], A['stone'])
        scatter_plants(S, -26, 26, -18, 6, n=110, seed=18, h=0.9)
        mc.clouds(S, y=52, count=14, spread=200, seed=19)
        S.freeze()
        S.begin(**cam)
    mc.character(S, 'clown', (0.6, 0, -4.4), yaw=182, scale=1.3,
                 pose=dict(leg_l=0.15, leg_r=-0.15))
    mc.character(S, 'shadow', (4.2, 0, -9.0), yaw=200, scale=1.35)


# ==================================================================== SHOT 12
# 51.9 - 59.0 : stone plaza with columns
def shot12(S, f):
    t = f / FPS
    p = clamp01((t - 51.9) / 7.1)
    cam = dict(px=lerp(-0.8, 0.8, p), py=2.0, pz=lerp(9.0, 7.4, p),
               yaw=lerp(3.0, -1.5, p), pitch=lerp(-3.0, -2.0, p), fov=70, near=0.05)
    S.begin(**cam)
    if S.static is None:
        A = S.A
        S.sky['top'] = (0.36, 0.60, 0.92)
        S.sky['bot'] = (0.72, 0.86, 0.97)
        S.fog = dict(r=0.76, g=0.86, b=0.94, start=60, end=200)
        S.ambient = 0.95
        S.diffuse = 0.28
        S.light_color = np.array([1.0, 0.99, 0.96])
        rng = np.random.default_rng(21)
        for i in range(-30, 30):
            for k in range(-24, 12):
                cx, cz = i + 0.5, k + 0.5
                tex = 'stonebrick' if (i * 3 + k) % 5 else 'stone'
                sh = S.shade_for_normal((0, 1, 0), 1.0 + rng.normal(0, 0.02))
                S.quad([cx - .5, 0, cz + .5], [cx + .5, 0, cz + .5],
                       [cx + .5, 0, cz - .5], [cx - .5, 0, cz - .5], A[tex], sh)
        # colonnade
        for cx in np.arange(-24, 25, 3.2):
            S.box([cx, 2.2, -14.0], [1.3, 4.4, 1.3], A['stonebrick'], tint=(0.98, 0.98, 1.0))
            S.box([cx, 4.6, -14.0], [1.9, 0.5, 1.9], A['stone'])
        S.box([0, 5.7, -14.0], [54, 1.6, 2.4], A['stonebrick'], tint=(0.96, 0.96, 1.0))
        S.box([0, 4.95, -14.0], [54, 0.4, 1.8], A['stone'])
        # arch + building behind the colonnade
        S.box([0, 3.0, -20.0], [10.0, 6.0, 2.0], A['stonebrick'], tint=(0.9, 0.9, 0.95))
        # wall blocks left/right
        S.box([-16, 0.9, -3.0], [8, 1.8, 3.0], A['stonebrick'])
        S.box([14, 0.9, -2.0], [10, 1.8, 4.0], A['stonebrick'])
        # trees behind colonnade
        for (tx, tz, hh) in [(-12, -18, 16), (-4, -20, 18), (6, -19, 15), (14, -22, 17),
                             (-20, -24, 14), (22, -26, 16)]:
            conifer(S, tx, tz, h=hh, tint=(0.95, 1.0, 0.95))
        # background building
        S.box([6, 7.0, -26], [18, 14, 6], A['planks'], tint=(1.0, 0.9, 0.78))
        S.box([6, 14.6, -26], [19, 1.6, 7], A['roof_dark'])
        S.box([-10, 5.0, -27], [12, 10, 6], A['planks_dark'], tint=(0.9, 0.85, 0.8))
        S.freeze()
        S.begin(**cam)
    mc.character(S, 'clown', (1.0, 0, -5.0), yaw=185, scale=1.3)
    mc.character(S, 'cyan', (-3.0, 0, -8.0), yaw=170, scale=1.35)


# ==================================================================== SHOT 13
# 59.0 - 60.2 : dark cave with chest GUI
def shot13(S, f):
    t = f / FPS
    cam = dict(px=0.0, py=1.7, pz=2.0, yaw=0.0, pitch=-2.0, fov=70, near=0.05)
    S.begin(**cam)
    if S.static is None:
        A = S.A
        S.sky['top'] = (0.06, 0.06, 0.09)
        S.sky['bot'] = (0.10, 0.09, 0.12)
        S.fog = dict(r=0.06, g=0.06, b=0.08, start=4, end=26)
        S.ambient = 0.28
        S.diffuse = 0.10
        S.light_color = np.array([0.7, 0.72, 0.85])
        rng = np.random.default_rng(31)
        for i in range(-16, 16):
            for k in range(-16, 4):
                cx, cz = i + 0.5, k + 0.5
                sh = S.shade_for_normal((0, 1, 0), 0.9 + rng.normal(0, 0.05))
                S.quad([cx - .5, 0, cz + .5], [cx + .5, 0, cz + .5],
                       [cx + .5, 0, cz - .5], [cx - .5, 0, cz - .5], A['cobble'], sh)
        for i in range(-16, 16, 1):
            for j in range(0, 6):
                S.box([i + 0.5, j + 0.5, -8.0], [1.02, 1.0, 1.0], A['cobble'],
                      tint=(0.8, 0.8, 0.9))
        S.box([-3.0, 1.0, -4.0], [2.0, 2.0, 2.0], A['planks_dark'], tint=(0.6, 0.55, 0.5))
        S.freeze()
        S.begin(**cam)

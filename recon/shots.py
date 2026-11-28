"""Per-frame scene authoring for the reconstruction.

Each shot builds procedural voxel geometry once (static) and animates camera +
characters per frame.  All content is generated from scratch.
"""
import math
import os
import numpy as np

import mc

FPS = 30


# ---------------------------------------------------------------- utilities
def lerp(a, b, t):
    return a + (b - a) * t


def clamp01(t):
    return max(0.0, min(1.0, t))


def ease_io(t):
    t = clamp01(t)
    return 0.5 - 0.5 * math.cos(math.pi * t)


def ramp(t, t0, t1):
    if t1 <= t0:
        return 1.0 if t >= t1 else 0.0
    return clamp01((t - t0) / (t1 - t0))


def wall_building(S, x, z, w, d, h, tex='planks', tex2='stonebrick', floors=2,
                  windows=True, tint=None, timber=True):
    A = S.A
    base_h = min(1.8, h * 0.26)
    S.box([x, base_h / 2, z], [w, base_h, d], A[tex2], tint=tint)
    S.box([x, base_h + (h - base_h) / 2, z], [w * 0.99, h - base_h, d * 0.99], A[tex], tint=tint)
    if timber:
        for yy in (base_h + 0.1, base_h + (h - base_h) * 0.55, h - 0.15):
            S.box([x, yy, z], [w + 0.12, 0.22, d + 0.12], A['log'], tint=tint)
        for sx in (-1, 1):
            for sz in (-1, 1):
                S.box([x + sx * (w / 2 - 0.12), base_h + (h - base_h) / 2, z + sz * (d / 2 - 0.12)],
                      [0.28, h - base_h, 0.28], A['log'], tint=tint)
    if windows:
        n = max(1, int(w / 2.4))
        for i in range(n):
            wx = x - w / 2 + (i + 0.5) * (w / n)
            for yy in (base_h + (h - base_h) * 0.3, base_h + (h - base_h) * 0.78):
                S.box([wx, yy, z - d / 2 - 0.04], [w / n * 0.52, 1.15, 0.1], A['glass'],
                      flags=mc.F_BLEND, alpha=225, tint=tint)


def castle_tower(S, x, z, r=1.6, h=14, tint=None):
    A = S.A
    S.box([x, h / 2, z], [2 * r, h, 2 * r], A['quartz'], tint=tint)
    n = 4
    for i in range(n):
        S.box([x - r + (i + 0.5) * (2 * r / n), h + 0.35, z],
              [2 * r / n * 0.7, 0.7, 2 * r], A['quartz'], tint=tint)
        S.box([x, h + 0.35, z - r + (i + 0.5) * (2 * r / n)],
              [2 * r, 0.7, 2 * r / n * 0.7], A['quartz'], tint=tint)
    for i in range(3):
        S.box([x - r - 0.01, h * (0.34 + i * 0.2), z], [0.12, 0.9, 0.5], A['black'], tint=tint)


def hedgerow(S, x0, x1, z, h=1.2, tint=None, tex='leaves_dark'):
    A = S.A
    n = max(1, int((x1 - x0) / 1.0))
    for i in range(n):
        xx = x0 + (i + 0.5) * (x1 - x0) / n
        S.box([xx, h / 2, z], [(x1 - x0) / n * 1.02, h, 1.0], A[tex],
              flags=mc.F_ALPHATEST, tint=tint)


def scatter_plants(S, x0, x1, z0, z1, n=40, seed=0, kind='grass_plant', h=0.9, tint=None):
    rng = np.random.default_rng(seed)
    for _ in range(n):
        mc.plant(S, rng.uniform(x0, x1), rng.uniform(z0, z1), kind=kind,
                 h=rng.uniform(h * .7, h), tint=tint)


def conifer(S, x, z, h=7, tint=None, y=0.0):
    A = S.A
    S.box([x, y + h / 2, z], [0.55, h, 0.55], A['log'], tint=tint)
    for (yy, w) in [(h * 0.30, 3.0), (h * 0.48, 2.5), (h * 0.66, 2.0), (h * 0.84, 1.3)]:
        S.box([x, y + yy, z], [w, h * 0.20, w], A['leaves_spruce'], flags=mc.F_ALPHATEST, tint=tint)


def broadleaf(S, x, z, h=6.5, tint=None, leaf='leaves_oak', y=0.0):
    A = S.A
    S.box([x, y + h / 2, z], [0.55, h, 0.55], A['log'], tint=tint)
    S.box([x, y + h * 0.86, z], [3.4, 2.4, 3.4], A[leaf], flags=mc.F_ALPHATEST, tint=tint)
    S.box([x, y + h * 1.08, z], [2.2, 1.6, 2.2], A[leaf], flags=mc.F_ALPHATEST, tint=tint)


def big_tree(S, x, z, h=16, r=0.9, tint=None):
    A = S.A
    S.box([x, h / 2, z], [2 * r, h, 2 * r], A['log'], tint=tint)
    S.box([x, h * 0.9, z], [6.0, 4.0, 6.0], A['leaves_oak'], flags=mc.F_ALPHATEST, tint=tint)
    S.box([x, h * 1.15, z], [4.4, 2.6, 4.4], A['leaves_oak'], flags=mc.F_ALPHATEST, tint=tint)


# ==================================================================== SHOT 1
# 0 - 350: village street, terracotta plaza, timber house right, castle left
S1_CHARS = [
    ('kingwhite', -2.2, -10.5, 12, 1.62, 1.0),
    ('purpleking', 2.6, -10.0, -8, 1.62, 3.0),
    ('clown', 6.8, -12.5, -14, 1.58, 2.0),
    ('demon', 11.5, -14.0, -20, 1.68, 5.0),
    ('trader', -8.5, -13.5, 10, 1.60, 6.0),
]


def shot1(S, f):
    t = f / FPS
    ct = clamp01(t / 11.7)
    cam = dict(px=lerp(1.4, -4.6, ct), py=1.62, pz=lerp(1.0, -0.6, ct),
               yaw=lerp(-1.5, 1.2, ct), pitch=lerp(2.0, 3.4, ct) + float(os.environ.get('S1_PITCH', '8')), fov=70, near=0.05)
    S.begin(**cam)
    if S.static is None:
        A = S.A
        S.sky['top'] = (0.44, 0.66, 0.84)
        S.sky['bot'] = (0.80, 0.90, 0.95)
        S.fog = dict(r=0.80, g=0.88, b=0.93, start=55, end=190)
        S.ambient = 0.92
        S.diffuse = 0.30
        S.light_color = np.array([1.0, 0.98, 0.94])
        rng = np.random.default_rng(7)
        # plaza: terracotta tiles with 2x2 grass patches
        x0, x1, z0, z1 = -40, 40, -60, 10
        for i in range(int(x1 - x0)):
            for k in range(int(z1 - z0)):
                cx, cz = x0 + i + 0.5, z0 + k + 0.5
                gx, gz = (i // 2), (k // 2)
                r = (np.sin(gx * 1.7 + gz * 2.3) * 0.5 + 0.5) * 0.42 + rng.normal(0, 0.05)
                near = 1.0 if cz > -12 else 0.45
                if r * near < 0.17:
                    tex = 'grass_top'
                elif r < 0.42:
                    tex = 'terracotta_tile'
                else:
                    tex = 'terracotta'
                sh = S.shade_for_normal((0, 1, 0), 1.0 + rng.normal(0, 0.02))
                S.quad([cx - .5, 0, cz + .5], [cx + .5, 0, cz + .5],
                       [cx + .5, 0, cz - .5], [cx - .5, 0, cz - .5], A[tex], sh)
        # low stone wall + hedge band behind the characters
        for i in np.arange(-30, 30, 1.0):
            S.box([i + 0.5, 0.45, -16.2], [1.02, 0.9, 1.0], A['stonebrick'],
                  tint=(0.66, 0.70, 0.78))
        hedgerow(S, -30, 30, -17.6, h=1.5, tex='leaves_oak')
        hedgerow(S, -30, 30, -19.0, h=2.2, tex='leaves_dark')
        # crate + barrel props near the wall
        S.box([-0.9, 0.55, -13.6], [1.0, 1.1, 1.0], A['chest_icon']) if False else None
        S.box([-0.9, 0.55, -13.6], [1.0, 1.1, 1.0], A['planks'])
        S.box([-0.9, 1.15, -13.6], [1.05, 0.14, 1.05], A['log'])
        S.box([2.6, 0.5, -12.8], [1.1, 1.0, 1.1], A['stonebrick'], tint=(1.1, 1.08, 1.0))
        # giant central tree (trunk close to camera)
        S.box([-6.2, 6.0, -17.5], [1.5, 12.0, 1.5], A['log'])
        S.box([-6.2, 12.6, -17.5], [8.0, 3.4, 8.0], A['leaves_oak'], flags=mc.F_ALPHATEST)
        S.box([-6.2, 15.2, -17.5], [6.0, 2.4, 6.0], A['leaves_dark'], flags=mc.F_ALPHATEST)
        S.box([-6.2, 9.6, -16.3], [1.0, 5.0, 1.0], A['log'])
        # oak tree mid ground
        broadleaf(S, -2.0, -24.0, h=13.0)
        broadleaf(S, -11.0, -26.0, h=11.0)
        broadleaf(S, 4.5, -28.0, h=12.0)
        conifer(S, -17.0, -32.0, h=14.0)
        broadleaf(S, -7.5, -30.0, h=14.0)
        broadleaf(S, 9.0, -33.0, h=13.0)
        broadleaf(S, -14.0, -22.0, h=9.0, leaf='leaves_dark')
        for bx in (-9.5, -4.6, 1.2, 6.4):
            S.box([bx, 0.75, -17.8], [1.4, 1.5, 1.2], A['leaves_dark'], flags=mc.F_ALPHATEST,
                  tint=(0.95, 1.0, 1.0))
        # wooden crates / barrels behind the wall
        for (bx, bz, hh) in [(-2.2, -18.6, 1.0), (3.4, -19.0, 1.2), (-8.0, -18.8, 0.9)]:
            S.box([bx, hh / 2, bz], [1.1, hh, 1.1], A['planks_dark'])
            S.box([bx, hh + 0.06, bz], [1.16, 0.12, 1.16], A['log'])
        # right side: big timber building
        S.box([13.0, 2.0, -24.0], [22.0, 4.0, 10.0], A['stonebrick'], tint=(0.80, 0.84, 0.92))
        S.box([13.0, 7.0, -24.0], [22.0, 6.0, 10.0], A['planks'], tint=(1.02, 0.86, 0.74))
        S.box([13.0, 10.6, -24.0], [23.0, 1.2, 11.0], A['planks_dark'], tint=(0.92, 0.74, 0.62))
        for by in (4.1, 7.1):
            S.box([13.0, by, -18.9], [22.4, 0.35, 0.3], A['log'], tint=(0.95, 0.8, 0.68))
        for wx in (4.5, 8.0, 11.5, 15.0, 18.5, 22.0):
            S.box([wx, 4.9, -18.9], [1.8, 1.6, 0.2], A['glass'], flags=mc.F_BLEND, alpha=235)
            S.box([wx, 8.4, -18.9], [1.8, 1.5, 0.2], A['glass'], flags=mc.F_BLEND, alpha=235)
        # balcony
        S.box([13.0, 10.0, -17.8], [22.0, 0.3, 2.0], A['planks_dark'], tint=(0.9, 0.78, 0.66))
        for bx in np.arange(2.5, 24.0, 1.1):
            S.box([bx, 10.5, -17.0], [0.18, 1.0, 0.18], A['log'])
            S.box([bx, 11.0, -16.8], [0.18, 0.18, 1.6], A['planks_dark'])
        # tan brick pillar right
        S.box([21.0, 4.0, -14.0], [2.6, 8.0, 2.6], A['terracotta'], tint=(1.15, 1.05, 0.9))
        S.box([25.0, 3.2, -12.5], [5.0, 6.4, 4.0], A['stone'], tint=(1.1, 1.1, 1.05))
        # castle in the distance (left)
        for (tx, tz, r, h) in [(-21.0, -48, 1.8, 19), (-16.5, -46, 1.5, 15), (-25.0, -44, 1.6, 16)]:
            castle_tower(S, tx, tz, r, h)
        S.box([-19.5, 6.0, -46], [18, 12, 4], A['quartz'])
        S.box([-12.0, 4.0, -44], [10, 8, 4], A['quartz'], tint=(0.95, 0.95, 0.92))
        # distant hills
        for i, hx in enumerate(np.arange(-70, 40, 11)):
            S.box([hx, 1.8, -62], [13, 3.6 + (i % 3), 6], A['leaves_dark'], flags=mc.F_ALPHATEST,
                  tint=(0.9, 0.95, 0.9))
        scatter_plants(S, -14, 14, -15.5, -13.0, n=45, seed=11, h=1.5, tint=(1.0, 1.0, 0.85))
        scatter_plants(S, -14, 14, -12.5, -5.0, n=14, seed=12, h=1.0, tint=(1.0, 1.0, 0.85))
        # light beam (beacon feel)
        S.box([-3.4, 9.0, -21.0], [0.5, 18.0, 0.5], A['white'], flags=mc.F_ADD, alpha=32)
        mc.clouds(S, y=46, count=18, spread=190, seed=5)
        S.freeze()
        S.begin(**cam)
    # cropped foreground figure, anchored to the left edge of the moving camera
    mc.character(S, 'redbaron', (cam['px'] - 4.4, 0, cam['pz'] - 8.0), yaw=26,
                 scale=1.95, pose=dict(arm_l=-0.5, arm_r=0.35), head_turn=-8)
    for (skin, x, z, yaw, sc, ph) in S1_CHARS:
        bob = math.sin(t * 1.6 + ph) * 0.02
        pose = dict(arm_l=0.10 + 0.05 * math.sin(t * 1.1 + ph),
                    arm_r=-0.10 - 0.05 * math.sin(t * 1.3 + ph + 1))
        mc.character(S, skin, (x, bob, z), yaw=yaw, scale=sc, pose=pose,
                     head_turn=math.sin(t * 0.8 + ph) * 6)


# ==================================================================== dispatcher
import shots_part2 as P2
import shots_part3 as P3


def shot5(S, f):
    """18.8 - 20.2 : house courtyard, closer, characters walking."""
    t = f / FPS
    p = clamp01((t - 18.8) / 1.4)
    cam = dict(px=lerp(3.0, 1.5, p), py=lerp(3.4, 3.0, p), pz=lerp(17.0, 14.5, p),
               yaw=lerp(-6.0, -3.0, p), pitch=lerp(-2.0, -0.5, p), fov=66, near=0.05)
    S.begin(**cam)
    if S.static is None:
        P2.shot4(S, 563)
        S.static = None
        S.freeze()
        S.begin(**cam)
    for (skin, x, z, yaw) in [('trader', -2.0, 4.0, 170), ('kingwhite', 2.5, 5.0, 190)]:
        mc.character(S, skin, (x, 0, z), yaw=yaw, scale=1.5)


SHOTS = [
    (0, 351, shot1),
    (351, 477, P2.shot2),
    (477, 514, P2.shot3),
    (514, 563, P2.shot4),
    (563, 607, shot5),
    (607, 783, P2.shot6),
    (783, 1004, P2.shot7),
    (1004, 1136, P2.shot8),
    (1136, 1194, P3.shot9),
    (1194, 1534, P3.shot10),
    (1534, 1558, P3.shot11),
    (1558, 1770, P3.shot12),
    (1770, 1807, P3.shot13),
]


def shot_of(f):
    for (a, b, fn) in SHOTS:
        if a <= f < b:
            return fn
    return SHOTS[-1][2]


def render_frame(S, f):
    fn = shot_of(f)
    if getattr(S, '_shot', None) is not fn:
        S.static = None
        S._shot = fn
    fn(S, f)


def hud_for(f):
    return hud_for_impl(f)


# ------------------------------------------------------------------- HUD hook
def hud_for_impl(f):
    """Return an RGB(A) overlay layer for gameplay frames."""
    import numpy as np
    from PIL import Image
    import hud, overlay
    t = f / FPS
    lay = Image.new('RGBA', (1920, 1080), (0, 0, 0, 0))

    def merge(a, b):
        if a is None:
            return b
        a.alpha_composite(b)
        return a

    if 1136 <= f < 1194:
        lay = merge(lay, hud.hud_layer(f, t, hearts=10, hunger=10, xp=0.42, sel=8,
                                       nametag='conexion', nametag_xy=(700, 300)))
        lay = merge(lay, hud.held_item_layer('blue', 1700, 900))
    elif 1194 <= f < 1236:
        lay = merge(lay, hud.hud_layer(f, t, hearts=8, hunger=9, xp=0.5, sel=8,
                                       nametag='conexion', nametag_xy=(660, 260)))
        lay = merge(lay, hud.held_item_layer('blue', 1660, 880))
    elif 1236 <= f < 1281:
        lay = merge(lay, overlay.difficulty_card(None, 'Easy', cx=980, cy=470, w=700, h=150))
    elif 1281 <= f < 1329:
        lay = merge(lay, overlay.difficulty_card(None, 'Hardcore', cx=980, cy=470, w=700, h=150))
    elif 1329 <= f < 1485:
        lay = merge(lay, hud.hud_layer(f, t, hearts=7, hunger=8, xp=0.6, sel=7,
                                       nametag='conexion', nametag_xy=(640, 290)))
        lay = merge(lay, hud.held_item_layer('blue', 1650, 870))
    elif 1485 <= f < 1534:
        lay = merge(lay, hud.hud_layer(f, t, hearts=9, hunger=9, xp=0.3, sel=0,
                                       tooltip=(700, 940)))
    elif 1534 <= f < 1558:
        lay = merge(lay, hud.hud_layer(f, t, hearts=10, hunger=10, xp=0.2, sel=8,
                                       go_text=True, nametag='Chazaa', nametag_xy=(1090, 340)))
    elif 1558 <= f < 1770:
        lay = merge(lay, hud.hud_layer(f, t, hearts=10, hunger=10, xp=0.35, sel=8,
                                       go_text=(f < 1620)))
        lay = merge(lay, hud.held_item_layer('blue', 1680, 900))
    elif 1770 <= f < 1807:
        lay = merge(lay, hud.chest_gui_layer())
    return lay

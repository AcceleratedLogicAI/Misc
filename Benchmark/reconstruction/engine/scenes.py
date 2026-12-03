"""Scene-by-scene reconstruction of the benchmark video.

Scene boundaries (frames, 30 fps) measured from the reference:
  S1  village plaza      0    - 350
  S2  jungle grove       351  - 476
  S3  house (int/ext)    477  - 562
  S4  fortress fight     563  - 753
  S5  map on wood        754  - 916
  S6  grassland label    917  - 1004
  S7  town panorama      1005 - 1140
  S8  forest fp fight    1141 - 1250
  S9  difficulty dialog  1251 - 1333
  S10 fp run grassland   1334 - 1533
  S11 fp ruins           1534 - 1769
  S12 dark room + loot   1770 - 1806
"""
import numpy as np
from engine.scenes_base import (W, H, D, GY, World, Char, MatBank, CamTrack,
                                render, hash2, smooth, lerp)
from engine import overlay

FPS = 30
NF = 1807
BOUNDS = [0, 351, 477, 563, 754, 917, 1005, 1141, 1251, 1334, 1534, 1770, 1807]

SKIN = (222, 168, 132)


def _mb():
    mb = MatBank()
    mb.color('skin', SKIN)
    mb.color('black_suit', (24, 24, 28))
    mb.color('black_pants', (18, 18, 22))
    mb.color('black_hair', (12, 12, 14))
    mb.color('red_shirt', (178, 42, 40))
    mb.color('blue_shirt', (38, 58, 190))
    mb.color('white_pants', (228, 228, 234))
    mb.color('brown_hair', (62, 40, 24))
    mb.color('purple', (146, 48, 196))
    mb.color('purple_d', (116, 36, 168))
    mb.color('purple_h', (96, 30, 130))
    mb.color('white_all', (234, 234, 240))
    mb.color('pink', (238, 168, 180))
    mb.color('cyan', (110, 214, 226))
    mb.color('cyan_d', (62, 158, 190))
    mb.color('knight', (64, 32, 88))
    mb.color('gold', (248, 198, 62))
    mb.color('steel', (196, 200, 208))
    mb.color('dark', (28, 28, 30))
    mb.color('blue_item', (40, 60, 220))
    mb.color('red_hat', (200, 40, 40))
    return mb


PARAMS_DAY = dict(fov=74, max_dist=150, fog_start=70, fog_end=140,
                  sky_top=(0.36, 0.55, 0.80), sky_hor=(0.66, 0.80, 0.92),
                  clouds=0.55, cloud_scale=0.10, ambient=1.05,
                  light_dir=(0.35, 0.85, 0.40))
PARAMS_TEAL = dict(PARAMS_DAY, sky_top=(0.30, 0.60, 0.68),
                   sky_hor=(0.55, 0.78, 0.83))


# ============================================================ S1 village
def build_s1():
    mb = _mb()
    w = World()
    # orange path ground with green patches
    for x in range(W):
        for z in range(D):
            n = hash2(x // 5, z // 5)
            w.g[x, 0:GY + 1, z] = 31 if n > 0.42 else 1
    # manor right background
    w.house(118, 76, 30, 24, 10, wall=36, roof=35)
    w.house(150, 92, 22, 18, 8, wall=13, roof=35)
    # left building far
    w.house(10, 70, 24, 20, 9, wall=13, roof=35)
    # big tree left-mid
    w.tree(58, 96, h=6, leafm=37, r=4, htrunk=7)
    w.tree(76, 88, h=6, leafm=37, r=3, htrunk=6)
    for (tx, tz) in [(40, 66), (96, 62), (124, 60), (150, 66), (24, 48), (88, 44)]:
        w.tree(tx, tz, h=5, leafm=37, r=3, htrunk=5)
    # stone wall right + pillar foreground right
    w.box(136, GY + 1, 104, 168, GY + 4, 107, 34)
    w.box(146, GY + 1, 126, 149, GY + 8, 131, 16)
    w.box(145, GY + 9, 125, 150, GY + 9, 132, 1)
    # grass tufts / blocks mid
    w.box(64, GY + 1, 112, 66, GY + 2, 114, 37)
    w.box(112, GY + 1, 110, 114, GY + 2, 112, 37)
    cam = CamTrack([(0, 96, GY + 2.8, 133, 180, -5),
                    (11.67, 96, GY + 2.7, 132, 179, -5)])
    chars = {
        'suit': Char((mb.ids['skin'], mb.ids['black_suit'], mb.ids['black_pants'],
                      mb.ids['black_hair'], 0, 0)),
        'hero': Char((mb.ids['skin'], mb.ids['blue_shirt'], mb.ids['red_shirt'],
                      mb.ids['red_hat'], 0, 0)),
        'purple': Char((mb.ids['purple'], mb.ids['purple'], mb.ids['purple_d'],
                        mb.ids['purple_h'], 0, 0)),
        'white': Char((mb.ids['skin'], mb.ids['white_all'], mb.ids['white_all'],
                       0, 0, 0)),
        'pink': Char((mb.ids['skin'], mb.ids['pink'], mb.ids['white_all'], 0, 0, 0)),
        'bigblack': Char((mb.ids['black_hair'], mb.ids['black_suit'],
                          mb.ids['black_pants'], mb.ids['black_hair'], 0, 0)),
    }
    return mb, w, cam, chars


def frame_s1(i, t, grid, mb, cam, chars):
    grid[:] = SCENE_CACHE[1].g
    chars['suit'].write(grid, (99, GY + 1, 126), np.pi + 0.15, 0.0)
    chars['hero'].write(grid, (93, GY + 1, 125), np.pi - 0.2, 0.0)
    if t > 2.8:
        u = smooth(min((t - 2.8) / 3.2, 1.0))
        x = lerp(74, 96, u)
        chars['purple'].write(grid, (x, GY + 1, 127), np.pi + 0.4, phase=(t * 9))
    if t > 4.2:
        u = smooth(min((t - 4.2) / 3.2, 1.0))
        x = lerp(78, 90, u)
        chars['white'].write(grid, (x, GY + 1, 126), np.pi - 0.3, phase=(t * 9 + 1))
    if t > 5.6:
        u = smooth(min((t - 5.6) / 3.0, 1.0))
        x = lerp(80, 86, u)
        chars['pink'].write(grid, (x, GY + 1, 128), np.pi + 0.2, phase=(t * 8 + 2))
    if t > 6.4:
        u = smooth(min((t - 6.4) / 2.6, 1.0))
        x = lerp(84, 103, u)
        chars['bigblack'].write(grid, (x, GY + 1, 134), np.pi, phase=(t * 7))
    return None


# ============================================================ S2 jungle
def build_s2():
    mb = _mb()
    w = World()
    for x in range(W):
        for z in range(D):
            n = hash2(x // 5, z // 5)
            w.g[x, 0:GY + 1, z] = 32 if n > 0.45 else 1
    rng = np.random.RandomState(4)
    for (tx, tz) in [(60, 100), (90, 92), (120, 100), (75, 118), (115, 120),
                     (50, 90), (140, 92), (60, 140), (135, 140)]:
        w.box(tx, GY + 1, tz, tx + 1, GY + 10, tz + 1, 5)
    # bright canopy overhead + side clusters
    for x in range(28, 168):
        for z in range(76, 152):
            n = hash2(x // 2, z // 2)
            if n > 0.42:
                w.g[x, GY + 9, z] = 37
            if n > 0.60:
                w.g[x, GY + 10, z] = 37
    for (cx, cz) in [(48, 104), (140, 104), (70, 96), (122, 96)]:
        for dx in range(-3, 4):
            for dz in range(-3, 4):
                for dy in range(4, 8):
                    if dx * dx + dz * dz <= 10 - (dy - 4):
                        if w.g[cx + dx, GY + dy, cz + dz] == 0:
                            w.g[cx + dx, GY + dy, cz + dz] = 37
    cam = CamTrack([(11.67, 96, GY + 3.0, 134, 180, -5),
                    (15.87, 96, GY + 2.9, 133, 180, -5)])
    chars = {'purple': Char((mb.ids['purple'], mb.ids['purple'],
                             mb.ids['purple_d'], mb.ids['purple_h'], 0, 0))}
    return mb, w, cam, chars


def frame_s2(i, t, grid, mb, cam, chars):
    grid[:] = SCENE_CACHE[2].g
    u = smooth(min(t / 4.2, 1.0))
    x = lerp(92, 102, u)
    z = lerp(120, 128, u)
    chars['purple'].write(grid, (x, GY + 1, z), np.pi + 0.5, phase=t * 8)
    return None


# ============================================================ S3 house
def build_s3():
    mb = _mb()
    w = World()
    w.ground(1, 31, 0.5)
    # interior room (shot a): wood walls, white doors, chest, barrel
    w.box(86, GY + 1, 114, 106, GY + 7, 114, 22)     # back wall
    w.box(86, GY + 1, 114, 86, GY + 7, 128, 22)      # left wall
    w.box(106, GY + 1, 114, 106, GY + 7, 128, 22)    # right wall
    w.box(86, GY + 8, 114, 106, GY + 8, 128, 35)     # ceiling
    w.box(86, GY, 114, 106, GY, 128, 34)             # floor
    # door: white panels with dark frame
    w.box(94, GY + 1, 113, 98, GY + 6, 113, 8)
    w.box(94, GY + 1, 113, 95, GY + 5, 113, 13)
    w.box(97, GY + 1, 113, 98, GY + 5, 113, 13)
    # pillars
    w.box(89, GY + 1, 118, 90, GY + 7, 119, 30)
    w.box(102, GY + 1, 118, 103, GY + 7, 119, 30)
    # chest + barrel left
    w.box(87, GY + 1, 120, 89, GY + 2, 122, 22)
    w.box(87, GY + 3, 120, 89, GY + 3, 122, 33)
    w.box(104, GY + 1, 121, 105, GY + 3, 123, 30)
    # exterior house (shot b)
    w.house(74, 62, 36, 26, 11, wall=13, roof=35)
    w.tree(40, 70, 6, 37, 3, 5, 5)
    w.tree(150, 70, 6, 37, 3, 5, 5)
    w.box(60, GY + 1, 100, 64, GY + 4, 108, 4)
    cam = CamTrack([
        (15.90, 96, GY + 2.7, 124, 180, -3),
        (16.90, 96, GY + 2.7, 124, 180, -3),
        (18.73, 96, GY + 3.4, 128, 180, -2),
    ])
    chars = {'hero': Char((mb.ids['skin'], mb.ids['blue_shirt'],
                           mb.ids['red_shirt'], mb.ids['red_hat'],
                           0, 0))}
    return mb, w, cam, chars


def frame_s3(i, t, grid, mb, cam, chars):
    grid[:] = SCENE_CACHE[3].g
    if t < 16.9:
        chars['hero'].write(grid, (96, GY + 1, 119), np.pi, 0.0)
    else:
        chars['hero'].write(grid, (96, GY + 1, 92), np.pi, 0.0)
    return None


# ============================================================ S4 fight
def build_s4():
    mb = _mb()
    w = World()
    w.ground(34, 33, 0.5)
    for x in range(W):
        for z in range(D):
            n = hash2(x // 4, z // 4)
            w.g[x, GY, z] = 33 if n > 0.62 else 34
    # tan brick steps & arch wall close behind fighters
    w.box(60, GY + 1, 96, 132, GY + 6, 100, 33)
    w.box(70, GY + 7, 96, 122, GY + 9, 100, 33)
    w.box(84, GY + 1, 95, 96, GY + 5, 101, 0)     # arch opening
    w.box(84, GY + 6, 95, 96, GY + 6, 101, 33)
    w.box(60, GY + 10, 95, 132, GY + 11, 101, 35)
    # teal banner right
    w.box(126, GY + 2, 104, 129, GY + 8, 104, 18)
    # wood post right
    w.box(140, GY + 1, 108, 142, GY + 8, 110, 5)
    # steps foreground left
    w.box(64, GY + 1, 112, 72, GY + 2, 118, 34)
    w.box(66, GY + 3, 114, 74, GY + 4, 120, 34)
    # leaves overhead right
    for dx in range(0, 6):
        for dz in range(0, 6):
            if dx + dz < 8:
                w.box(120 - dx, GY + 8 + (dx // 2), 100 + dz, 120 - dx,
                      GY + 8 + (dx // 2), 100 + dz, 37)
    cam = CamTrack([
        (18.77, 96, GY + 2.6, 124, 180, -3),
        (20.17, 96, GY + 2.6, 124, 180, -3),
        (20.20, 96, GY + 2.4, 122, 176, -2),
        (25.07, 96, GY + 2.4, 121, 176, -2)])
    chars = {
        'king': Char((mb.ids['skin'], mb.ids['white_all'], mb.ids['white_all'],
                      0, mb.ids['gold'], mb.ids['steel'])),
        'knight': Char((mb.ids['purple'], mb.ids['knight'], mb.ids['knight'],
                        mb.ids['purple_h'], mb.ids['gold'], mb.ids['steel'])),
        'pink2': Char((mb.ids['skin'], mb.ids['pink'], mb.ids['white_all'], 0, 0, 0)),
    }
    return mb, w, cam, chars


def frame_s4(i, t, grid, mb, cam, chars):
    grid[:] = SCENE_CACHE[4].g
    lt = t - 18.77
    if lt < 2.6:
        chars['king'].write(grid, (91, GY + 1, 116), np.pi + 0.7,
                            phase=lt * 6, swing=0.5 + 0.5 * np.sin(lt * 9))
        chars['pink2'].write(grid, (96, GY + 1, 118), np.pi + 0.3, phase=lt * 5)
    else:
        grid[84:92, GY + 1:GY + 2, 114:118] = mb.ids['white_all']
    chars['knight'].write(grid, (101, GY + 1, 114), np.pi - 0.6,
                          phase=lt * 5, swing=0.4 + 0.5 * np.sin(lt * 7 + 1))
    rng = np.random.RandomState(int(lt * 8))
    for k in range(10):
        px = 96 + rng.randint(-4, 5)
        py = GY + 1 + rng.randint(0, 3)
        pz = 115 + rng.randint(-3, 4)
        grid[px, py, pz] = mb.ids['pink']
    return None


# ============================================================ S6 grassland
def build_s6():
    mb = _mb()
    w = World()
    for x in range(W):
        for z in range(D):
            n = hash2(x // 6, z // 6)
            w.g[x, 0:GY + 1, z] = 1
    # pedestal pyramid
    w.box(93, GY + 1, 116, 99, GY + 1, 122, 34)
    w.box(94, GY + 2, 117, 98, GY + 2, 121, 34)
    w.box(95, GY + 3, 118, 97, GY + 3, 120, 34)
    # stone wall + tan house + pines behind
    w.box(30, GY + 1, 96, 162, GY + 4, 99, 34)
    w.house(84, 74, 24, 16, 9, wall=36, roof=35)
    for px in (40, 56, 130, 146):
        x, z = px, 88
        w.box(x, GY + 1, z, x + 1, GY + 4, z + 1, 5)
        for k in range(7):
            r = 2 - k // 3
            w.box(x - r, GY + 4 + k, z - r, x + 1 + r, GY + 4 + k, z + 1 + r, 37)
    # low stone wall right
    w.box(120, GY + 1, 104, 150, GY + 2, 106, 34)
    # foreground rubble
    rng = np.random.RandomState(11)
    for k in range(14):
        x, z = rng.randint(30, 70), rng.randint(104, 126)
        w.box(x, GY + 1, z, x + 1, GY + 1, z + 1, 34)
    cam = CamTrack([(30.53, 96, GY + 3.0, 128, 180, -2),
                    (33.43, 96, GY + 3.0, 128, 180, -2)])
    chars = {'sw': Char((mb.ids['skin'], mb.ids['blue_shirt'],
                         mb.ids['red_shirt'], mb.ids['red_hat'],
                         0, 0))}
    return mb, w, cam, chars


def frame_s6(i, t, grid, mb, cam, chars):
    grid[:] = SCENE_CACHE[6].g
    chars['sw'].write(grid, (96, GY + 4, 119), np.pi, 0.0)
    return None


SCENE_CACHE = {}


def get_static(idx):
    if idx in SCENE_CACHE:
        return SCENE_CACHE[idx]
    builders = {1: build_s1, 2: build_s2, 3: build_s3, 4: build_s4, 6: build_s6}
    mb, w, cam, chars = builders[idx]()
    SCENE_CACHE[idx] = w
    return mb, w, cam, chars
"""Timeline + render pipeline for the independent reconstruction.

Renders every frame from scratch with the voxel raytracer, composites the 2D
overlay layer (captions / HUD / chat / toasts / player chrome) and pipes raw
frames into ffmpeg.

Usage:
    python3 build.py --out out/benchmark_reconstructed.mp4 [--start 0 --end 1806]
"""
import argparse
import subprocess
import sys

import numpy as np
from PIL import Image

import engine
import scenes
import overlay as ov
from engine import Camera, Scene, World, make_palette

RW, RH = 960, 540          # internal 3D render resolution (upscaled to 1080p)
CALIB = {}
CALIB_FILE = "out/calib.json"


def load_calib(path=CALIB_FILE):
    import json, os
    global CALIB
    if not os.path.exists(path):
        return
    data = json.load(open(path))
    SEG_ALIAS = {"art1": "art", "art2": "art", "art3": "art", "art4": "art",
                 "game1": "game", "game2": "game", "map": "map",
                 "castle": "game_soft", "blur1": "game_blur", "blur2": "game_blur",
                 "soft": "game_soft", "pedestal": "game", "night": "night"}
    from collections import defaultdict
    acc = defaultdict(list)
    for k, v in data.items():
        acc[SEG_ALIAS.get(k, k)].append(v)
    for k, vs in acc.items():
        CALIB[k] = dict(
            gain=np.mean([v["gain"] for v in vs], axis=0).tolist(),
            contrast=np.mean([v["contrast"] for v in vs], axis=0).tolist())
FPS = 30
NF = 1807                  # frames (60.233 s at 30 fps)


# ----------------------------------------------------------------------------
def base_world(sx=160, sy=72, sz=160):
    pal = make_palette()
    return World(sx, sy, sz, pal)


def new_skin(**kw):
    return scenes.Skin(**kw)


SKINS = {}


def init_skins():
    SKINS["blue_knight"] = scenes.Skin(skin=(.78, .60, .46), hair=(.18, .14, .10),
                                       shirt=(.16, .24, .62), pants=(.20, .26, .55),
                                       accent=(.85, .85, .9), pattern="armor", seed=3,
                                       shoes=(.25, .22, .2))
    SKINS["santa"] = scenes.Skin(skin=(.85, .66, .52), hair=(.92, .92, .92),
                                 shirt=(.75, .12, .12), pants=(.62, .10, .10),
                                 accent=(.98, .98, .98), pattern="shirt", seed=7)
    SKINS["white_knight"] = scenes.Skin(skin=(.86, .78, .70), hair=(.95, .93, .88),
                                        shirt=(.92, .92, .94), pants=(.85, .86, .9),
                                        accent=(.78, .80, .86), pattern="robe", seed=11)
    SKINS["purple"] = scenes.Skin(skin=(.55, .32, .62), hair=(.32, .12, .45),
                                  shirt=(.42, .12, .62), pants=(.35, .10, .5),
                                  accent=(.65, .3, .85), pattern="robe", seed=13)
    SKINS["black_armor"] = scenes.Skin(skin=(.14, .14, .16), hair=(.08, .08, .10),
                                       shirt=(.10, .10, .12), pants=(.12, .12, .14),
                                       accent=(.85, .12, .12), pattern="armor", seed=17,
                                       eye=(.95, .2, .2), pupil=(1, .35, .3))
    SKINS["striped"] = scenes.Skin(skin=(.82, .64, .50), hair=(.25, .18, .12),
                                   shirt=(.55, .58, .62), pants=(.25, .28, .35),
                                   accent=(.15, .16, .2), pattern="stripes", seed=19)
    SKINS["redblue"] = scenes.Skin(skin=(.85, .66, .52), hair=(.72, .14, .12),
                                   shirt=(.14, .20, .65), pants=(.68, .12, .12),
                                   accent=(.9, .85, .2), pattern="shirt", seed=23)
    SKINS["green_hood"] = scenes.Skin(skin=(.72, .58, .44), hair=(.20, .30, .18),
                                      shirt=(.25, .40, .22), pants=(.28, .26, .22),
                                      accent=(.35, .5, .28), pattern="robe", seed=29)
    SKINS["gold_king"] = scenes.Skin(skin=(.88, .70, .55), hair=(.95, .80, .25),
                                     shirt=(.95, .95, .96), pants=(.90, .90, .92),
                                     accent=(.95, .78, .2), pattern="robe", seed=31)


# ----------------------------------------------------------------------------
# shot worlds
# ----------------------------------------------------------------------------
def world_village():
    w = base_world(192, 72, 192)
    y = 12
    scenes.flat_ground(w, y=y, top=1, sub=2)
    # tiled path in front of the camera (green / terracotta squares)
    r = np.random.default_rng(4)
    for x in range(56, 160, 4):
        for z in range(150, 190, 4):
            v = r.random()
            if v < 0.45:
                w.box(x, y - 1, z, x + 4, y, z + 4, 12)
            elif v < 0.55:
                w.box(x, y - 1, z, x + 4, y, z + 4, 19)
    # big timber house on the right
    scenes.house(w, 108, 116, 150, 172, y=y, wall=7, roof=13, plaster=14, height=9,
                 window=15, wainscot=8, axis="z")
    w.box(104, y, 118, 108, y + 10, 170, 5)
    w.box(108, y + 9, 114, 150, y + 10, 118, 8)     # balcony beam
    w.box(112, y + 5, 116, 140, y + 6, 118, 8)
    # left houses
    scenes.house(w, 36, 112, 78, 148, y=y, wall=7, roof=13, plaster=14, height=8,
                 window=15, wainscot=8, axis="x")
    scenes.wall_run(w, 20, 146, 68, 150, y=y, h=2, block=4, pillar=5, pillar_every=12)
    scenes.wall_run(w, 104, 146, 140, 150, y=y, h=2, block=4, pillar=5, pillar_every=12)
    # trees
    for (x, z, h, lf) in [(92, 132, 14, 9), (74, 168, 11, 9), (140, 176, 12, 22),
                          (44, 160, 10, 22), (162, 140, 12, 9), (60, 120, 10, 9)]:
        scenes.tree(w, x, z, y=y, h=h, leaf=lf, wide=3)
    # distant castle/towers on the horizon
    scenes.tower(w, 62, 88, 5, y, 22, block=25, roof=13)
    scenes.tower(w, 96, 84, 4, y, 16, block=25, roof=23)
    scenes.tower(w, 150, 96, 6, y, 18, block=14, roof=13)
    w.box(70, y, 84, 96, y + 10, 92, 25)
    # greenery
    rng = np.random.default_rng(9)
    for _ in range(240):
        x = int(rng.integers(2, 188))
        z = int(rng.integers(126, 190))
        if rng.random() < 0.5:
            w.set(x, y, z, 20)
    return w, y


def scene_village():
    w, y = world_village()
    sc = Scene(w, sky_top=(0.32, 0.55, 0.95), sky_hor=(0.78, 0.88, 0.98),
               sky_ground=(0.66, 0.70, 0.62), fog_start=80, fog_end=210,
               cloud_scale=18.0, cloud_y=150, sky_tint=(1.06, 1.05, 1.0),
               sun=(0.5, 0.82, 0.28))
    yb = y
    scenes.player(sc, (88.5, 152.5, yb), SKINS["white_knight"], 1.05)
    scenes.player(sc, (100.5, 153.0, yb), SKINS["purple"], 1.0)
    scenes.player(sc, (76.5, 153.5, yb), SKINS["striped"], 1.0)
    scenes.player(sc, (114.0, 152.0, yb), SKINS["santa"], 1.0)
    scenes.player(sc, (72.0, 158.5, yb), SKINS["black_armor"], 1.12)
    scenes.player(sc, (96.0, 149.0, yb), SKINS["blue_knight"], 1.0)
    return sc


def scene_castle_court():
    w = base_world(128, 64, 128)
    y = 10
    scenes.flat_ground(w, y=y, top=5, sub=5)
    # courtyard floor tiles: alternating salmon / stone
    for x in range(0, 128, 4):
        for z in range(0, 128, 4):
            v = (x // 4 + z // 4) % 3
            if v == 0:
                w.box(x, y - 1, z, x + 4, y, z + 4, 19)
            elif v == 1:
                w.box(x, y - 1, z, x + 4, y, z + 4, 3)
    scenes.wall_run(w, 0, 26, 128, 32, y=y, h=12, block=5, pillar=18, pillar_every=14)
    # arches
    for x in (14, 62, 104):
        w.box(x, y, 34, x + 16, y + 10, 38, 18)
        w.box(x + 3, y, 34, x + 13, y + 7, 38, 0)
    scenes.tower(w, 20, 20, 6, y, 16, block=5, roof=23)
    scenes.tower(w, 108, 22, 6, y, 18, block=5, roof=23)
    # glowing beacon + sword
    w.box(52, y, 26, 60, y + 5, 34, 18)
    for i in range(7):
        w.box(55, y + 5 + i, 29, 57, y + 6 + i, 31, 16 if i % 2 else 17)
    w.box(56, y + 12, 29, 57, y + 14, 31, 17)
    # banners
    for x in (30, 86):
        w.box(x, y + 6, 34, x + 1, y + 12, 35, 24)
    scenes.hedge(w, 0, 46, 20, 60, y=y, h=2, block=9)
    scenes.tree(w, 100, 60, y=y, h=9, leaf=22, wide=2)
    scenes.tree(w, 24, 62, y=y, h=10, leaf=22, wide=2)
    sc = Scene(w, sky_top=(0.33, 0.60, 0.95), sky_hor=(0.72, 0.90, 0.99),
               sky_ground=(0.60, 0.70, 0.60), fog_start=60, fog_end=150,
               cloud_scale=8.0, cloud_y=120, sky_tint=(1.05, 1.06, 1.04),
               sun=(0.45, 0.85, 0.25))
    scenes.player(sc, (56, 60, y), SKINS["purple"], 1.0)
    scenes.player(sc, (38, 56, y), SKINS["gold_king"], 1.02)
    scenes.player(sc, (46, 48, y), SKINS["striped"], 1.0)
    return sc


def scene_porch():
    w = base_world(96, 56, 96)
    y = 10
    scenes.flat_ground(w, y=y, top=5, sub=5)
    # stone path
    w.box(36, y - 1, 22, 56, y, 60, 25)
    # cottage facade: plaster with timber framing, door and windows
    fx0, fx1, fz = 18, 78, 18
    w.box(fx0, y, fz, fx1, y + 8, fz + 3, 14)
    for xx in range(fx0, fx1, 6):
        w.box(xx, y, fz, xx + 1, y + 8, fz + 3, 8)
    w.box(fx0, y + 3, fz, fx1, y + 4, fz + 3, 8)
    w.box(fx0, y, fz, fx1, y + 1, fz + 3, 8)
    # door opening with dark interior
    w.box(40, y, fz, 48, y + 6, fz + 3, 0)
    w.box(40, y, fz + 2, 48, y + 6, fz + 3, 21)
    # windows
    for (wx, wz) in [(24, fz), (56, fz)]:
        w.box(wx, y + 3, wz, wx + 6, y + 6, wz + 1, 15)
    # roof overhang
    w.box(12, y + 8, fz - 2, 84, y + 9, fz + 8, 13)
    w.box(16, y + 9, fz - 1, 80, y + 11, fz + 6, 13)
    # porch posts
    for xx in (20, 36, 52, 74):
        w.box(xx, y, fz - 3, xx + 2, y + 8, fz, 8)
    # crates / barrels at the sides
    w.box(22, y, 26, 28, y + 3, 32, 7)
    w.box(30, y, 24, 35, y + 2, 29, 21)
    w.box(58, y, 26, 64, y + 3, 32, 7)
    # hedge and tree framing on the right
    scenes.hedge(w, 70, 30, 96, 36, y=y, h=2, block=9)
    scenes.tree(w, 84, 44, y=y, h=9, leaf=9, wide=3)
    sc = Scene(w, sky_top=(0.45, 0.66, 0.95), sky_hor=(0.80, 0.88, 0.96),
               sky_ground=(0.70, 0.66, 0.55), fog_start=50, fog_end=130,
               cloud_scale=14.0, cloud_y=110, sky_tint=(1.02, 1.0, 0.98),
               sun=(0.5, 0.8, 0.3))
    scenes.player(sc, (44, 26, y), SKINS["redblue"], 1.0)
    scenes.player(sc, (54, 30, y), SKINS["striped"], 0.95)
    return sc


def scene_house_wheat():
    w = base_world(160, 64, 160)
    y = 10
    scenes.flat_ground(w, y=y, top=1, sub=2)
    scenes.house(w, 40, 40, 120, 96, y=y, wall=7, roof=13, plaster=14, height=6,
                 window=15, wainscot=8, axis="x")
    w.box(30, y, 36, 130, y + 1, 44, 5)
    scenes.wheat_field(w, 44, 100, 116, 124, y=y)
    scenes.hedge(w, 0, 20, 40, 30, y=y, h=2, block=9)
    for (x, z) in [(20, 60), (132, 70), (24, 120), (140, 120), (60, 22)]:
        scenes.tree(w, x, z, y=y, h=9, leaf=9, wide=2)
    scenes.tower(w, 76, 18, 5, y, 16, block=25, roof=13)
    sc = Scene(w, sky_top=(0.34, 0.57, 0.95), sky_hor=(0.76, 0.88, 0.98),
               sky_ground=(0.62, 0.66, 0.56), fog_start=70, fog_end=170,
               cloud_scale=9.0, cloud_y=130, sky_tint=(1.03, 1.03, 1.0),
               sun=(0.5, 0.8, 0.3))
    scenes.player(sc, (62, 104, y), SKINS["redblue"], 0.8)
    scenes.player(sc, (96, 106, y), SKINS["blue_knight"], 0.8)
    return sc


def scene_field():
    """Wide grass field with players on pedestals, castle in the distance."""
    w = base_world(192, 72, 192)
    y = 12
    scenes.flat_ground(w, y=y, top=1, sub=2)
    # rolling detail: patches of coarse dirt and flowers
    rng = np.random.default_rng(21)
    for _ in range(900):
        x = int(rng.integers(0, 190))
        z = int(rng.integers(40, 190))
        if rng.random() < 0.3:
            w.set(x, y - 1, z, 29)
    # stone wall to the right
    scenes.wall_run(w, 168, 40, 174, 160, y=y, h=3, block=5, pillar=4, pillar_every=14)
    # distant castle
    scenes.tower(w, 60, 24, 7, y, 22, block=25, roof=13)
    scenes.tower(w, 82, 20, 5, y, 18, block=14, roof=23)
    scenes.tower(w, 40, 26, 5, y, 16, block=25, roof=13)
    w.box(46, y, 20, 78, y + 12, 30, 14)
    w.box(44, y + 12, 18, 80, y + 16, 32, 13)
    # big tree near the camera
    scenes.tree(w, 118, 96, y=y, h=16, leaf=9, wide=4)
    scenes.tree(w, 24, 70, y=y, h=10, leaf=22, wide=2)
    # pedestals with players
    for (x, z, sk) in [(64, 78, "striped"), (88, 74, "purple"), (108, 80, "santa"),
                       (32, 86, "green_hood"), (132, 66, "white_knight")]:
        scenes.pedestal(w, x, z, y=y, block=5)
    scenes.ground_detail(w, y, 4, 100, 188, 188, seed=41, flowers=140, patches=80)
    sc = Scene(w, sky_top=(0.32, 0.56, 0.95), sky_hor=(0.74, 0.87, 0.98),
               sky_ground=(0.60, 0.66, 0.55), fog_start=80, fog_end=210,
               cloud_scale=15.0, cloud_y=150, sky_tint=(1.02, 1.03, 1.0),
               sun=(0.5, 0.82, 0.28))
    for (x, z, sk) in [(64, 78, "striped"), (88, 74, "purple"), (108, 80, "santa"),
                       (32, 86, "green_hood"), (132, 66, "white_knight")]:
        scenes.player(sc, (x + 0.5, z + 0.5, y + 2), SKINS[sk], 0.85)
    return sc


def scene_castle():
    """Big timber-and-stone castle complex seen across a lawn."""
    w = base_world(224, 88, 224)
    y = 12
    scenes.flat_ground(w, y=y, top=1, sub=2)
    # plaza
    w.box(20, y - 1, 60, 200, y, 150, 12)
    w.box(24, y - 1, 64, 196, y + 0, 146, 25)
    scenes.wall_run(w, 20, 160, 200, 164, y=y, h=2, block=5, pillar=4, pillar_every=12)
    # main keep with tower + spire
    scenes.house(w, 58, 74, 104, 128, y=y, wall=14, roof=13, plaster=14, height=15,
                 window=15, wainscot=8, axis="z")
    scenes.house(w, 108, 66, 160, 130, y=y, wall=14, roof=13, plaster=14, height=19,
                 window=15, wainscot=8, axis="z")
    scenes.house(w, 96, 116, 132, 146, y=y, wall=7, roof=13, plaster=14, height=10,
                 window=15, wainscot=8, axis="x")
    scenes.tower(w, 112, 100, 8, y, 34, block=5, roof=23)
    w.box(109, y + 34, 97, 116, y + 46, 104, 13)
    w.box(111, y + 46, 99, 114, y + 50, 102, 13)
    scenes.tower(w, 156, 92, 6, y, 26, block=14, roof=13)
    scenes.tower(w, 52, 88, 6, y, 24, block=5, roof=23)
    scenes.tower(w, 86, 112, 5, y, 20, block=5, roof=13)
    # side wings
    scenes.house(w, 40, 84, 70, 116, y=y, wall=7, roof=13, plaster=14, height=8,
                 window=15, wainscot=8, axis="x")
    scenes.house(w, 150, 84, 194, 116, y=y, wall=7, roof=13, plaster=14, height=9,
                 window=15, wainscot=8, axis="x")
    # trees
    for (x, z, h) in [(24, 128, 18), (52, 140, 16), (96, 144, 17), (140, 142, 16),
                      (176, 138, 18), (200, 124, 16), (16, 90, 14), (208, 96, 14)]:
        scenes.tree(w, x, z, y=y, h=h, leaf=22, wide=3)
    for (x, z, h) in [(34, 170, 20), (70, 176, 19), (120, 172, 21), (170, 174, 20)]:
        scenes.tree(w, x, z, y=y, h=h, leaf=9, wide=4)
    for (x, z, h) in [(10, 186, 22), (214, 182, 21)]:
        scenes.tree(w, x, z, y=y, h=h, leaf=22, wide=4)
    # remote hills
    for (cx, cz, r, h) in [(30, 20, 24, 10), (200, 24, 26, 12)]:
        scenes.hill(w, cx, cz, r, h, block=1)
    scenes.ground_detail(w, y, 6, 156, 216, 220, seed=51, flowers=160, patches=70)
    sc = Scene(w, sky_top=(0.30, 0.55, 0.96), sky_hor=(0.78, 0.89, 0.99),
               sky_ground=(0.64, 0.70, 0.58), fog_start=90, fog_end=240,
               cloud_scale=16.0, cloud_y=170, sky_tint=(1.03, 1.04, 1.01),
               sun=(0.5, 0.82, 0.28))
    for (x, z, sk) in [(40, 130, "striped"), (60, 128, "purple"), (176, 126, "santa"),
                       (196, 130, "black_armor"), (150, 124, "white_knight")]:
        scenes.pedestal(w, x, z, y=y, block=5)
        scenes.player(sc, (x + 0.5, z + 0.5, y + 2), SKINS[sk], 0.8)
    return sc


def scene_pedestal():
    """Closer shot: player on a stone pedestal with a nametag, wall behind."""
    w = base_world(128, 64, 128)
    y = 10
    scenes.flat_ground(w, y=y, top=1, sub=2)
    scenes.wall_run(w, 0, 40, 128, 44, y=y, h=4, block=5, pillar=4, pillar_every=10)
    scenes.house(w, 10, 12, 70, 38, y=y, wall=7, roof=13, plaster=14, height=7,
                 window=15, wainscot=8, axis="x")
    scenes.house(w, 74, 12, 122, 38, y=y, wall=7, roof=13, plaster=14, height=8,
                 window=15, wainscot=8, axis="z")
    scenes.tree(w, 30, 60, y=y, h=9, leaf=9, wide=2)
    scenes.tree(w, 96, 58, y=y, h=8, leaf=9, wide=2)
    for (x, z) in [(16, 70), (112, 72), (60, 90)]:
        scenes.tree(w, x, z, y=y, h=10, leaf=22, wide=2)
    scenes.pedestal(w, 62, 62, y=y, block=5)
    scenes.ground_detail(w, y, 4, 46, 124, 124, seed=31, flowers=70, patches=40)
    sc = Scene(w, sky_top=(0.34, 0.58, 0.96), sky_hor=(0.76, 0.88, 0.99),
               sky_ground=(0.62, 0.68, 0.56), fog_start=70, fog_end=170,
               cloud_scale=9.0, cloud_y=130, sky_tint=(1.03, 1.03, 1.0),
               sun=(0.5, 0.8, 0.3))
    scenes.player(sc, (62.5, 62.5, y + 2), SKINS["redblue"], 0.9)
    return sc


def scene_wood_bg():
    """Dark wooden table background for the map shot."""
    w = base_world(96, 32, 96)
    w.box(0, 0, 0, 96, 32, 96, 7)
    for x in range(0, 96, 16):
        w.box(x, 0, 0, x + 1, 32, 96, 21)
    sc = Scene(w, sky_top=(0.10, 0.07, 0.04), sky_hor=(0.16, 0.11, 0.07),
               sky_ground=(0.12, 0.08, 0.05), fog_start=12, fog_end=60,
               cloud_scale=6.0, cloud_y=8, clouds=False, sky_tint=(0.95, 0.9, 0.85),
               sun=(0.5, 0.8, 0.3))
    return sc


def scene_night():
    w = base_world(112, 64, 112)
    y = 10
    scenes.flat_ground(w, y=y, top=1, sub=2)
    scenes.house(w, 20, 20, 80, 60, y=y, wall=7, roof=13, plaster=14, height=7,
                 window=15, wainscot=8, axis="x")
    scenes.tree(w, 96, 80, y=y, h=10, leaf=9, wide=2)
    scenes.tree(w, 20, 88, y=y, h=9, leaf=22, wide=2)
    # lanterns for warm pools of light
    for (lx, lz) in [(30, 30), (26, 44), (58, 34), (74, 52)]:
        scenes.lantern_post(w, lx, lz, y=y, h=3)
    sc = Scene(w, sky_top=(0.02, 0.03, 0.07), sky_hor=(0.06, 0.07, 0.12),
               sky_ground=(0.03, 0.03, 0.05), fog_start=14, fog_end=70,
               cloud_scale=10.0, cloud_y=110, sky_tint=(0.48, 0.50, 0.62),
               clouds=False, sun=(-0.3, 0.9, 0.2))
    return sc


# ----------------------------------------------------------------------------
# camera paths (per segment)
# ----------------------------------------------------------------------------
def lerp(a, b, t):
    return a + (b - a) * np.clip(t, 0, 1)


def ease(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def cam_village(f, f0, f1):
    """Slow lateral drift + push-in across the courtyard."""
    u = (f - f0) / max(f1 - f0, 1)
    z = lerp(164.0, 160.0, ease(u))
    x = lerp(96.0, 92.0, ease(u))
    y = lerp(15.05, 15.25, ease(u))
    cam = Camera((x, y, z), lerp(1.0, -1.5, ease(u)), lerp(-2.0, -0.8, ease(u)), fov=62)
    return cam


def cam_castle_court(f, f0, f1):
    u = (f - f0) / max(f1 - f0, 1)
    cam = Camera((lerp(64, 74, ease(u)), 13.2, lerp(74, 66, ease(u))),
                 lerp(-4, 4, u), lerp(-1.0, 2.0, u), fov=68)
    return cam


def cam_porch(f, f0, f1):
    u = (f - f0) / max(f1 - f0, 1)
    cam = Camera((lerp(52, 46, ease(u)), 12.4, lerp(56, 50, ease(u))),
                 lerp(-8, -3, u), lerp(0.0, 1.5, u), fov=64)
    return cam


def cam_house_wheat(f, f0, f1):
    u = (f - f0) / max(f1 - f0, 1)
    cam = Camera((lerp(100, 104, u), 13.6, lerp(140, 134, u)),
                 lerp(-1, 1, u), lerp(-1.5, 0.5, u), fov=66)
    return cam


def cam_field(f, f0, f1):
    u = (f - f0) / max(f1 - f0, 1)
    cam = Camera((lerp(96, 92, u), 14.6, lerp(150, 143, u)),
                 lerp(-3, 3, u) + 1.5 * np.sin(u * 6.0),
                 lerp(-2.0, 1.0, u) + 0.8 * np.sin(u * 9.0), fov=68)
    return cam


def cam_wood(f, f0, f1):
    u = (f - f0) / max(f1 - f0, 1)
    return Camera((48, 16, lerp(30, 26, ease(u))), 0, -8, fov=70)


def cam_castle_wide(f, f0, f1):
    u = (f - f0) / max(f1 - f0, 1)
    x = lerp(74, 152, ease(u))
    z = lerp(196, 192, u)
    return Camera((x, 16.2, z), lerp(-5, 5, u) + 5 * (x - 112) / 78,
                  lerp(-1.0, 1.5, u), fov=62)


def cam_pedestal(f, f0, f1):
    u = (f - f0) / max(f1 - f0, 1)
    return Camera((lerp(59, 61, ease(u)), 12.6, lerp(70, 67, ease(u))),
                  lerp(-2, 0, u), lerp(1.0, 2.5, u), fov=66)


def cam_night(f, f0, f1):
    u = (f - f0) / max(f1 - f0, 1)
    return Camera((lerp(50, 52, u), 12.4, lerp(90, 86, u)), lerp(0, 2, u), 0.0, fov=66)


# ----------------------------------------------------------------------------
# captions
# ----------------------------------------------------------------------------
CAPTIONS = [
    (0.00, 2.10, ["For years, people have joined Minecraft", "servers claiming to be the deadliest"]),
    (2.30, 7.07, ["players. But what would happen if 100 of", "the real deadliest Minecraft players"]),
    (7.27, 12.10, ["were all invited to the same server with", "the goal to be the last player standing?"]),
    (12.30, 15.70, ["Where to survive, they'll have to create", "some of the best traps ever seen in"]),
    (15.90, 18.77, ["Minecraft, build secure bases with their", "trustworthy teammates, and race to craft"]),
    (18.97, 20.63, ["legendary weapons to help prove", "themselves as the best players in the"]),
    (20.83, 24.40, ["world. Well, today I dropped 100 players", "into this map for the deadliest"]),
    (24.60, 28.57, ["Minecraft Hunger Games of all time. This", "was by far my hardest challenge yet and"]),
    (28.77, 33.77, ["turned out to be one of the craziest", "stories I have ever been a part of. But"]),
    (33.97, 37.87, ["will I be the last one standing in my", "third annual Hunger Games? Well, with"]),
    (38.07, 42.67, ["only one life, 3 years of preparation", "was about to be put to the test."]),
    (42.87, 48.00, [">> Wait, wait. I'm running it.", ">> Let's go."]),
    (48.20, 50.97, [">> Oh, this is what I've been waiting all", "year for, stuff. Let's get stuff!"]),
    (51.17, 53.87, [">> This is what we've all been waiting for.", ">> What is this?"]),
    (54.07, 57.97, [">> Dead spawn.", ">> Where is the chest?"]),
    (58.00, 59.60, [">> Where is the chest?"]),
    (59.70, 60.30, [">> Where are the chest? Oh, they're in the", "they're in the very middle."]),
]


def caption_at(t):
    best = None
    for (t0, t1, lines) in CAPTIONS:
        if t0 - 0.001 <= t <= t1:
            best = (t0, t1, lines)
            break
    if best is None:
        return None, 0.0
    t0, t1, lines = best
    a = 1.0
    fade = 0.10
    if t < t0 + fade:
        a = (t - t0) / fade
    if t > t1 - fade:
        a = max(0.0, (t1 - t) / fade)
    return lines, float(np.clip(a, 0, 1))


# ----------------------------------------------------------------------------
# segment table
# ----------------------------------------------------------------------------
def build_segments():
    segs = []

    def add(t0, t1, scene_fn, cam_fn, kind, **kw):
        segs.append(dict(t0=t0, t1=t1, scene=scene_fn, cam=cam_fn, kind=kind, **kw))

    add(0.00, 12.10, scene_village, cam_village, "art")
    add(12.10, 15.90, scene_castle_court, cam_castle_court, "art")
    add(15.90, 18.77, scene_porch, cam_porch, "art")
    add(18.77, 20.23, scene_house_wheat, cam_house_wheat, "art")
    add(20.23, 24.60, scene_field, cam_field, "game", chat=True)
    add(24.60, 28.57, scene_wood_bg, cam_wood, "map")
    add(28.57, 33.47, scene_field, cam_field, "game", chat=True)
    add(33.47, 37.87, scene_castle, cam_castle_wide, "game_soft")
    add(37.87, 42.87, scene_castle, cam_castle_wide, "game_blur", toast="active")
    add(42.87, 48.00, scene_castle, cam_castle_wide, "game_blur", chat=True)
    add(48.00, 51.00, scene_castle, cam_castle_wide, "game_soft")
    add(51.00, 59.00, scene_pedestal, cam_pedestal, "game", nametag="Sword4000")
    add(59.00, 60.30, scene_night, cam_night, "night", debug=True)
    return segs


CHAT_SCRIPT = {
    20.5: ["<Doctor_Kramer_HDD> gl hf", "<DrDukeYT> 30 kills just from me"],
    21.4: ["PettyGhost joined the game", ">> Wait, wait. I'm running it."],
    22.2: [">> Let's go.", "<Drmeliodas_> PVP will be enabled in 60 seconds"],
    23.4: [">> Oh, this is what I've been waiting all", "year for, stuff. Let's get stuff!"],
    28.9: [">> This is what we've all been waiting for.", ">> What is this?"],
    30.2: ["<MinerMike> got 12 kills", ">> Dead spawn"],
    31.0: [">> Where is the chest?"],
    44.0: [">> Dead spawn", ">> Where is the chest?"],
}


def chat_lines_at(t):
    keys = [k for k in CHAT_SCRIPT if k <= t + 1e-6]
    if not keys:
        return None
    k = max(keys)
    if t - k > 6.0:
        return None
    return CHAT_SCRIPT[k]


# ----------------------------------------------------------------------------
def seg_at(segs, t):
    for s in segs:
        if s["t0"] - 1e-9 <= t < s["t1"] - 1e-9:
            return s
    return segs[-1]


def render_frame(scene, cam, seg, t, f):
    img = scene.render(cam, RW, RH)
    im = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
    im = im.resize((1920, 1080), Image.BICUBIC)
    img = np.array(im).astype(np.float32) / 255.0

    kind = seg["kind"]
    if kind == "art":
        img = ov.blur(img, 1.1)
        img = ov.grade(img, gain=1.02, contrast=1.06, sat=1.20)
        img = img * np.array([1.10, 1.02, 0.90], np.float32)
    elif kind == "game":
        img = ov.blur(img, 0.6)
        img = ov.grade(img, gain=1.03, contrast=1.08, sat=1.10)
    elif kind == "game_soft":
        img = ov.blur(img, 2.2)
        img = ov.grade(img, gain=1.02, contrast=1.05, sat=1.08)
    elif kind == "game_blur":
        img = ov.blur(img, 11.0)
        img = ov.grade(img, gain=1.0, contrast=1.02, sat=1.02)
    elif kind == "map":
        img = ov.grade(img, gain=1.35, contrast=1.0, sat=1.0)
    elif kind == "night":
        img = ov.grade(img, gain=1.0, contrast=1.02, sat=0.95)

    img = ov.vignette(img, 0.32 if kind == "art" else 0.38, 2.0)

    c = CALIB.get(kind)
    if c:
        g = np.array(c["gain"], np.float32)
        ct = np.array(c["contrast"], np.float32)
        img = np.clip((img - 0.5) * ct + 0.5, 0, 1) * g

    # ---- overlays
    if kind == "map":
        img = ov.draw_map_item(img)

    if kind in ("game", "game_soft", "game_blur"):
        sel = int((f // 45) % 9)
        img = ov.draw_hud(img, t, show=True, hearts=18, food=17, sel=sel,
                          xp=(f % 45) / 45.0)
        img = ov.draw_crosshair(img)
        cl = chat_lines_at(t) if seg.get("chat") else None
        if cl:
            img = ov.draw_chat(img, cl)
        if seg.get("nametag"):
            img = ov.draw_nametag(img, seg["nametag"], 960, 300, 1.15)
    if kind == "night":
        img = ov.draw_hud(img, t, show=True, hearts=10, food=12)
        img = ov.draw_debug_text(img, [
            ("Minecraft 1.21.4 (vanilla)", (220, 220, 220)),
            ("53 fps T: 60 vsync fancy", (170, 170, 170)),
            ("C: 128/1024, E: 12/64", (170, 170, 170)),
            ("XYZ: 12.516 / 64.00000 / -88.203", (200, 200, 200)),
            ("Block: 12 64 -89  Chunk: 0 4 -6", (200, 200, 200)),
            ("Facing: north (Towards negative Z)", (200, 200, 200)),
            ("Biome: minecraft:plains", (140, 200, 140)),
        ])
    if seg.get("toast") == "active" and 37.9 <= t <= 40.6:
        a = 1.0 if t < 40.0 else max(0.0, (40.6 - t) / 0.6)
        img = ov.draw_toast(img, "Difficulty: ", "Hardcore", alpha=a)

    if t < 1.2:
        img = ov.draw_youtube_ui(img, t, show_progress=True, alpha=1.0)
    elif t < 6.2:
        img = ov.draw_youtube_ui(img, t, show_progress=True, alpha=1.0)
    elif t > 58.9:
        img = ov.draw_youtube_ui(img, t, show_progress=True,
                                 timecode="1:01 / 2:36:10", alpha=1.0)
    else:
        img = ov.draw_youtube_ui(img, t, show_progress=False, alpha=0.0)

    lines, a = caption_at(t)
    if lines and a > 0:
        img = ov.draw_caption(img, lines, a)

    return np.clip(img, 0, 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="out/video.mp4")
    ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--end", type=int, default=NF)
    ap.add_argument("--crf", type=int, default=20)
    args = ap.parse_args()

    ov.load_fonts()
    init_skins()
    load_calib()
    segs = build_segments()
    cache = {}

    import imageio_ffmpeg
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [ff, "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1920x1080",
           "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264", "-preset", "medium",
           "-crf", str(args.crf), "-pix_fmt", "yuv420p", "-movflags", "+faststart",
           args.out]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL)

    for f in range(args.start, args.end):
        t = f / FPS
        seg = seg_at(segs, t)
        key = id(seg)
        if key not in cache:
            cache[key] = seg["scene"]()
        sc = cache[key]
        f0 = seg["t0"] * FPS
        f1 = seg["t1"] * FPS
        cam = seg["cam"](f, f0, f1)
        img = render_frame(sc, cam, seg, t, f)
        proc.stdin.write((np.clip(img, 0, 1) * 255).astype(np.uint8).tobytes())
        if f % 60 == 0:
            print(f"frame {f}/{args.end} t={t:.2f}s", flush=True)
    proc.stdin.close()
    proc.wait()
    print("done", args.out)


if __name__ == "__main__":
    main()

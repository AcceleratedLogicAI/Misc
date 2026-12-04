"""scenes2.py - shots 02..14 (compact builds)"""
import math
import numpy as np
from worldio import Frame
import textures as T
from scenes import (mc_boxes, oak_tree, spruce_tree, ground, build_skins,
                    build_items, soft_clouds, blocky_clouds)

G = 30  # ground top for outdoor scenes


# ------------------------------------------------- shared builders
def _base_world(w=160, h=72, d=160):
    from worldio import World
    return World(w, h, d)


def _vanilla_outdoor(w, sky_fog=(0.55, 0.75, 1.0), grass_c=(95, 155, 60), dirt_c=(130, 95, 60)):
    gt = w.add_type(T.concrete(grass_c), T.grass_side(), T.concrete(dirt_c))
    return gt


def _set_gameplay(f, idx, clouds=True):
    f.sun = (0.4, 0.8, 0.3, 1.0, 0.97, 0.92, 1.0)
    f.sky = (0.475, 0.64, 0.976, 0.75, 0.85, 1.0, 0.44, 0.50, 0.52)
    f.fog = (0.78, 0.87, 1.0, 0.0035)
    f.shade = (1.0, 0.86, 0.92, 0.86)
    f.flags = (0, 1)   # flat vanilla look
    f.shadow = (0, 1, 1, 0.0, 1.0)
    f.dof = (0, 0, 0)
    if clouds:
        f.cloud = (90.0, 0.5, idx * 0.008, 0.0, 1.0, 1.0, 1.0, 0.0)


def _set_cine(f, sky, fog, sun=(-0.45, 0.75, 0.4, 1.1, 1.0, 0.92, 1.2)):
    f.sun = sun
    f.sky = sky
    f.fog = fog
    f.shade = (1.0, 0.55, 0.70, 0.85)
    f.flags = (1, 1)
    f.shadow = (1, 1, 2, 0.05, 0.85)
    f.dof = (0, 0, 0)


# ------------------------------------------------- S02 forest (351-476)
def scene02():
    w = _base_world()
    gt = _vanilla_outdoor(w, grass_c=(90, 150, 55))
    dirt = w.add_type(T.dirt())
    log = w.add_type(T.log_top((110, 85, 50), (160, 130, 85)), T.log_side((95, 70, 42), (150, 120, 80)))
    leaf = w.add_type(T.leaves((60, 130, 50)))
    leaf2 = w.add_type(T.leaves((95, 175, 70)))
    stone = w.add_type(T.stone())
    rs = np.random.default_rng(9)
    w.fill(0, G - 5, 0, 159, G, 159, gt)
    # gentle mound center
    for z in range(30, 120):
        for x in range(20, 140):
            hgt = int(2.5 * math.exp(-((x - 80) ** 2 + (z - 70) ** 2) / 1400))
            for k in range(hgt):
                w.blocks[z, G + 1 + k, x] = gt
    # big trees all around (canopy fills top)
    for (tx, tz, th, tr) in [(30, 60, 14, 3), (60, 85, 16, 3), (95, 75, 15, 3),
                             (120, 95, 13, 2), (45, 110, 17, 3), (85, 120, 14, 3),
                             (15, 90, 12, 2), (135, 60, 14, 3), (70, 55, 12, 2)]:
        base = G
        # find mound height
        for yy in range(G, G + 6):
            if w.blocks[tz, yy, tx] == gt:
                base = yy
        oak_tree(w, tx, base + 1, tz, th, log, leaf if (tx + tz) % 2 else leaf2, r=tr)
    # foreground bushes
    for _ in range(14):
        bx = int(rs.integers(35, 130)); bz = int(rs.integers(45, 95))
        w.fill(bx, G + 1, bz, bx + int(rs.integers(1, 3)), G + 2, bz + int(rs.integers(1, 3)), leaf2)
    # gray stones
    w.box(100, G + 1, 66, 3, 2, 3, stone)
    w.box(55, G + 1, 70, 2, 1, 3, stone)
    soft_clouds(w, seed=21, size=256)
    skins = build_skins(w)
    items = build_items(w)
    return w, skins, items, dict(G=G)


def frame02(idx, ctx):
    w, skins, items, meta = ctx
    f = Frame(f"recon/out/s02/f{idx:05d}.png")
    t = idx / 30.0
    f.add_cam(80, G + 2.55, 44, 18, 9, 52)
    _set_cine(f, sky=(0.10, 0.50, 0.75, 0.45, 0.75, 0.92, 0.55, 0.70, 0.85),
              fog=(0.90, 0.96, 1.0, 0.0045),
              sun=(-0.35, 0.8, 0.3, 1.25, 1.2, 0.85, 1.15))
    f.cloud = (140.0, 0.5, idx * 0.006, 0.0, 1.0, 1.0, 1.0, 0.5)
    # blue char standing mid-left on grass
    sway = 4 * math.sin(t * 1.6)
    f.boxes += mc_boxes(skins["blue"], 74, G + 1, 56, 160,
                        dict(arm_l=4 + sway, arm_r=-4 - sway, leg_l=2, leg_r=-2,
                             head_yaw=8 * math.sin(t * 0.9)))
    # second char further back right (dark)
    if idx >= 380:
        f.boxes += mc_boxes(skins["purple"], 95, G + 1, 78, 120,
                            dict(arm_l=-6, arm_r=6))
    return f


# ------------------------------------------------- S03 interior (477-512)
def scene03():
    w = _base_world()
    dirt = w.add_type(T.dirt())
    sbrick = w.add_type(T.stone_bricks())
    planks = w.add_type(T.planks((175, 135, 90)))
    dplanks = w.add_type(T.planks((105, 72, 44)))
    stone = w.add_type(T.stone())
    craft = w.add_type(T.crafting_top())
    glow = w.add_type(T.glowstone())
    book = w.add_type(T.bookshelf())
    # floor y=G
    w.fill(0, G - 3, 0, 159, G, 159, sbrick)
    # walls: back wall z=90, left x=20, right x=140
    w.box(20, G + 1, 90, 120, 30, 4, planks)
    w.box(20, G + 1, 40, 4, 30, 54, planks)
    w.box(136, G + 1, 40, 4, 30, 54, planks)
    # ceiling
    w.fill(20, G + 31, 40, 140, G + 33, 94, dplanks)
    # stone accents on back wall
    for bx in range(24, 136, 16):
        w.box(bx, G + 1, 88, 6, 10, 2, stone)
    # crafting table front-left
    w.box(52, G + 1, 62, 4, 3, 4, craft)
    # glowstone lamp right
    w.box(120, G + 20, 86, 3, 3, 3, glow)
    # bookshelf right-back
    w.box(128, G + 1, 84, 4, 8, 3, book)
    # doorway right (dark opening)
    w.box(136, G + 1, 56, 4, 12, 10, dplanks)
    skins = build_skins(w)
    items = build_items(w)
    return w, skins, items, dict(G=G)


def frame03(idx, ctx):
    w, skins, items, meta = ctx
    f = Frame(f"recon/out/s03/f{idx:05d}.png")
    t = (idx - 477) / 30.0
    f.add_cam(78, G + 2.55, 46, 5, -2, 55)
    _set_cine(f, sky=(0.1, 0.1, 0.12, 0.1, 0.1, 0.12, 0.1, 0.1, 0.12),
              fog=(0.06, 0.05, 0.05, 0.012),
              sun=(-0.3, 0.5, 0.5, 0.55, 0.5, 0.45, 0.7))
    f.dof = (0, 0, 0)
    # white char walking left->right mid
    e = min(1.0, (idx - 477) / 36)
    swing = math.sin(t * 10)
    f.boxes += mc_boxes(skins["white"], 60 + e * 16, G + 1, 66, 95,
                        dict(arm_l=25 * swing, arm_r=-25 * swing,
                             leg_l=-25 * swing, leg_r=25 * swing))
    return f


# ------------------------------------------------- S04 japanese house (513-562)
def scene04():
    w = _base_world()
    gt = _vanilla_outdoor(w, grass_c=(70, 120, 50), dirt_c=(110, 85, 55))
    stone = w.add_type(T.stone())
    gravel = w.add_type(T.gravel())
    planks = w.add_type(T.planks((185, 145, 95)))
    dplanks = w.add_type(T.planks((95, 65, 40)))
    roofm = w.add_type(T.planks((60, 55, 50), dark=(35, 32, 30)))
    orange = w.add_type(T.concrete((235, 150, 55)))
    glass = w.add_type(T.glass())
    log = w.add_type(T.log_top((110, 85, 50), (160, 130, 85)), T.log_side((95, 70, 42), (150, 120, 80)))
    leaf = w.add_type(T.leaves((60, 130, 50)))
    w.fill(0, G - 5, 0, 159, G, 159, gt)
    # gravel/stone foreground
    w.fill(40, G, 38, 120, G, 60, gravel)
    w.fill(30, G, 60, 140, G, 80, stone)
    # japanese building: x 30..120, z 85..130
    w.box(30, G + 1, 85, 90, 22, 45, planks)
    # dark roof tiers
    w.box(24, G + 23, 79, 102, 5, 57, roofm)
    w.box(36, G + 28, 91, 78, 4, 33, roofm)
    # orange window frames
    for wx in range(38, 110, 20):
        w.box(wx, G + 6, 84, 12, 8, 1, orange)
        w.box(wx + 2, G + 7, 83, 8, 6, 1, glass)
    # dark doorway center
    w.box(66, G + 1, 83, 10, 14, 2, dplanks)
    # pillars
    for px in (32, 74, 114):
        w.box(px, G + 1, 83, 3, 22, 3, dplanks)
    # gray wall left foreground
    w.box(6, G + 1, 55, 22, 16, 30, w.add_type(T.concrete((150, 150, 155))))
    # trees right
    oak_tree(w, 132, G + 1, 80, 10, log, leaf, r=3)
    oak_tree(w, 145, G + 1, 95, 12, log, leaf, r=3)
    # stone steps
    w.box(64, G + 1, 78, 14, 1, 6, stone)
    soft_clouds(w, seed=33, size=256)
    skins = build_skins(w)
    items = build_items(w)
    return w, skins, items, dict(G=G)


def frame04(idx, ctx):
    w, skins, items, meta = ctx
    f = Frame(f"recon/out/s04/f{idx:05d}.png")
    t = (idx - 513) / 30.0
    f.add_cam(78, G + 2.55, 48, 8, 4, 55)
    _set_cine(f, sky=(0.08, 0.45, 0.55, 0.38, 0.70, 0.78, 0.45, 0.55, 0.60),
              fog=(0.85, 0.93, 0.98, 0.0035),
              sun=(-0.5, 0.7, 0.4, 1.1, 1.02, 0.9, 1.1))
    f.cloud = (130.0, 0.5, idx * 0.006, 0.0, 1.0, 1.0, 1.0, 0.55)
    # white/orange char standing center-right
    sway = 3 * math.sin(t * 1.4)
    f.boxes += mc_boxes(skins["white"], 84, G + 1, 62, 175,
                        dict(arm_l=5 + sway, arm_r=-5, leg_l=1, leg_r=-1,
                             head_yaw=6 * math.sin(t)))
    # pink char far right deeper
    if idx >= 530:
        f.boxes += mc_boxes(skins["pink"], 105, G + 1, 72, 150,
                            dict(arm_l=-4, arm_r=4))
    return f


# ------------------------------------------------- S05 entrance (563-606)
def scene05():
    w = _base_world()
    gt = _vanilla_outdoor(w, grass_c=(75, 130, 55))
    stone = w.add_type(T.stone())
    brick = w.add_type(T.bricks((170, 125, 100)))
    planks = w.add_type(T.planks((150, 115, 75)))
    dplanks = w.add_type(T.planks((95, 65, 40)))
    roofm = w.add_type(T.planks((70, 60, 52), dark=(40, 36, 32)))
    orange = w.add_type(T.concrete((235, 150, 55)))
    sandstone = w.add_type(T.concrete((225, 215, 180)))
    glass = w.add_type(T.glass())
    w.fill(0, G - 5, 0, 159, G, 159, gt)
    w.fill(50, G, 36, 110, G, 70, brick)
    # building facade z=80..120 x=20..140
    w.box(20, G + 1, 80, 120, 34, 45, planks)
    w.box(16, G + 35, 74, 128, 6, 57, roofm)
    # columns
    for cx in (34, 74, 114):
        w.box(cx, G + 1, 78, 5, 30, 5, sandstone)
    # dark doorway center-left
    w.box(48, G + 1, 78, 12, 16, 3, dplanks)
    # orange window right
    w.box(88, G + 8, 78, 16, 10, 2, orange)
    w.box(90, G + 9, 77, 12, 8, 1, glass)
    # stone base band
    w.box(20, G + 1, 79, 120, 5, 2, stone)
    soft_clouds(w, seed=44, size=256)
    skins = build_skins(w)
    items = build_items(w)
    return w, skins, items, dict(G=G)


def frame05(idx, ctx):
    w, skins, items, meta = ctx
    f = Frame(f"recon/out/s05/f{idx:05d}.png")
    t = (idx - 563) / 30.0
    f.add_cam(76, G + 2.55, 46, 6, 3, 55)
    _set_cine(f, sky=(0.08, 0.45, 0.55, 0.38, 0.70, 0.78, 0.45, 0.55, 0.60),
              fog=(0.85, 0.93, 0.98, 0.0035),
              sun=(-0.5, 0.7, 0.4, 1.1, 1.02, 0.9, 1.1))
    f.cloud = (130.0, 0.5, idx * 0.006, 0.0, 1.0, 1.0, 1.0, 0.55)
    # char in doorway (dark, masked look)
    f.boxes += mc_boxes(skins["purple"], 66, G + 1, 76, 185,
                        dict(arm_l=3, arm_r=-3, leg_l=1, leg_r=-1))
    # white char entering right
    if idx >= 585:
        e = min(1.0, (idx - 585) / 20)
        swing = math.sin(t * 9)
        f.boxes += mc_boxes(skins["white"], 100 - e * 10, G + 1, 60, -80,
                            dict(arm_l=25 * swing, arm_r=-25 * swing,
                                 leg_l=-25 * swing, leg_r=25 * swing))
    return f


# ------------------------------------------------- S06 fight push-in (607-749)
def scene06():
    w = _base_world()
    gt = _vanilla_outdoor(w, grass_c=(70, 120, 50))
    sbrick = w.add_type(T.stone_bricks())
    planks = w.add_type(T.planks((185, 145, 95)))
    dplanks = w.add_type(T.planks((95, 65, 40)))
    stone = w.add_type(T.stone())
    orange = w.add_type(T.concrete((235, 150, 55)))
    leaf = w.add_type(T.leaves((60, 130, 50)))
    sandstone = w.add_type(T.concrete((225, 215, 180)))
    glass = w.add_type(T.glass())
    w.fill(0, G - 5, 0, 159, G, 159, gt)
    # stone-brick plaza
    w.fill(30, G, 40, 130, G, 100, sbrick)
    # left building (dark doorway + orange window)
    w.box(18, G + 1, 78, 40, 30, 45, planks)
    w.box(14, G + 31, 72, 48, 5, 57, dplanks)
    w.box(30, G + 1, 76, 10, 15, 3, w.add_type(T.concrete((25, 22, 22))))
    w.box(44, G + 8, 76, 8, 8, 2, orange)
    # right building (tan)
    w.box(105, G + 1, 75, 45, 26, 45, sandstone)
    for wx in (110, 126, 140):
        w.box(wx, G + 6, 74, 10, 8, 2, orange)
        w.box(wx + 2, G + 7, 73, 6, 6, 1, glass)
    w.box(118, G + 1, 74, 8, 12, 2, dplanks)
    # right edge tree/leaves
    w.fill(146, G + 8, 60, 159, G + 26, 90, leaf)
    # center back low wall
    w.box(58, G + 1, 100, 44, 6, 4, stone)
    soft_clouds(w, seed=55, size=256)
    skins = build_skins(w)
    items = build_items(w)
    return w, skins, items, dict(G=G)


def frame06(idx, ctx):
    w, skins, items, meta = ctx
    f = Frame(f"recon/out/s06/f{idx:05d}.png")
    t = (idx - 607) / 30.0
    # dolly-in over the shot
    e = min(1.0, (idx - 607) / 140.0)
    cz = 42 + e * 9
    cy = G + 2.55 + e * 0.1
    f.add_cam(76, cy, cz, 4, 1.5, 55)
    _set_cine(f, sky=(0.08, 0.45, 0.55, 0.38, 0.70, 0.78, 0.45, 0.55, 0.60),
              fog=(0.85, 0.93, 0.98, 0.003),
              sun=(-0.5, 0.7, 0.4, 1.1, 1.02, 0.9, 1.1))
    f.cloud = (130.0, 0.5, idx * 0.006, 0.0, 1.0, 1.0, 1.0, 0.55)
    f.dof = (0, 0, 0)
    # white char (left, gets hit & dies ~frame 660-690), purple fighter right
    if idx < 690:
        hit = 1 if idx > 635 else 0
        f.boxes += mc_boxes(skins["white"], 70, G + 1, 56, 100,
                            dict(arm_l=30 * math.sin(t * 8) - 20 * hit, arm_r=-40 * hit,
                                 leg_l=-20 * math.sin(t * 8), leg_r=20 * math.sin(t * 8),
                                 body_pitch=-15 * hit))
    else:
        # dead body
        f.boxes.append(dict(pivot=(69, G + 1.2, 57), yaw=100, pitch=0,
                            lc=(0, 0, 0), half=(0.9, 0.18, 0.35),
                            skin=skins["white"], uv=[(20, 0, 8, 4), (28, 0, 8, 4), (16, 4, 4, 12),
                                                     (20, 4, 8, 12), (28, 4, 4, 12), (32, 4, 8, 12)]))
        # dropped items (red bed bit, white blocks)
        f.sprites.append(dict(c=(68.4, G + 1.3, 57.6), hw=0.5, hh=0.3,
                              item=items["apple"], additive=0, tint=(1, 1, 1)))
    # purple fighter right with iron sword
    swing = math.sin(t * 7)
    f.boxes += mc_boxes(skins["navypurple"], 79, G + 1, 55, -95,
                        dict(arm_l=-10, arm_r=-60 - 40 * max(0, swing),
                             leg_l=8, leg_r=-8, body_pitch=4))
    # iron sword in hand
    f.sprites.append(dict(c=(78.2, G + 2.35, 54.4), hw=1.1, hh=1.1,
                          item=items["sword_fe"], additive=0, tint=(1, 1, 1)))
    return f


# ------------------------------------------------- S07 interior fight (750-779)
def scene07():
    w = _base_world()
    sbrick = w.add_type(T.stone_bricks())
    planks = w.add_type(T.planks((175, 135, 90)))
    dplanks = w.add_type(T.planks((105, 72, 44)))
    glow = w.add_type(T.glowstone())
    w.fill(0, G - 3, 0, 159, G, 159, sbrick)
    w.box(20, G + 1, 90, 120, 30, 4, planks)
    w.box(20, G + 1, 40, 4, 30, 54, planks)
    w.box(136, G + 1, 40, 4, 30, 54, planks)
    w.fill(20, G + 31, 40, 140, G + 33, 94, dplanks)
    w.box(60, G + 22, 86, 4, 4, 4, glow)
    skins = build_skins(w)
    items = build_items(w)
    return w, skins, items, dict(G=G)


def frame07(idx, ctx):
    w, skins, items, meta = ctx
    f = Frame(f"recon/out/s07/f{idx:05d}.png")
    t = (idx - 750) / 30.0
    f.add_cam(78, G + 2.55, 48, 0, 0, 55)
    _set_cine(f, sky=(0.08, 0.08, 0.1, 0.08, 0.08, 0.1, 0.08, 0.08, 0.1),
              fog=(0.05, 0.05, 0.05, 0.012),
              sun=(-0.3, 0.5, 0.5, 0.5, 0.45, 0.42, 0.7))
    # char swinging sword right side
    swing = abs(math.sin(t * 9))
    f.boxes += mc_boxes(skins["navypurple"], 88, G + 1, 66, -30,
                        dict(arm_l=-10, arm_r=-30 - 80 * swing,
                             leg_l=10, leg_r=-10, body_pitch=6))
    f.sprites.append(dict(c=(87.0, G + 2.2 + 0.3 * swing, 65.2), hw=1.1, hh=1.1,
                          item=items["sword_fe"], additive=0, tint=(1, 1, 1)))
    return f


# ------------------------------------------------- S08 map wall (779-895)
def scene08():
    w = _base_world()
    sbrick = w.add_type(T.stone_bricks())
    planks = w.add_type(T.planks((175, 135, 90)))
    dplanks = w.add_type(T.planks((105, 72, 44)))
    w.fill(0, G - 3, 0, 159, G, 159, sbrick)
    # back wall
    w.box(30, G + 1, 100, 100, 40, 4, planks)
    # floor-level table
    w.box(50, G + 1, 78, 60, 3, 16, dplanks)
    # ---- voxel map on wall: island ----
    rs = np.random.default_rng(5)
    water = w.add_type(T.concrete((70, 110, 220)))
    sandm = w.add_type(T.concrete((225, 210, 150)))
    grassm = w.add_type(T.concrete((95, 165, 75)))
    forestm = w.add_type(T.concrete((55, 125, 55)))
    townm = w.add_type(T.concrete((210, 180, 130)))
    roofm = w.add_type(T.concrete((200, 90, 70)))
    rockm = w.add_type(T.concrete((140, 140, 145)))
    mx0, my0, mw, mh = 46, G + 10, 70, 30
    for j in range(mh):
        for i in range(mw):
            u = (i - mw / 2) / (mw / 2)
            v = (j - mh / 2) / (mh / 2)
            r = math.sqrt(u * u * 1.1 + v * v * 1.5)
            x = mx0 + i
            y = my0 + (mh - 1 - j)
            if r > 0.95 + 0.1 * math.sin(i * 0.5):
                w.blocks[97, y, x] = water
            elif r > 0.82:
                w.blocks[97, y, x] = sandm
            else:
                n = rs.random()
                b = grassm
                if n < 0.3: b = forestm
                elif n < 0.42: b = townm
                elif n < 0.47: b = roofm
                elif n < 0.5: b = rockm
                w.blocks[97, y, x] = b
    # map frame
    fr = w.add_type(T.planks((80, 55, 35)))
    w.box(mx0 - 2, my0 - 2, 96, mw + 4, 2, 3, fr)
    w.box(mx0 - 2, my0 + mh, 96, mw + 4, 2, 3, fr)
    w.box(mx0 - 2, my0 - 2, 96, 2, mh + 4, 3, fr)
    w.box(mx0 + mw, my0 - 2, 96, 2, mh + 4, 3, fr)
    skins = build_skins(w)
    items = build_items(w)
    return w, skins, items, dict(G=G)


def frame08(idx, ctx):
    w, skins, items, meta = ctx
    f = Frame(f"recon/out/s08/f{idx:05d}.png")
    t = (idx - 779) / 30.0
    # slow drift
    f.add_cam(78 + 1.5 * math.sin(t * 0.5), G + 2.55, 70, 2 + 2 * math.sin(t * 0.4), 6, 55)
    _set_cine(f, sky=(0.1, 0.1, 0.11, 0.1, 0.1, 0.11, 0.1, 0.1, 0.11),
              fog=(0.07, 0.06, 0.05, 0.010),
              sun=(-0.3, 0.5, 0.5, 0.6, 0.55, 0.5, 0.8))
    f.dof = (0, 0, 0)
    return f


# ------------------------------------------------- S09 statue (896-1003)
def scene09():
    w = _base_world()
    gt = _vanilla_outdoor(w, grass_c=(75, 135, 55))
    sbrick = w.add_type(T.stone_bricks())
    stone = w.add_type(T.stone())
    planks = w.add_type(T.planks((175, 135, 90)))
    dplanks = w.add_type(T.planks((105, 72, 44)))
    roofm = w.add_type(T.planks((70, 60, 52), dark=(40, 36, 32)))
    orange = w.add_type(T.concrete((235, 150, 55)))
    sandstone = w.add_type(T.concrete((225, 215, 180)))
    glass = w.add_type(T.glass())
    leaf = w.add_type(T.leaves((60, 130, 50)))
    log = w.add_type(T.log_top((110, 85, 50), (160, 130, 85)), T.log_side((95, 70, 42), (150, 120, 80)))
    w.fill(0, G - 5, 0, 159, G, 159, gt)
    # plaza
    w.fill(40, G, 45, 120, G, 110, sbrick)
    # central column with sword statue
    w.box(76, G + 1, 78, 10, 16, 10, stone)
    w.box(74, G + 17, 76, 14, 3, 14, sbrick)
    # sword statue: blade up
    iron = w.add_type(T.concrete((190, 195, 200)))
    iron2 = w.add_type(T.concrete((160, 165, 172)))
    w.box(79, G + 20, 80, 4, 16, 2, iron)     # blade
    w.box(79, G + 20, 80, 2, 16, 4, iron2)
    w.box(74, G + 34, 76, 14, 3, 4, iron)     # crossguard
    w.box(79, G + 37, 79, 4, 5, 4, iron2)     # tip/pommel
    # surrounding buildings
    w.box(20, G + 1, 90, 36, 22, 40, planks)
    w.box(16, G + 23, 84, 44, 5, 52, roofm)
    for wx in (26, 40):
        w.box(wx, G + 6, 89, 8, 8, 2, orange)
    w.box(104, G + 1, 88, 40, 24, 40, sandstone)
    w.box(100, G + 25, 82, 48, 5, 52, roofm)
    w.box(112, G + 6, 87, 10, 9, 2, orange)
    w.box(60, G + 1, 118, 40, 20, 30, planks)
    w.box(56, G + 21, 114, 48, 5, 38, roofm)
    # trees
    oak_tree(w, 42, G + 1, 66, 9, log, leaf, r=2)
    oak_tree(w, 116, G + 1, 66, 10, log, leaf, r=2)
    oak_tree(w, 30, G + 1, 120, 11, log, leaf, r=3)
    soft_clouds(w, seed=66, size=256)
    skins = build_skins(w)
    items = build_items(w)
    return w, skins, items, dict(G=G)


def frame09(idx, ctx):
    w, skins, items, meta = ctx
    f = Frame(f"recon/out/s09/f{idx:05d}.png")
    t = (idx - 896) / 30.0
    f.add_cam(78, G + 2.55, 46, 0, 7, 55)
    _set_cine(f, sky=(0.08, 0.45, 0.55, 0.38, 0.70, 0.78, 0.45, 0.55, 0.60),
              fog=(0.85, 0.93, 0.98, 0.0035),
              sun=(-0.5, 0.7, 0.4, 1.1, 1.02, 0.9, 1.1))
    f.cloud = (130.0, 0.5, idx * 0.006, 0.0, 1.0, 1.0, 1.0, 0.55)
    # chars around statue
    f.boxes += mc_boxes(skins["white"], 68, G + 1, 62, 160,
                        dict(arm_l=4, arm_r=-4, leg_l=1, leg_r=-1))
    f.boxes += mc_boxes(skins["mask"], 90, G + 1, 64, -160,
                        dict(arm_l=-5, arm_r=5))
    if idx >= 930:
        f.boxes += mc_boxes(skins["pink"], 102, G + 1, 58, 170,
                            dict(arm_l=3, arm_r=-3))
    # swords in hands
    f.sprites.append(dict(c=(67.2, G + 2.2, 61.4), hw=1.0, hh=1.0,
                          item=items["sword_fe"], additive=0, tint=(1, 1, 1)))
    f.sprites.append(dict(c=(90.8, G + 2.2, 63.5), hw=1.0, hh=1.0,
                          item=items["sword_gold"], additive=0, tint=(1, 1, 1)))
    return f


# ------------------------------------------------- S10 aerial (1004-1135)
def scene10():
    w = World256()
    gt = w.add_type(T.concrete((110, 145, 60)), T.grass_side(), T.concrete((120, 95, 60)))
    road = w.add_type(T.concrete((95, 95, 98)))
    stone = w.add_type(T.stone())
    planks = w.add_type(T.planks((175, 135, 90)))
    dplanks = w.add_type(T.planks((105, 72, 44)))
    roofr = w.add_type(T.concrete((185, 80, 60)))
    roofb = w.add_type(T.concrete((70, 70, 75)))
    sandstone = w.add_type(T.concrete((225, 215, 180)))
    white = w.add_type(T.concrete((235, 235, 238)))
    water = w.add_type(T.water())
    tree = w.add_type(T.leaves((55, 125, 55)))
    G = 40
    w.fill(0, G - 6, 0, 255, G, 255, gt)
    rs = np.random.default_rng(77)
    # road grid
    for i in range(0, 256, 48):
        w.fill(i, G, 0, i + 5, G, 255, road)
        w.fill(0, G, i, 255, G, i + 5, road)
    # water top strip (canal)
    w.fill(150, G, 10, 175, G, 245, water)
    # buildings in blocks
    for bi in range(0, 256, 48):
        for bj in range(0, 256, 48):
            if 140 <= bi <= 180:
                continue
            for _ in range(3):
                bx = bi + int(rs.integers(8, 36))
                bz = bj + int(rs.integers(8, 36))
                bw = int(rs.integers(10, 22))
                bd = int(rs.integers(10, 22))
                bh = int(rs.integers(8, 26))
                wall = sandstone if rs.random() < 0.4 else (planks if rs.random() < 0.6 else stone)
                w.box(bx, G + 1, bz, bw, bh, bd, wall)
                rf = roofr if rs.random() < 0.55 else roofb
                w.box(bx - 1, G + 1 + bh, bz - 1, bw + 2, 3, bd + 2, rf)
    # big white dome (ref top-right)
    for j in range(14):
        r = 14 - j * 0.9
        cx, cz = 214, 40
        for zz in range(int(cz - r), int(cz + r)):
            for xx in range(int(cx - r), int(cx + r)):
                if (xx - cx) ** 2 + (zz - cz) ** 2 <= r * r:
                    w.blocks[zz, G + 1 + j, xx] = white
    # green fields
    for _ in range(8):
        fx = int(rs.integers(10, 220)); fz = int(rs.integers(10, 220))
        w.fill(fx, G, fz, fx + int(rs.integers(14, 30)), G, fz + int(rs.integers(14, 30)),
               w.add_type(T.concrete((95, 170, 70))))
    # trees scattered
    for _ in range(60):
        tx = int(rs.integers(6, 250)); tz = int(rs.integers(6, 250))
        if w.blocks[tz, G, tx] == gt:
            w.box(tx, G + 1, tz, 2, 5, 2, tree)
            w.fill(tx - 1, G + 6, tz - 1, tx + 2, G + 8, tz + 2, tree)
    soft_clouds(w, seed=88, size=512)
    skins = build_skins(w)
    items = build_items(w)
    return w, skins, items, dict(G=G)


def World256():
    from worldio import World
    return World(256, 96, 256)


def frame10(idx, ctx):
    w, skins, items, meta = ctx
    f = Frame(f"recon/out/s10/f{idx:05d}.png")
    t = (idx - 1004) / 30.0
    G = meta["G"]
    # high aerial camera, slight drift
    f.add_cam(60 + t * 1.2, G + 42, 30 + t * 0.8, 32, -30, 55)
    _set_cine(f, sky=(0.16, 0.35, 0.92, 0.33, 0.52, 0.97, 0.48, 0.60, 0.80),
              fog=(0.82, 0.88, 0.99, 0.0028),
              sun=(-0.4, 0.75, 0.4, 1.1, 1.05, 0.95, 1.15))
    f.cloud = (160.0, 0.5, idx * 0.005, 0.0, 1.0, 1.0, 1.0, 0.55)
    return f


# ------------------------------------------------- S11 gameplay forest (1145-1325)
def scene11():
    w = _base_world()
    gt = _vanilla_outdoor(w, grass_c=(95, 155, 60), dirt_c=(130, 95, 60))
    log = w.add_type(T.log_top((110, 85, 50), (160, 130, 85)), T.log_side((95, 70, 42), (150, 120, 80)))
    leaf = w.add_type(T.leaves((55, 130, 55)))
    stone = w.add_type(T.stone())
    rs = np.random.default_rng(101)
    w.fill(0, G - 5, 0, 159, G, 159, gt)
    for (tx, tz) in [(40, 70), (70, 90), (100, 75), (55, 110), (120, 105), (30, 100),
                     (85, 60), (130, 70), (45, 130), (110, 130), (75, 140)]:
        spruce_tree(w, tx, G + 1, tz, int(rs.integers(8, 13)), log, leaf)
    for _ in range(12):
        bx = int(rs.integers(30, 130)); bz = int(rs.integers(50, 120))
        w.box(bx, G + 1, bz, 2, 1, 2, stone)
    soft_clouds(w, seed=111, size=256)
    skins = build_skins(w)
    items = build_items(w)
    return w, skins, items, dict(G=G)


# camera keyframes for S11 (approx sub-shots with cuts)
_S11_CAMS = [
    (1145, 1200, (78, 46.6, 31.6, 50)),    # (x, z, yaw, pitch-ish) -> store full
]


def frame11(idx, ctx):
    w, skins, items, meta = ctx
    f = Frame(f"recon/out/s11/f{idx:05d}.png")
    t = (idx - 1145) / 30.0
    # camera segments with hard cuts
    if idx < 1212:
        cam = (78 + 0.4 * math.sin(t * 3), G + 2.62, 46 - t * 0.6, 20 + 6 * math.sin(t * 0.8), 4, 70)
    elif idx < 1248:
        t2 = (idx - 1212) / 30.0
        cam = (60 + t2 * 1.5, G + 2.62, 70, 200 + 4 * math.sin(t2 * 2), 2, 70)
    elif idx < 1279:
        t2 = (idx - 1248) / 30.0
        cam = (95, G + 2.62, 60 + t2, 95, -6, 70)
    elif idx < 1326:
        t2 = (idx - 1279) / 30.0
        cam = (70 + 3 * math.sin(t2 * 1.5), G + 2.62, 85 - t2 * 1.5, 160, 8, 70)
    else:
        cam = (78, G + 2.62, 46, 20, 4, 70)
    f.add_cam(*cam)
    _set_gameplay(f, idx)
    # blue nametag char visible early
    if idx < 1212:
        f.boxes += mc_boxes(skins["blue"], 74, G + 1, 56, 170,
                            dict(arm_l=5, arm_r=-5, leg_l=2, leg_r=-2))
        # nametag handled as overlay (projected)
        f.nametag = (74.0, G + 2.9, 56.0, "Conexion", (0.35, 0.95, 0.4))
    return f


# ------------------------------------------------- S12 spawn village (1326-1557)
def build_village():
    w = _base_world()
    gt = _vanilla_outdoor(w, grass_c=(95, 155, 60), dirt_c=(130, 95, 60))
    path = w.add_type(T.concrete((180, 175, 165)))
    log = w.add_type(T.log_top((110, 85, 50), (160, 130, 85)), T.log_side((95, 70, 42), (150, 120, 80)))
    leaf = w.add_type(T.leaves((60, 135, 55)))
    planks = w.add_type(T.planks((185, 145, 95)))
    dplanks = w.add_type(T.planks((105, 72, 44)))
    roofm = w.add_type(T.planks((85, 70, 58), dark=(50, 42, 36)))
    stone = w.add_type(T.stone())
    w.fill(0, G - 5, 0, 159, G, 159, gt)
    # paths
    w.fill(70, G, 30, 84, G, 140, path)
    w.fill(40, G, 76, 130, G, 90, path)
    # houses
    def house(bx, bz, bw, bd, bh, door_x):
        w.box(bx, G + 1, bz, bw, bh, bd, planks)
        w.box(bx - 2, G + 1 + bh, bz - 2, bw + 4, 5, bd + 4, roofm)
        w.box(bx - 2, G + 1 + bh, bz - 2, bw + 4, 3, bd + 4, roofm)
        w.box(door_x, G + 1, bz - 1, 4, 7, 2, dplanks)
        w.box(bx + 3, G + 5, bz - 1, 4, 4, 1, w.add_type(T.glass()))
        if bw > 10:
            w.box(bx + bw - 7, G + 5, bz - 1, 4, 4, 1, w.add_type(T.glass()))
    house(30, 50, 16, 14, 8, 36)
    house(100, 48, 18, 16, 9, 106)
    house(34, 100, 14, 14, 8, 40)
    house(104, 105, 16, 14, 8, 110)
    house(60, 130, 20, 16, 9, 68)
    # well
    w.box(74, G + 1, 84, 6, 3, 6, stone)
    w.box(75, G + 4, 85, 4, 1, 4, w.add_type(T.water()))
    # trees & farm
    for (tx, tz) in [(20, 70), (135, 75), (50, 40), (120, 130), (24, 120)]:
        oak_tree(w, tx, G + 1, tz, 7, log, leaf, r=2)
    w.fill(90, G, 60, 98, G, 74, w.add_type(T.dirt()))
    soft_clouds(w, seed=121, size=256)
    skins = build_skins(w)
    items = build_items(w)
    return w, skins, items, dict(G=G)


def frame12(idx, ctx):
    w, skins, items, meta = ctx
    f = Frame(f"recon/out/s12/f{idx:05d}.png")
    t = (idx - 1326) / 30.0
    # FP: standing then slight movement
    sway_y = 0.03 * math.sin(t * 6)
    cam = (76 + 0.5 * math.sin(t * 1.2), G + 2.62 + sway_y, 60 + min(6.0, max(0.0, (idx - 1490) * 0.05)),
           10 * math.sin(t * 0.5), 3 + 2 * math.sin(t * 0.9), 70)
    f.add_cam(*cam)
    _set_gameplay(f, idx)
    return f


# ------------------------------------------------- S13 run (1558-1769)
def frame13(idx, ctx):
    w, skins, items, meta = ctx
    f = Frame(f"recon/out/s13/f{idx:05d}.png")
    t = (idx - 1558) / 30.0
    # running forward through village with head bob and yaw sway
    z = 63.4 + t * 3.4
    bob = 0.05 * math.sin(t * 10)
    yaw = 12 * math.sin(t * 0.9) + 5 * math.sin(t * 2.7)
    cam = (76 + 2.5 * math.sin(t * 0.7), G + 2.62 + bob, z, yaw, 2 + 3 * math.sin(t * 1.7), 70)
    f.add_cam(*cam)
    _set_gameplay(f, idx)
    # other players occasionally
    if idx < 1620:
        f.boxes += mc_boxes(skins["darkred"], 79, G + 1, z + 8, 180,
                            dict(arm_l=20 * math.sin(t * 8), arm_r=-20 * math.sin(t * 8),
                                 leg_l=-20 * math.sin(t * 8), leg_r=20 * math.sin(t * 8)))
    if idx >= 1660:
        f.boxes += mc_boxes(skins["stripes"], 74, G + 1, z + 12, 170,
                            dict(arm_l=15, arm_r=-15, leg_l=8, leg_r=-8))
    return f


# ------------------------------------------------- S14 chest GUI (1770-1806)
def scene14():
    w = _base_world()
    sbrick = w.add_type(T.stone_bricks())
    planks = w.add_type(T.planks((175, 135, 90)))
    dplanks = w.add_type(T.planks((105, 72, 44)))
    w.fill(0, G - 3, 0, 159, G, 159, sbrick)
    w.box(20, G + 1, 90, 120, 30, 4, planks)
    w.fill(20, G + 31, 40, 140, G + 33, 94, dplanks)
    w.box(20, G + 1, 40, 4, 30, 54, planks)
    w.box(136, G + 1, 40, 4, 30, 54, planks)
    skins = build_skins(w)
    items = build_items(w)
    return w, skins, items, dict(G=G)


def frame14(idx, ctx):
    w, skins, items, meta = ctx
    f = Frame(f"recon/out/s14/f{idx:05d}.png")
    f.add_cam(78, G + 2.55, 55, 0, -8, 70)
    _set_cine(f, sky=(0.08, 0.08, 0.1, 0.08, 0.08, 0.1, 0.08, 0.08, 0.1),
              fog=(0.06, 0.06, 0.06, 0.012),
              sun=(-0.3, 0.5, 0.5, 0.5, 0.45, 0.42, 0.7))
    return f


# ------------------------------------------------- registry (s01 lives in scenes.py)
SCENES = {
    "s02": (scene02, frame02, 351, 476),
    "s03": (scene03, frame03, 477, 528),     # renders through crossfade end
    "s04": (scene04, frame04, 513, 562),
    "s05": (scene05, frame05, 563, 606),
    "s06": (scene06, frame06, 594, 749),
    "s07": (scene07, frame07, 750, 786),
    "s08": (scene08, frame08, 779, 916),     # renders through blur dissolve
    "s09": (scene09, frame09, 896, 1003),
    "s10": (scene10, frame10, 1004, 1144),
    "s11": (scene11, frame11, 1136, 1325),
    "s12": (build_village, frame12, 1326, 1557),
    "s13": (build_village, frame13, 1558, 1769),
    "s14": (scene14, frame14, 1770, 1806),
}

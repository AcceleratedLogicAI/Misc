"""scenes.py - per-shot world construction and per-frame animation"""
import math
import numpy as np
from worldio import World, Frame
import textures as T

# ---------------------------------------------------------------- helpers

def mc_boxes(skin, x, y, z, yaw, pose=None, scale=1.0):
    """Minecraft player rig. Returns list of box dicts.
    pose: dict(leg_l, leg_r, arm_l, arm_r in degrees swing; body_pitch, head_yaw offset)
    Local frame: +x = character's left->right? we define forward = +z when yaw=0.
    Character faces direction (sin(yaw), cos(yaw)) in world.
    """
    p = pose or {}
    s = scale
    # skin uv groups
    # engine face order: [+x=char left, -x=char right, +y top, -y bottom, +z front, -z back]
    head_uv = [(16, 8, 8, 8), (0, 8, 8, 8), (8, 0, 8, 8), (16, 0, 8, 8), (8, 8, 8, 8), (24, 8, 8, 8)]
    body_uv = [(28, 4, 4, 12), (16, 4, 4, 12), (20, 0, 8, 4), (28, 0, 8, 4), (20, 4, 8, 12), (32, 4, 8, 12)]
    arm_uv = [(48, 4, 4, 12), (40, 4, 4, 12), (44, 0, 4, 4), (48, 0, 4, 4), (44, 4, 4, 12), (52, 4, 4, 12)]
    leg_uv = [(8, 4, 4, 12), (0, 4, 4, 12), (4, 0, 4, 4), (8, 0, 4, 4), (4, 4, 4, 12), (12, 4, 4, 12)]
    leg_uv_l = [(24, 20, 4, 12), (16, 20, 4, 12), (20, 16, 4, 4), (24, 16, 4, 4), (20, 20, 4, 12), (28, 20, 4, 12)]
    arm_uv_l = [(36, 52, 4, 12), (28, 52, 4, 12), (36, 48, 4, 4), (40, 48, 4, 4), (32, 52, 4, 12), (40, 52, 4, 12)]

    leg_l = p.get("leg_l", 0); leg_r = p.get("leg_r", 0)
    arm_l = p.get("arm_l", 0); arm_r = p.get("arm_r", 0)
    head_yaw = p.get("head_yaw", 0)
    body_pitch = p.get("body_pitch", 0)
    crouch = p.get("crouch", 0)  # lowers body

    def rot(dx, dz):
        yr = math.radians(yaw)
        return (x + dx * math.cos(yr) + dz * math.sin(yr),
                z - dx * math.sin(yr) + dz * math.cos(yr))

    boxes = []
    # legs: pivot at hip (y = 0.75 + crouch? we keep feet at y)
    hip_y = y + 0.75 * s - crouch
    for side, ang in ((-0.125, leg_l), (0.125, leg_r)):
        px_, pz_ = rot(side * s, 0)
        boxes.append(dict(pivot=(px_, hip_y, pz_), yaw=yaw, pitch=ang,
                          lc=(0, -0.375 * s, 0), half=(0.125 * s, 0.375 * s, 0.125 * s),
                          skin=skin, uv=leg_uv))
    # body: pivot at hip center, pitch = body lean
    boxes.append(dict(pivot=(x, hip_y, z), yaw=yaw, pitch=body_pitch,
                      lc=(0, 0.375 * s - crouch * 0.5, 0), half=(0.25 * s, 0.375 * s, 0.125 * s),
                      skin=skin, uv=body_uv))
    # head: pivot at neck (top of body)
    neck_y = hip_y + 0.75 * s - crouch * 0.5
    hy = p.get("head_pitch", 0)
    boxes.append(dict(pivot=(x, neck_y, z), yaw=yaw + head_yaw, pitch=hy,
                      lc=(0, 0.25 * s, 0), half=(0.25 * s, 0.25 * s, 0.25 * s),
                      skin=skin, uv=head_uv))
    # arms: pivot at shoulder
    sh_y = neck_y
    for side, ang, uv in ((-0.375, arm_l, arm_uv_l), (0.375, arm_r, arm_uv)):
        px_, pz_ = rot(side * s, 0)
        boxes.append(dict(pivot=(px_, sh_y, pz_), yaw=yaw, pitch=ang,
                          lc=(0, -0.375 * s, 0), half=(0.125 * s, 0.375 * s, 0.125 * s),
                          skin=skin, uv=uv))
    return boxes


def ground(w, top, block, h=6):
    """flat ground with top surface at y=top (blocks from top-h+1..top)"""
    w.fill(0, top - h + 1, 0, w.W - 1, top, w.D - 1, block)


def oak_tree(w, x, y, z, trunk_h, log, leaf, r=2):
    w.box(x, y, z, 1, trunk_h, 1, log)
    ty = y + trunk_h
    w.fill(x - r, ty, z - r, x + r, ty + 1, z + r, leaf)
    w.fill(x - r + 1, ty + 2, z - r + 1, x + r - 1, ty + 2, z + r - 1, leaf)
    if r >= 2:
        w.fill(x - 1, ty + 3, z - 1, x + 1, ty + 3, z + 1, leaf)


def spruce_tree(w, x, y, z, h, log, leaf):
    w.box(x, y, z, 1, h, 1, log)
    # layered canopy
    levels = [(h - 1, 1), (h - 2, 1), (h - 3, 2), (h - 4, 2), (h - 5, 1)]
    for ly, r in levels:
        w.fill(x - r, y + ly, z - r, x + r, y + ly, z + r, leaf)
    w.box(x, y + h, z, 1, 1, 1, leaf)


# ---------------------------------------------------------------- skins

def build_skins(w):
    skins = {}
    # 1: black suit, white shirt, red tie, grey-blue hair with teal fringe
    def fringe(s):
        s[8:16, 8] = (90, 160, 190, 255)
        for xx in range(8, 14):
            s[8, xx] = (70, 140, 175, 255)
        s[9, 8] = (60, 130, 165, 255)
    def shirt(s):
        # white shirt V on torso front + red tie (body front = x20..28, y4..16)
        for yy in range(5, 16):
            for xx in range(22, 26):
                s[yy, xx] = (235, 235, 235, 255)
        for yy in range(6, 14):
            s[yy, 23:25] = (170, 30, 30, 255)
    skins["suit"] = w.add_skin(T.make_skin(
        (28, 28, 32), hair=(70, 75, 85),
        face=dict(skin=(225, 190, 160), eye_l=(60, 90, 200), pupil=(30, 40, 90), mouth=(150, 90, 80)),
        extra=lambda s: (fringe(s), shirt(s)), seed=41))
    # 2: blue top, red checkered pants, yellow-black check mask, red hat
    def mask_face(s):
        for yy in range(12, 16):
            for xx in range(8, 16):
                c = (240, 200, 30) if ((xx + yy) % 2 == 0) else (15, 15, 15)
                s[yy, xx] = (*c, 255)
        # eyes above mask
        s[10:12, 9:11] = (255, 255, 255, 255)
        s[10:12, 13:15] = (255, 255, 255, 255)
        # red hat band + white trim
        s[8, 8:16] = (200, 30, 30, 255)
        s[9, 8:16] = (240, 240, 240, 255)
    def hat_layer(s):
        s[0:8, 8:16] = (200, 30, 30, 255)
        s[8:10, 40:48] = (240, 240, 240, 255)
        s[0:8, 40:48] = (200, 30, 30, 255)
        s[8:16, 40:48] = (200, 30, 30, 255)
        s[16:24, 40:48] = (200, 30, 30, 255)
    def check_legs(s):
        for yy in range(20, 32):
            for xx in range(0, 32):
                c = (200, 40, 40) if ((xx // 2 + yy // 2) % 2 == 0) else (25, 25, 30)
                s[yy, xx] = (*c, 255)
    skins["mask"] = w.add_skin(T.make_skin(
        (40, 70, 190), hair=(40, 70, 190),
        face=dict(skin=(240, 240, 240)), extra=lambda s: (mask_face(s), check_legs(s)), seed=42,
        layer2_color=(200, 30, 30)))
    # 3: white outfit + blond/white hair + gold crown handled by hat layer
    skins["white"] = w.add_skin(T.make_skin(
        (235, 235, 238), hair=(245, 240, 220),
        face=dict(skin=(230, 200, 170), eye_l=(60, 60, 60), mouth=(180, 120, 110)),
        seed=43))
    # 4: purple full body (mask-like face)
    def purple_face(s):
        for yy in range(8, 16):
            for xx in range(8, 16):
                s[yy, xx] = (110, 50, 180, 255)
        s[11:14, 9:12] = (255, 255, 255, 255)
        s[11:14, 12:15] = (255, 255, 255, 255)
        s[14, 10:14] = (255, 255, 255, 255)
    skins["purple"] = w.add_skin(T.make_skin(
        (90, 40, 160), hair=(70, 30, 130), extra=purple_face, seed=44))
    # 5: dark suit with red accents
    def red_acc(s):
        s[4:16, 20:24] = (170, 25, 25, 255)   # body front stripe
        s[4:16, 34:38] = (170, 25, 25, 255)
    skins["darkred"] = w.add_skin(T.make_skin(
        (15, 15, 18), hair=(10, 10, 12),
        face=dict(skin=(20, 20, 24), eye_l=(200, 30, 30), mouth=(120, 20, 20)),
        extra=red_acc, seed=45))
    # 6: striped prisoner
    def stripes(s):
        for yy in range(4, 16, 3):
            s[yy:yy + 1, 20:28] = (30, 30, 34, 255)
            s[yy:yy + 1, 16:20] = (30, 30, 34, 255)
            s[yy:yy + 1, 28:32] = (30, 30, 34, 255)
            s[yy:yy + 1, 32:40] = (30, 30, 34, 255)
    skins["stripes"] = w.add_skin(T.make_skin(
        (225, 225, 228), hair=(60, 45, 30),
        face=dict(skin=(225, 195, 165), eye_l=(40, 40, 40), mouth=(150, 100, 90)),
        extra=stripes, seed=46))
    # 7: pink hair
    skins["pink"] = w.add_skin(T.make_skin(
        (235, 235, 240), hair=(240, 130, 170),
        face=dict(skin=(235, 205, 175), eye_l=(70, 70, 70), mouth=(190, 120, 120)),
        seed=47))
    # 8: dark teal hoodie char (S2 blue char)
    def teal_face(s):
        for yy in range(8, 16):
            for xx in range(8, 16):
                s[yy, xx] = (30, 70, 150, 255)
        s[11:13, 9:11] = (255, 255, 255, 255)
        s[11:13, 13:15] = (255, 255, 255, 255)
    skins["blue"] = w.add_skin(T.make_skin(
        (50, 90, 200), hair=(40, 70, 170), extra=teal_face, seed=48))
    # 9: dark navy suit with purple face (S6 fighter)
    def navy_purple(s):
        for yy in range(8, 16):
            for xx in range(8, 16):
                s[yy, xx] = (75, 40, 130, 255)
        s[10:13, 9:12] = (250, 250, 250, 255)
        s[10:13, 12:15] = (250, 250, 250, 255)
        s[14, 9:15] = (250, 250, 250, 255)
        # navy body
        s[4:16, 20:28] = (25, 25, 60, 255)
    skins["navypurple"] = w.add_skin(T.make_skin(
        (28, 28, 70), hair=(28, 28, 70), extra=navy_purple, seed=49))
    return skins


def build_items(w):
    return dict(
        sword_fe=w.add_item(T.item_sword((185, 190, 195), (85, 58, 32), (150, 150, 155))),
        sword_dia=w.add_item(T.item_sword((110, 220, 220), (85, 58, 32), (90, 190, 190))),
        sword_gold=w.add_item(T.item_sword((240, 200, 70), (85, 58, 32), (220, 180, 60))),
        apple=w.add_item(T.item_apple(True)),
        blueblock=w.add_item(T.item_block_solid((30, 60, 200))),
    )


# ---------------------------------------------------------------- cloud map
def blocky_clouds(w, seed=7, cells=32, coverage=0.35):
    rs = np.random.default_rng(seed)
    small = rs.random((cells // 4, cells // 4)) < coverage
    big = np.kron(np.kron(small, np.ones((4, 4), bool)), np.ones((1, 1), bool))
    # pad to cells
    cl = np.zeros((cells, cells), bool)
    cl[:big.shape[0], :big.shape[1]] = big[:cells, :cells]
    arr = (cl * 255).astype(np.uint8)
    # smooth edges slightly
    w.set_cloud(arr)


def soft_clouds(w, seed=11, size=256, scale=6):
    rs = np.random.default_rng(seed)
    n = rs.random((size // 8, size // 8)).astype(np.float32)
    img = np.kron(n, np.ones((8, 8), np.float32))
    # simple blur
    k = np.array([1, 2, 1], np.float32); k /= k.sum()
    for ax in (0, 1):
        img = np.apply_along_axis(lambda m: np.convolve(m, k, mode="same"), ax, img)
        img = np.apply_along_axis(lambda m: np.convolve(m, k, mode="same"), ax, img)
    thr = np.quantile(img, 1.0 - 0.45)
    mask = (img > thr).astype(np.uint8) * 255
    w.set_cloud(mask)


# ---------------------------------------------------------------- SHOT 01 village fight
def scene01():
    W, H, D = 160, 72, 160
    w = World(W, H, D)
    gt = w.add_type(T.grass_top(), T.grass_side(), T.dirt())
    pt = w.add_type(T.path_top(), T.path_top(), T.path_top())
    dirt = w.add_type(T.dirt())
    stone = w.add_type(T.stone())
    cob = w.add_type(T.cobble())
    sbrick = w.add_type(T.stone_bricks())
    sand = w.add_type(T.sand())
    sandstone = w.add_type(T.concrete((225, 215, 180)), T.concrete((215, 205, 170)), T.concrete((205, 195, 160)))
    terr_o = w.add_type(T.terracotta((190, 125, 78), (205, 145, 95)))
    terr_r = w.add_type(T.terracotta((185, 115, 88), (200, 135, 105)))
    terr_p = w.add_type(T.terracotta((190, 130, 130), (215, 155, 150)))
    gravel = w.add_type(T.gravel())
    log = w.add_type(T.log_top((120, 90, 55), (170, 140, 95)), T.log_side((105, 78, 48), (160, 130, 90)))
    leaf = w.add_type(T.leaves((70, 140, 55)))
    leaf2 = w.add_type(T.leaves((95, 160, 65)))
    planks = w.add_type(T.planks((165, 125, 78)))
    dplanks = w.add_type(T.planks((110, 75, 45)))
    roof = w.add_type(T.planks((150, 100, 60), dark=(95, 60, 35)))
    brick = w.add_type(T.bricks((170, 120, 95)))
    bluebrick = w.add_type(T.terracotta((70, 130, 160), (95, 155, 180)))
    glass = w.add_type(T.glass())
    gravelp = gravel

    G = 30  # ground top y
    # base grass
    w.fill(0, G - 5, 0, W - 1, G, D - 1, gt)
    # path: orange band running through (x wide area near camera, z depth)
    # path region: z 40..120, x 30..110 mostly, with organic edges
    rs = np.random.default_rng(3)
    for z in range(30, 130):
        for x in range(20, 130):
            edge = 8 * math.sin(z * 0.11) + 6 * math.sin(z * 0.043 + 1.5)
            half = 34 + edge
            cx = 74 + 10 * math.sin(z * 0.07)
            d = abs(x - cx)
            if d < half:
                r = rs.random()
                b = pt
                if r < 0.18: b = terr_o
                elif r < 0.26: b = terr_r
                elif r < 0.30: b = gravel
                elif r < 0.33: b = terr_p
                elif r < 0.36: b = gt
                w.blocks[z, G, x] = b
    # grass patches & stone patches near camera (foreground mosaic)
    for z in range(34, 70):
        for x in range(20, 130):
            n = math.sin(x * 0.21) + math.sin(z * 0.17 + 1.3) + math.sin((x + z) * 0.09)
            if n > 1.55:
                w.blocks[z, G, x] = gt
            elif n < -1.55:
                w.blocks[z, G, x] = cob
            elif -0.2 < n < 0.15 and x < 70 and z > 44:
                w.blocks[z, G, x] = terr_p
    # left distant sandstone towers
    w.box(8, G + 1, 118, 10, 34, 10, sandstone)
    w.box(10, G + 35, 120, 6, 6, 6, sandstone)
    w.box(24, G + 1, 126, 8, 26, 8, sandstone)
    w.box(26, G + 27, 128, 4, 5, 4, sandstone)
    w.box(0, G + 1, 132, 26, 14, 24, sandstone)   # distant wall
    # left-mid trees
    for (tx, tz, th) in [(18, 92, 9), (34, 100, 8), (48, 106, 10), (6, 78, 8), (58, 118, 9), (40, 84, 7)]:
        oak_tree(w, tx, G + 1, tz, th, log, leaf, r=2)
    # right buildings: big house x 96..140, z 70..110
    bx, bz = 96, 70
    w.box(bx, G + 1, bz, 44, 4, 40, stone)            # stone base
    w.box(bx, G + 5, bz, 44, 12, 40, bluebrick)       # blue-ish wall band
    w.box(bx + 2, G + 17, bz + 2, 40, 10, 36, sandstone)
    # windows
    for wy in (G + 8, G + 20):
        for wx in range(bx + 4, bx + 40, 8):
            w.box(wx, wy, bz - 1, 3, 4, 1, glass)
    # dark doorway right front
    w.box(bx + 30, G + 1, bz - 2, 8, 10, 3, dplanks)
    w.box(bx + 32, G + 1, bz - 3, 5, 8, 1, w.add_type(T.glowstone()) if False else dplanks)
    # wooden beams
    for wx in range(bx, bx + 44, 11):
        w.box(wx, G + 5, bz - 1, 2, 22, 1, dplanks)
    # roof
    w.box(bx - 2, G + 27, bz - 2, 48, 3, 44, roof)
    w.box(bx + 2, G + 30, bz + 2, 40, 3, 36, roof)
    w.box(bx + 8, G + 33, bz + 8, 28, 3, 24, roof)
    # balcony rails
    w.box(bx + 4, G + 16, bz - 3, 20, 1, 2, dplanks)
    for rx in range(bx + 4, bx + 24, 3):
        w.box(rx, G + 13, bz - 3, 1, 3, 1, dplanks)
    # planter with leaves on balcony
    w.box(bx + 26, G + 17, bz - 3, 6, 3, 2, leaf2)
    # right foreground building wall (far right, close)
    w.box(140, G + 1, 40, 20, 30, 40, brick)
    w.box(138, G + 1, 46, 2, 12, 10, dplanks)  # door
    # mid hedge of leaves
    w.fill(52, G + 1, 58, 96, G + 4, 62, leaf)
    w.fill(60, G + 1, 63, 90, G + 3, 66, leaf2)
    # stone blocks midground
    w.box(96, G + 1, 52, 4, 3, 4, w.add_type(T.concrete((200, 200, 195))))
    w.box(44, G + 1, 54, 3, 2, 3, sbrick)
    w.box(110, G + 1, 56, 5, 4, 5, w.add_type(T.terracotta((160, 175, 185), (185, 195, 205))))
    # tall grass tufts (thin blocks)
    grass_tuft = w.add_type(T.grass_top(), T.grass_top(), T.grass_top())
    for _ in range(60):
        gx = int(rs.integers(20, 130)); gz = int(rs.integers(34, 90))
        if w.blocks[gz, G, gx] in (gt, pt):
            w.blocks[gz, G + 1, gx] = grass_tuft
    # distant backdrop wall of trees
    for tx in range(0, W, 7):
        oak_tree(w, tx, G + 1, 140, int(rs.integers(6, 11)), log, leaf if tx % 2 else leaf2, r=2)

    soft_clouds(w, seed=11, size=256)
    skins = build_skins(w)
    items = build_items(w)
    return w, skins, items, dict(G=G)


def frame01(idx, ctx):
    w, skins, items, meta = ctx
    f = Frame(f"recon/out/s01/f{idx:05d}.png")
    # static camera, low angle (~0.7m above ground surface at y=G+1)
    f.add_cam(74.5, meta["G"] + 1.68, 34.0, 4.0, -0.5, 50.0)
    f.sun = (-0.5, 0.72, 0.42, 1.15, 1.02, 0.9, 1.25)
    f.sky = (0.05, 0.40, 0.50, 0.30, 0.62, 0.72, 0.45, 0.55, 0.62)
    f.fog = (0.80, 0.90, 0.95, 0.0045)
    f.shade = (1.0, 0.55, 0.70, 0.85)
    f.cloud = (120.0, 0.5, idx * 0.05, 0.0, 1.0, 1.0, 1.0, 0.55)
    f.shadow = (1, 1, 2, 0.05, 0.85)
    f.dof = (0, 0, 0)
    f.flags = (1, 1)
    G = meta["G"]

    t = idx / 30.0
    sway = 3 * math.sin(t * 2.2)
    # suit char left (~6.5m), mask char right
    f.boxes += mc_boxes(skins["suit"], 72.6, G + 1, 40.6, 115,
                        dict(arm_l=6 + sway, arm_r=-4 - sway, leg_l=2, leg_r=-2,
                             head_yaw=10 * math.sin(t * 1.1), body_pitch=1.5 * math.sin(t * 2.0)))
    f.boxes += mc_boxes(skins["mask"], 75.9, G + 1, 40.9, -115,
                        dict(arm_l=-5, arm_r=8 + sway, leg_l=-3, leg_r=3,
                             head_yaw=-8 * math.sin(t * 1.3 + 1)))
    # fighters enter at ~1.23s from left (deeper, z~44)
    if idx >= 37:
        e = min(1.0, (idx - 37) / 22)
        px = 55 + e * 12
        f.boxes += mc_boxes(skins["purple"], px, G + 1, 43.5, 80,
                            dict(arm_l=-40 - 30 * e, arm_r=50 + 20 * math.sin(t * 6),
                                 leg_l=40 * math.sin(t * 9), leg_r=-40 * math.sin(t * 9),
                                 body_pitch=8))
    if idx >= 40:
        e = min(1.0, (idx - 40) / 20)
        px = 70 - e * 4
        f.boxes += mc_boxes(skins["white"], px, G + 1, 44.5, -70,
                            dict(arm_l=30 * math.sin(t * 7), arm_r=-30,
                                 leg_l=-30 * math.sin(t * 9), leg_r=30 * math.sin(t * 9),
                                 body_pitch=-6))
    # prisoner char appears ~2.4s (mid, left of center)
    if idx >= 72:
        f.boxes += mc_boxes(skins["stripes"], 66, G + 1, 48, 160,
                            dict(arm_l=10, arm_r=-10, leg_l=4, leg_r=-4))
    # darkred char right side later
    if idx >= 130:
        f.boxes += mc_boxes(skins["darkred"], 80, G + 1, 42, -150,
                            dict(arm_l=4, arm_r=-4))
    # after ~7.5s white char dead on ground left
    if idx >= 225:
        f.boxes.append(dict(pivot=(69, G + 1.2, 45), yaw=70, pitch=0,
                            lc=(0, 0, 0), half=(0.9, 0.15, 0.3),
                            skin=skins["white"], uv=[(20, 0, 8, 4), (28, 0, 8, 4), (16, 4, 4, 12),
                                                     (20, 4, 8, 12), (28, 4, 4, 12), (32, 4, 8, 12)]))
    return f

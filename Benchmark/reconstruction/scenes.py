"""Scene renderers. Each returns an RGBA full frame (pre captions/chrome)."""
import math
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont
import voxels
import gfx
import characters
import overlays

W, H = gfx.W, gfx.H

# ---------- shared helpers ----------

def sky_img(top, mid, horizon_col, horizon_y):
    img = np.zeros((H, W, 3), np.float32)
    top = np.array(top, np.float32); mid = np.array(mid, np.float32); hc = np.array(horizon_col, np.float32)
    for y in range(H):
        if y < horizon_y * 0.55:
            t = y / (horizon_y * 0.55); img[y] = top * (1 - t) + mid * t
        elif y < horizon_y:
            t = (y - horizon_y * 0.55) / (horizon_y * 0.45); img[y] = mid * (1 - t) + hc * t
        else:
            img[y] = hc
    return img.astype(np.uint8)

def draw_clouds(dr, clouds, t, color=(255, 255, 255, 235)):
    """clouds: list of (x, y, scale). Drift slowly with time."""
    for cx, cy, s in clouds:
        x = (cx + t * 4) % (W + 500) - 250
        cells = [(-2.2, 0.15, 1.6, 0.75), (-1.1, -0.28, 1.3, 0.75), (0.0, 0.0, 1.9, 0.9),
                 (1.3, 0.12, 1.5, 0.7), (2.3, 0.32, 1.0, 0.55)]
        for ox, oy, w_, h_ in cells:
            x0 = x + ox * 42 * s; y0 = cy + oy * 38 * s
            dr.rectangle([x0 - 42*s*w_/2, y0 - 15*s*h_, x0 + 42*s*w_/2, y0 + 15*s*h_], fill=color)

def blocky_tree(dr, x, base_y, h, leaf_col=(58, 132, 52), trunk=(88, 64, 40), snow=False):
    tw = h * 0.14
    dr.rectangle([x - tw/2, base_y - h*0.55, x + tw/2, base_y], fill=trunk)
    dr.rectangle([x - tw/2, base_y - h*0.55, x - tw/2 + tw*0.3, base_y], fill=tuple(int(c*0.72) for c in trunk))
    # canopy: stacked boxes
    layers = [(1.05, 0.28, 0.0), (0.82, 0.34, 0.22), (0.55, 0.38, 0.42)]
    for w_, yh, yo in layers:
        lw = h * 0.62 * w_
        y0 = base_y - h*0.52 - h*yh - yo*h + h*0.16
        y1 = y0 + h*yh + h*0.10
        x0, x1 = x - lw/2, x + lw/2
        base_c = np.array(leaf_col, np.float32)
        dr.rectangle([x0, y0, x1, y1], fill=tuple(base_c.astype(np.uint8)))
        dr.rectangle([x0, y0, x0 + lw*0.24, y1], fill=tuple((base_c*0.66).astype(np.uint8)))
        dr.rectangle([x0, y1 - h*0.05, x1, y1], fill=tuple((base_c*0.78).astype(np.uint8)))
        dr.rectangle([x0 + lw*0.1, y0 - h*0.02, x1 - lw*0.1, y0 + h*0.03], fill=tuple(np.clip(base_c*1.18, 0, 255).astype(np.uint8)))
        if snow:
            dr.rectangle([x0 + lw*0.08, y0, x1 - lw*0.08, y0 + h*0.05], fill=(228, 234, 240))

def pine_tree(dr, x, base_y, h, col=(28, 84, 36)):
    tw = h * 0.09
    dr.rectangle([x - tw/2, base_y - h*0.32, x + tw/2, base_y], fill=(70, 51, 33))
    layers = [(0.30, 0.0), (0.23, 0.17), (0.15, 0.33), (0.085, 0.46)]
    c = np.array(col, np.float32)
    for w_, yo in layers:
        lw = h * w_ * 2.6
        y1 = base_y - h*0.18 - yo*h
        y0 = y1 - h*0.26
        dr.polygon([(x, y0 - h*0.10), (x - lw/2, y1), (x + lw/2, y1)], fill=tuple(c.astype(np.uint8)))
        dr.polygon([(x, y0 - h*0.10), (x - lw/2, y1), (x - lw*0.18, y1)], fill=tuple((c*0.6).astype(np.uint8)))

def smoke_puff(dr, x, y, r, alpha=120):
    dr.ellipse([x - r, y - r, x + r, y + r], fill=(200, 200, 200, alpha))

def grass_tufts(dr, spots, t, sway=True):
    for (x, y, s, seed) in spots:
        r = np.random.default_rng(seed)
        for i in range(7):
            bx = x + (i - 3) * 3.1 * s
            hh = (14 + r.random() * 12) * s
            bend = (math.sin(t * 1.8 + seed + i) * 4 if sway else 0) * s
            g = int(90 + r.random() * 70)
            dr.line([bx, y, bx + bend, y - hh], fill=(40, g, 36, 255), width=max(2, int(2.4 * s)))

def flowers(dr, spots):
    for (x, y, s, col, seed) in spots:
        r = np.random.default_rng(seed)
        dr.line([x, y, x, y - 10 * s], fill=(46, 110, 40), width=2)
        dr.rectangle([x - 4*s, y - 16*s, x + 4*s, y - 9*s], fill=col)
        dr.rectangle([x - 1.5*s, y - 14*s, x + 1.5*s, y - 11*s], fill=(255, 235, 130))

def apply_camera(img, zoom=1.0, dx=0.0, dy=0.0):
    """Zoom into img around center with offset; returns W x H frame."""
    if zoom == 1.0 and dx == 0.0 and dy == 0.0:
        return img
    zw, zh = int(W / zoom), int(H / zoom)
    cx = W / 2 + dx; cy = H / 2 + dy
    left = int(cx - zw / 2); top = int(cy - zh / 2)
    region = img.crop((left, top, left + zw, top + zh))
    return region.resize((W, H), Image.LANCZOS)

def vignette(img, strength=60, corner=0.35):
    arr = np.array(img).astype(np.float32)
    h, w = arr.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    nx = (xx / w - 0.5) * 2; ny = (yy / h - 0.5) * 2
    d = np.sqrt(nx**2 + ny**2) / math.sqrt(2)
    mask = 1 - strength / 255 * np.clip((d - (1 - corner)) / corner, 0, 1) ** 1.6
    arr *= mask[:, :, None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))

def screen_flash(img, alpha):
    if alpha <= 0:
        return
    ov = Image.new("RGBA", img.size, (255, 255, 255, int(255 * alpha)))
    img.alpha_composite(ov)

def damage_tint(img, alpha, color=(200, 30, 30)):
    if alpha <= 0:
        return
    ov = Image.new("RGBA", img.size, (*color, int(120 * alpha)))
    img.alpha_composite(ov)

def sword_slash(dr, cx, cy, r, a0, a1, alpha=220, width=26, color=(235, 250, 255)):
    dr.arc([cx - r, cy - r, cx + r, cy + r], start=a0, end=a1, fill=(*color, alpha), width=width)
    dr.arc([cx - r*0.72, cy - r*0.72, cx + r*0.72, cy + r*0.72], start=a0, end=a1, fill=(255, 255, 255, alpha), width=int(width*0.5))

def sparks(dr, cx, cy, n, seed, spread=120, color=(255, 236, 140)):
    r = np.random.default_rng(seed)
    for i in range(n):
        a = r.random() * math.tau
        d = r.random() * spread
        s = 3 + r.random() * 6
        al = int(120 + r.random() * 135)
        dr.rectangle([cx + math.cos(a)*d - s/2, cy + math.sin(a)*d - s/2, cx + math.cos(a)*d + s/2, cy + math.sin(a)*d + s/2], fill=(*color, al))

# ============ S1: village fight (0 - 11.7) ============
def s01(t):
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    horizon = 713
    img_np = sky_img((86, 168, 199), (140, 205, 216), (216, 242, 238), horizon)
    img_np = gfx.add_sun_glow(img_np, 1450, 120, 520, (255, 246, 214), 0.9)
    canvas = Image.fromarray(img_np, "RGB").convert("RGBA")
    dr = ImageDraw.Draw(canvas, "RGBA")

    draw_clouds(dr, [(140, 90, 1.15), (520, 60, 0.9), (830, 130, 1.35), (1130, 70, 0.8), (1620, 150, 1.0), (420, 210, 0.75)], t)

    # distant castle silhouettes (left)
    sil = (196, 208, 218, 255)
    sil2 = (171, 185, 199, 255)
    base_y = horizon
    def tower(x, w, hgt, col):
        dr.rectangle([x, base_y - hgt, x + w, base_y], fill=col)
        for i in range(int(w // 16) + 1):
            dr.rectangle([x + i * 16, base_y - hgt - 12, x + i * 16 + 8, base_y - hgt], fill=col)
        dr.rectangle([x + w*0.3, base_y - hgt - 26, x + w*0.7, base_y - hgt], fill=col)
    tower(60, 130, 240, sil2)
    tower(215, 90, 330, sil)
    dr.rectangle([40, base_y - 120, 400, base_y], fill=sil)
    for i in range(13):
        dr.rectangle([40 + i * 30, base_y - 134, 40 + i * 30 + 15, base_y - 120], fill=sil)
    # distant trees right of castle
    for tx, th in [(430, 90), (500, 70), (560, 110), (620, 60)]:
        dr.polygon([(tx, base_y - th), (tx - th*0.35, base_y), (tx + th*0.35, base_y)], fill=(150, 186, 168, 255))

    # right building (stone + timber)
    bx0, bx1 = 1150, W + 60
    dr.rectangle([bx0, -40, bx1, 560], fill=(88, 101, 124, 255))             # upper blue-grey wall
    for yy in range(0, 560, 44):
        dr.line([bx0, yy, bx1, yy], fill=(70, 82, 102, 255), width=3)
    for xx in range(bx0, bx1, 88):
        dr.line([xx, 0, xx, 560], fill=(74, 86, 106, 255), width=3)
    dr.rectangle([bx0, 560, bx1, 880], fill=(176, 166, 144, 255))            # ground floor beige stone
    for yy in range(560, 880, 46):
        dr.line([bx0, yy, bx1, yy], fill=(140, 131, 112, 255), width=3)
    # timber frame + beams
    dr.rectangle([bx0 - 30, 300, bx1, 345], fill=(66, 46, 32, 255))
    dr.rectangle([bx0 - 30, 120, bx0 + 90, 880], fill=(66, 46, 32, 255))
    # big roof slabs (top-right)
    dr.polygon([(1150, 30), (1500, -70), (1980, -70), (1980, 40), (1150, 120)], fill=(52, 40, 34, 255))
    dr.polygon([(1150, 120), (1980, 40), (1980, 80), (1150, 160)], fill=(74, 58, 46, 255))
    # balcony
    dr.rectangle([1240, 330, 1560, 375], fill=(84, 60, 40, 255))
    for i in range(8):
        dr.rectangle([1252 + i * 40, 288, 1272 + i * 40, 332], fill=(74, 52, 36, 255))
    dr.rectangle([1240, 288, 1560, 300], fill=(96, 72, 50, 255))
    # arch doorway dark
    dr.polygon([(1660, 880), (1660, 620), (1800, 620), (1800, 880)], fill=(22, 18, 16, 255))
    dr.polygon([(1660, 620), (1730, 545), (1800, 620)], fill=(22, 18, 16, 255))
    dr.polygon([(1680, 880), (1680, 640), (1780, 640), (1780, 880)], fill=(48, 32, 22, 255))
    # warm interior glow
    for i in range(3):
        dr.rectangle([1690 + i*30, 700, 1706 + i*30, 800], fill=(214, 138, 58, 160))
    # windows (teal glow)
    for wx, wy, ww, wh in [(1235, 90, 90, 110), (1440, 90, 90, 110), (1235, 420, 84, 92), (1460, 420, 84, 92)]:
        dr.rectangle([wx, wy, wx + ww, wy + wh], fill=(30, 46, 56, 255))
        dr.rectangle([wx + 6, wy + 6, wx + ww - 6, wy + wh - 6], fill=(94, 156, 158, 255))
        dr.line([wx + ww//2, wy + 6, wx + ww//2, wy + wh - 6], fill=(30, 46, 56, 255), width=4)
        dr.line([wx + 6, wy + wh//2, wx + ww - 6, wy + wh//2], fill=(30, 46, 56, 255), width=4)
    # lantern
    dr.rectangle([1590, 385, 1612, 420], fill=(40, 34, 28, 255))
    dr.rectangle([1594, 420, 1608, 436], fill=(255, 196, 90, 255))

    # ground (checker terracotta/grass)
    arr = np.array(canvas)
    arr = gfx.ground_plane(arr, "checker", horizon, cam_h=2.1, focal=545, cam_x=140*math.sin(t*0.11)+ t*6, tex_scale=1.35, brightness=0.92)
    canvas = Image.fromarray(arr)
    dr = ImageDraw.Draw(canvas, "RGBA")

    # mid trees
    blocky_tree(dr, 150, 660, 165, (62, 128, 52))
    blocky_tree(dr, 355, 625, 118, (72, 142, 58))
    blocky_tree(dr, 640, 585, 225, (52, 118, 48))
    blocky_tree(dr, 1005, 640, 140, (64, 132, 52))
    blocky_tree(dr, 1175, 610, 165, (74, 146, 56))
    # small bush left
    blocky_tree(dr, 42, 660, 60, (84, 152, 62))

    # stone blocks right foreground
    gfx.draw_box3d(dr, [1560, 815, 1790, 940], (150, 150, 156), depth=22)
    gfx.draw_box3d(dr, [1745, 735, 1905, 905], (158, 158, 164), depth=22)

    # ------ characters ------
    S = characters
    # red acolyte (left foreground), enters t=4.3
    if t > 4.3:
        u = min(1.0, (t - 4.3) / 1.1)
        u = 1 - (1 - u) ** 3
        ax = -120 + u * 295
        raise_arm = t > 8.9
        S.draw_mc(canvas, ax, 1055, 350, dict(
            head=(26, 18, 20), face="redman", torso=(23, 17, 19), torso_kind="robe",
            arms=(23, 17, 19), legs=(23, 17, 19), walk=None,
            arm_ang=-2.4 if raise_arm else None, facing="front"))

    # techno suit guy center
    crouch_t = min(max((t - 3.0) / 0.5, 0), 1) * min(max((9.4 - t) / 0.5, 0), 1)
    hurt = math.exp(-max(0.0, t - 2.55) * 4) * 0.6 if t > 2.55 else 0.0
    S.draw_mc(canvas, 712 + math.sin(t*0.9)*2, 845, 235, dict(
        head=(88, 116, 138), face="techno", torso=(26, 26, 33), torso_kind="suit",
        arms=(26, 26, 33), legs=(22, 22, 28), walk=None, crouch=crouch_t*0.4,
        red=hurt, facing="front"))

    # sword4000 on box right
    if t > 0.0:
        gfx.draw_box3d(dr, [1290, 905, 1455, 985], (150, 150, 152), depth=18)
        S.draw_mc(canvas, 1372, 905, 205, dict(
            head=(228, 214, 192), face="scarf", torso=(56, 56, 62), torso_kind="checker",
            arms=(44, 74, 205), legs=(176, 32, 36), walk=None, facing="front"))

    # astro (white) — enters t=2.0 from left
    if t > 2.0:
        u = min((t - 2.0) / 1.15, 1.0)
        u = u * u * (3 - 2 * u)
        ax = -80 + u * 700
        if t > 3.15:
            ax = 620 + (t - 3.15) * 28
        fall = t > 9.25
        lying = min(max((t - 9.6) / 0.45, 0), 1)
        flash_red = math.exp(-max(0.0, t - 9.25) * 5) * 0.9 if t > 9.25 else 0.0
        astro_crouch = 0.55 if (t > 3.15 and not fall) else 0.0
        walk_phase = (t - 2.0) * 7.2 if (t < 9.25 and u < 1.0 or (t > 3.15 and t < 9.25 and ax < 780)) else None
        if t > 3.15 and t < 9.25:
            walk_phase = t * 4.6
        S.draw_mc(canvas, ax, 880, 205, dict(
            head=(232, 232, 236), face="astro", torso=(226, 226, 230),
            arms=(226, 226, 230), legs=(226, 226, 230), walk=walk_phase, crouch=astro_crouch,
            lie=lying, red=flash_red, sword=None, facing="front"))

    # purple — enters t=0.8
    if t > 0.8:
        u = min((t - 0.8) / 1.35, 1.0)
        u = 1 - (1 - u) ** 2.4
        ax = -140 + u * 580
        jump_bob = 0
        if t > 3.2 and t < 6.4:
            u2 = (t - 3.2) / 3.2
            ax = 440 + (980 - 440) * u2
            jump_bob = -abs(math.sin(u2 * math.pi * 2.1)) * 95
        if t >= 6.4 and t < 8.6:
            ax = 980 - (t - 6.4) * 42
        if t >= 8.6:
            ax = 887 - (t - 8.6) * 18
        fall_u = min(max((t - 9.7) / 0.5, 0), 1)
        flash_w = math.exp(-max(0.0, t - 9.55) * 5) * 0.9 if t > 9.55 else 0.0
        purple_crouch = 0.75 * min(max((t - 9.55) / 0.4, 0), 1) * (1 - fall_u)
        walk_phase = (t - 0.8) * 8.4 if (t < 3.2 or (t > 3.2 and t < 8.6)) else None
        arm_raise = -2.3 if (2.15 < t < 2.75) else (-2.0 if (6.6 < t < 7.1) else None)
        S.draw_mc(canvas, ax, 855 + jump_bob, 225, dict(
            head=(124, 47, 216), face="purple", torso=(94, 32, 178), torso_kind="plain",
            arms=(106, 39, 199), legs=(94, 32, 178), walk=walk_phase, crouch=purple_crouch,
            lie=fall_u, flash=flash_w, arm_ang=arm_raise, sword="right", sword_kind="iron",
            sword_ang=-35 if arm_raise is None else -95, facing="front"))

    # blonde on bridge t>6.8
    if t > 6.8:
        u = min((t - 6.8) / 0.4, 1.0)
        S.draw_mc(canvas, 556, 690, 118, dict(
            head=(196, 148, 108), face="blonde", torso=(38, 44, 58), torso_kind="plain",
            arms=(38, 44, 58), legs=(38, 44, 58), walk=None, facing="front"))

    # black skull enemy t>8.15
    if t > 8.15:
        u = min((t - 8.15) / 0.5, 1.0)
        u = 1 - (1 - u) ** 3
        ax = 1560 - u * 190
        S.draw_mc(canvas, ax, 815, 205, dict(
            head=(18, 18, 23), face="black", torso=(15, 15, 20), torso_kind="plain",
            arms=(15, 15, 20), legs=(15, 15, 20), walk=None,
            arm_ang=-2.5 if t > 9.15 else -0.4, sword="right", sword_kind="iron",
            sword_ang=-80 if t > 9.15 else -20, facing="front"))

    # arrow flying t 6.15..6.95
    if 6.15 < t < 7.0:
        u = (t - 6.15) / 0.85
        ax = 250 + u * 760
        ay = 470 - math.sin(u * math.pi) * 165 + u * 130
        dr.line([ax - 12, ay + 3, ax + 12, ay - 3], fill=(210, 214, 220, 255), width=3)
        dr.polygon([(ax + 12, ay - 3), (ax + 20, ay - 7), (ax + 17, ay + 3)], fill=(240, 240, 244, 255))

    # combat flashes & sparks
    if 2.35 < t < 2.75:
        sword_slash(dr, 500, 640, 95, 210, 330, alpha=int(255 * (1 - abs(t - 2.55) / 0.2)), width=22)
        sparks(dr, 490, 630, 14, seed=int(t * 90), spread=70)
    if 6.6 < t < 7.1:
        sword_slash(dr, 880, 600, 120, 200, 320, alpha=int(255 * (1 - abs(t - 6.85) / 0.25)), width=26)
        sparks(dr, 870, 590, 16, seed=int(t * 80), spread=80)
    if 9.15 < t < 9.75:
        sword_slash(dr, 950, 640, 130, 190, 300, alpha=int(255 * (1 - abs(t - 9.45) / 0.3)), width=28)
        sparks(dr, 940, 620, 20, seed=int(t * 70), spread=95, color=(255, 200, 120))

    # camera: slow push in + shake
    zoom = 1.0 + 0.065 * min(t / 11.7, 1.0)
    shake = 0.0
    for st in (2.55, 6.85, 9.3):
        dt = t - st
        if 0 < dt < 0.55:
            shake += math.sin(dt * 34) * 9 * math.exp(-dt * 6)
    canvas = apply_camera(canvas, zoom, 0, 24 - t * 1.5 + shake)
    canvas = vignette(canvas, 54, 0.42)
    damage_tint(canvas, math.exp(-max(0.0, t - 2.55) * 6) * 0.4 if t > 2.55 else 0)
    damage_tint(canvas, math.exp(-max(0.0, t - 9.3) * 5) * 0.55 if t > 9.3 else 0)
    return canvas

# ============ S2: garden path chase (11.7 - 15.9) ============
def s02(t):
    local = t - 11.7
    horizon = 720
    img_np = sky_img((58, 152, 181), (111, 190, 200), (176, 225, 219), horizon)
    img_np = gfx.add_sun_glow(img_np, 960, 180, 700, (235, 250, 235), 0.4)
    canvas = Image.fromarray(img_np, "RGB").convert("RGBA")
    dr = ImageDraw.Draw(canvas, "RGBA")
    draw_clouds(dr, [(240, 70, 0.9), (700, 45, 1.1), (1150, 95, 1.25), (1650, 60, 0.85)], t)

    # giant castle backdrop
    wall = (110, 116, 134, 255); wall_d = (88, 93, 110, 255); wall_l = (140, 146, 164, 255)
    dr.rectangle([-60, 60, 760, horizon], fill=wall)
    dr.rectangle([-60, 60, 760, 96], fill=wall_l)
    for i in range(26):
        dr.rectangle([-60 + i*32, 28, -60 + i*32 + 16, 62], fill=wall)
    dr.rectangle([700, 120, 1150, horizon], fill=wall_d)
    for i in range(15):
        dr.rectangle([700 + i*32, 88, 700 + i*32 + 16, 122], fill=wall_d)
    # big gabled building right part of castle
    dr.rectangle([820, 40, 1130, 560], fill=(96, 102, 120, 255))
    dr.polygon([(800, 42), (975, -95), (1150, 42)], fill=(70, 75, 92, 255))
    dr.polygon([(800, 42), (975, -95), (975, 42)], fill=(56, 61, 76, 255))
    # brick gatehouse center
    dr.rectangle([350, 230, 660, horizon], fill=(122, 96, 78, 255))
    for yy in range(240, horizon, 22):
        dr.line([350, yy, 660, yy], fill=(96, 74, 58, 255), width=2)
    dr.polygon([(338, 232), (505, 128), (672, 232)], fill=(92, 70, 54, 255))
    dr.rectangle([440, 340, 585, 520], fill=(24, 20, 18, 255))  # dark gate
    # terrace with plants
    dr.rectangle([300, 560, 700, 610], fill=(70, 58, 48, 255))
    for i in range(8):
        px = 320 + i * 48
        dr.rectangle([px, 512, px + 16, 560], fill=(52, 106, 48, 255))

    # mid garden wall + hedges
    dr.rectangle([-60, 610, 2020, 690], fill=(52, 44, 36, 255))
    for x in range(0, 2000, 46):
        g = 60 + int(40 * abs(math.sin(x * 12.9898)))
        dr.ellipse([x, 560, x + 52, 640], fill=(30, g + 40, 30, 255))

    # ground: warm path center, grass sides
    arr = np.array(canvas)
    arr = gfx.ground_plane(arr, "meadow", horizon, cam_h=1.5, focal=520, cam_x=60*math.sin(local*0.35), tex_scale=0.42, brightness=1.0, smooth=True)
    canvas = Image.fromarray(arr)
    dr = ImageDraw.Draw(canvas, "RGBA")
    # tan path polygon
    dr.polygon([(760, 1080), (1170, 1080), (1085, 700), (900, 700)], fill=(216, 178, 106))
    dr.polygon([(760, 1080), (830, 1080), (930, 700), (900, 700)], fill=(180, 144, 82))
    dr.polygon([(1105, 1080), (1170, 1080), (1085, 700), (1060, 700)], fill=(180, 144, 82))

    # big trees sides
    blocky_tree(dr, 185, 660, 300, (44, 108, 46))
    blocky_tree(dr, 480, 610, 210, (52, 120, 48))
    blocky_tree(dr, 1290, 610, 240, (48, 112, 44))
    blocky_tree(dr, 1705, 720, 320, (58, 126, 48))
    # tall grass tufts
    grass_tufts(dr, [(x, 1010 - (x % 7) * 6, 1.5, 1000 + x) for x in range(120, 700, 38)], t)
    grass_tufts(dr, [(x, 1005, 1.35, 2000 + x) for x in range(1290, 1900, 42)], t)
    flowers(dr, [(340, 870, 1.1, (214, 60, 60), 11), (420, 905, 0.9, (255, 255, 255), 12), (1500, 880, 1.1, (214, 60, 60), 13), (1630, 940, 1.0, (255, 255, 255), 14), (770, 990, 1.2, (214, 60, 60), 15)])

    # wooden sign/post right foreground with pixel flower pot
    dr.rectangle([1610, 300, 1815, 720], fill=(106, 74, 42, 255))
    dr.rectangle([1610, 300, 1650, 720], fill=(82, 56, 32, 255))
    for yy in range(320, 720, 90):
        dr.line([1610, yy, 1815, yy], fill=(80, 56, 32, 140), width=3)
    dr.rectangle([1652, 470, 1790, 575], fill=(200, 204, 214, 255))   # paper scroll
    dr.rectangle([1652, 470, 1790, 492], fill=(176, 180, 192, 255))
    dr.rectangle([1652, 470, 1676, 575], fill=(150, 154, 166, 255))
    dr.polygon([(1666, 505), (1745, 505), (1728, 522), (1666, 522)], fill=(120, 124, 136, 255))
    dr.polygon([(1666, 540), (1770, 540), (1756, 555), (1666, 555)], fill=(120, 124, 136, 255))

    S = characters
    run_u = min(local / 2.6, 1.0)
    run_u = run_u * run_u * (3 - 2 * run_u)
    px_x = 880 + (1150 - 880) * run_u
    px_h = 150 + run_u * 210
    px_y = 830 + run_u * 240
    phase = local * 9.5
    jumping = 15.05 < t < 15.75
    # two chasers behind
    ch_u = min(max((local - 0.25) / 2.6, 0), 1)
    S.draw_mc(canvas, 780 + 180 * ch_u, 720 + ch_u * 130, 95 + ch_u * 130, dict(
        head=(20, 20, 26), face="black", torso=(18, 18, 24), arms=(18, 18, 24), legs=(18, 18, 24),
        walk=phase - 0.9, facing="away"))
    S.draw_mc(canvas, 900 + 260 * ch_u, 730 + ch_u * 150, 90 + ch_u * 140, dict(
        head=(70, 90, 200), face="connection", torso=(40, 56, 150), arms=(40, 56, 150), legs=(40, 56, 150),
        walk=phase - 1.7, facing="away"))
    # hero purple
    S.draw_mc(canvas, px_x, px_y - (60 if jumping else 0), px_h, dict(
        head=(124, 47, 216), face="purple", torso=(94, 32, 178), arms=(106, 39, 199), legs=(94, 32, 178),
        walk=phase, lean=-0.12 if jumping else 0.08, sword="right", sword_kind="iron",
        sword_ang=-20 if jumping else -30, facing="front" if jumping else "front"))

    # light beam t > 15.05
    if t > 15.05:
        u = min((t - 15.05) / 0.35, 1.0)
        u = 1 - (1 - u) ** 2
        beam_x = 965
        for w_, col, al in [(150, (160, 255, 250), 60), (95, (190, 255, 252), 95), (46, (255, 255, 255), 150)]:
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            bd = ImageDraw.Draw(ov)
            bd.polygon([(beam_x - w_/2, -20), (beam_x + w_/2, -20), (beam_x + w_*1.9, H), (beam_x - w_*1.9, H)], fill=(*col, int(al * u)))
            canvas.alpha_composite(ov)
        dr = ImageDraw.Draw(canvas, "RGBA")
        sparks(dr, beam_x, 700, 26, seed=int(t*60), spread=180, color=(220, 255, 250))

    zoom = 1.02 + 0.05 * min(local / 4.2, 1.0)
    canvas = apply_camera(canvas, zoom, 30 * math.sin(local * 0.6), 10 * math.sin(local * 0.9 + 1))
    canvas = vignette(canvas, 58, 0.4)
    return canvas

# ============ S3: base door (15.9 - 17.2) + flash handled globally ============
def s03(t):
    local = t - 15.9
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    dr = ImageDraw.Draw(canvas, "RGBA")
    # upper wall: horizontal logs
    arr = np.zeros((H, W, 3), np.float32)
    top = np.array([122, 84, 46], np.float32); bot = np.array([84, 55, 30], np.float32)
    for y in range(H):
        arr[y] = top * (1 - y / H) + bot * (y / H)
    # log bands
    for i, yy in enumerate(range(30, 400, 74)):
        b = 0.82 + 0.1 * math.sin(i * 2.1)
        arr[yy:yy+7] *= b * 0.55
        arr[yy+7:yy+11] *= 1.18
    canvas = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    dr = ImageDraw.Draw(canvas, "RGBA")
    # warm sunlight wash from right
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.rectangle([1300, 0, W, H], fill=(255, 190, 120, 45))
    canvas.alpha_composite(glow)
    dr = ImageDraw.Draw(canvas, "RGBA")

    # two quartz pillars
    for px in (560, 1290):
        arr_p = np.array(canvas)
        ptex = voxels.tiled(voxels.get("quartz"), 210, 460).astype(np.float32)
        arr_p[255:715, px:px+210, :3] = ptex
        canvas = Image.fromarray(arr_p)
        dr = ImageDraw.Draw(canvas, "RGBA")
        dr.rectangle([px - 16, 225, px + 226, 262], fill=(206, 202, 194))
        dr.rectangle([px - 16, 262, px + 226, 276], fill=(150, 146, 140))
        dr.rectangle([px - 16, 708, px + 226, 750], fill=(206, 202, 194))
        dr.rectangle([px - 16, 750, px + 226, 762], fill=(150, 146, 140))
    # door frame stone
    dr.rectangle([770, 240, 1090, 300], fill=(120, 116, 108))
    # doorway dark opening
    dr.rectangle([770, 300, 1090, 880], fill=(16, 13, 11, 255))
    inner = np.zeros((580, 320, 3), np.float32)
    for y in range(580):
        inner[y] = np.array([58, 38, 22], np.float32) * (1 - y / 580 * 0.55) + np.array([14, 11, 9], np.float32) * (y / 580 * 0.55)
    canvas.paste(Image.fromarray(inner.astype(np.uint8), "RGB"), (770, 300))
    dr = ImageDraw.Draw(canvas, "RGBA")
    # bed inside (right)
    dr.rectangle([905, 660, 1055, 720], fill=(196, 162, 92))
    dr.rectangle([905, 640, 1062, 668], fill=(214, 178, 106))
    dr.rectangle([905, 610, 925, 665], fill=(150, 118, 64))
    # chest inside (left)
    dr.rectangle([800, 690, 875, 750], fill=(150, 108, 52))
    dr.rectangle([800, 690, 875, 714], fill=(120, 84, 40))
    dr.rectangle([832, 712, 846, 728], fill=(216, 216, 220))
    # warm lantern glow center
    for r_, al in [(95, 22), (55, 34), (26, 60)]:
        dr.ellipse([930 - r_, 430 - r_, 930 + r_, 430 + r_], fill=(255, 200, 110, al))
    # barrel + chest outside left
    dr.ellipse([150, 620, 330, 700], fill=(96, 70, 44, 255))
    dr.rectangle([150, 655, 330, 830], fill=(112, 82, 50, 255))
    dr.ellipse([150, 800, 330, 870], fill=(82, 58, 36, 255))
    dr.rectangle([150, 668, 330, 678], fill=(60, 44, 28, 255))
    dr.rectangle([150, 758, 330, 768], fill=(60, 44, 28, 255))
    gfx.draw_box3d(dr, [330, 600, 520, 720], (192, 150, 60), depth=14)   # crate
    dr.rectangle([408, 640, 442, 678], fill=(60, 44, 28, 255))

    # Sword4000 from behind walking in
    S = characters
    u = min(local / 1.25, 1.0)
    ax = 830 + u * 130
    S.draw_mc(canvas, ax, 890 + u * 8, 245 + u * 30, dict(
        head=(228, 214, 192), face="scarf", torso=(56, 56, 62), torso_kind="checker",
        arms=(44, 74, 205), legs=(176, 32, 36), walk=local * 8.0, lean=-0.06, facing="away"))

    # dust motes
    r_ = np.random.default_rng(33)
    for i in range(26):
        mx = 500 + r_.random() * 900
        my = (r_.random() * H + t * (12 + r_.random() * 14)) % H
        al = int(60 + r_.random() * 110)
        dr.rectangle([mx, my, mx + 3, my + 3], fill=(255, 226, 160, al))

    zoom = 1.0 + 0.05 * local
    canvas = apply_camera(canvas, zoom, math.sin(t * 1.3) * 6, math.sin(t * 1.7 + 1) * 5)
    canvas = vignette(canvas, 62, 0.4)
    return canvas

# ============ S4: mansion aerial (17.7 - 18.77) ============
def s04(t):
    local = t - 17.7
    horizon = 190
    img_np = sky_img((96, 190, 214), (150, 216, 224), (222, 244, 240), horizon + 250)
    canvas = Image.fromarray(img_np, "RGB").convert("RGBA")
    dr = ImageDraw.Draw(canvas, "RGBA")
    draw_clouds(dr, [(180, 60, 1.0), (620, 30, 0.8), (1150, 75, 1.15), (1650, 40, 0.9)], t)
    arr = np.array(canvas)
    arr = gfx.ground_plane(arr, "meadow", horizon, cam_h=14.0, focal=430, cam_x=0, tex_scale=0.55, brightness=1.0, smooth=True)
    canvas = Image.fromarray(arr)
    dr = ImageDraw.Draw(canvas, "RGBA")

    # forest band left
    for x in range(-20, 330, 26):
        h = 90 + 70 * abs(math.sin(x * 0.77))
        blocky_tree(dr, x, 330, h, (46, 108, 44))
    # big mansion
    hx0, hx1 = 330, 1560
    # main block walls (timber-frame beige)
    dr.rectangle([hx0 + 120, 240, hx1 - 80, 620], fill=(206, 186, 152, 255))
    dr.rectangle([hx0 + 120, 240, hx1 - 80, 268], fill=(178, 158, 126, 255))
    # ground floor stone base
    dr.rectangle([hx0 + 120, 500, hx1 - 80, 620], fill=(150, 146, 138, 255))
    # upper gabled block
    dr.rectangle([hx0 + 330, 90, hx1 - 330, 260], fill=(214, 194, 158, 255))
    dr.polygon([(hx0 + 300, 92), (hx1 - 300, 92), (hx1 - 300, 30), (hx0 + 630, -60), (hx0 + 300, 30)], fill=(58, 52, 60, 255))  # roof crest
    # roof: two sloped planes + ridge + thin tile seams
    roof_col = (66, 62, 70, 255); roof_d = (46, 43, 50, 255); roof_l = (92, 88, 96, 255)
    dr.polygon([(hx0 + 60, 250), (hx0 + 330, 150), (hx1 - 330, 150), (hx1 - 20, 250)], fill=roof_col)
    dr.polygon([(hx0 + 60, 250), (hx0 + 330, 150), (hx0 + 620, 150), (hx0 + 330, 250)], fill=roof_d)
    for i in range(5):
        yy = 168 + i * 18
        dr.line([hx0 + 84 + i * 8, yy, hx1 - 44 - i * 8, yy], fill=(84, 80, 90, 255), width=2)
    dr.rectangle([hx0 + 300, 246, hx1 - 40, 268], fill=roof_d)
    dr.polygon([(hx0 + 280, 96), (hx0 + 630, -62), (hx1 - 280, 96)], fill=roof_col)
    dr.polygon([(hx0 + 280, 96), (hx0 + 630, -62), (hx0 + 630, 96)], fill=roof_d)
    for i in range(4):
        yy = 30 + i * 18
        dr.line([hx0 + 300 + i * 30, yy, hx1 - 300 - i * 30, yy], fill=(84, 80, 90, 255), width=2)
    # side wings
    dr.rectangle([hx0, 330, hx0 + 170, 620], fill=(188, 168, 136, 255))
    dr.polygon([(hx0 - 20, 336), (hx0 + 85, 268), (hx0 + 190, 336)], fill=roof_col)
    dr.rectangle([hx1 - 150, 330, hx1 + 10, 620], fill=(188, 168, 136, 255))
    dr.polygon([(hx1 - 170, 336), (hx1 - 75, 268), (hx1 + 30, 336)], fill=roof_col)
    # timber framing lines
    for xx in range(hx0 + 220, hx1 - 80, 130):
        dr.rectangle([xx, 268, xx + 14, 500], fill=(84, 62, 44, 255))
    for yy in (330, 425):
        dr.rectangle([hx0 + 120, yy, hx1 - 80, yy + 10], fill=(84, 62, 44, 255))
    # glowing windows
    win = (255, 216, 130, 255)
    win_dim = (120, 96, 60, 255)
    for wx, wy, ww, wh in [(hx0+180, 300, 66, 84), (hx0+330, 300, 66, 84), (hx0+480, 300, 66, 84),
                            (hx0+630, 300, 66, 84), (hx0+780, 300, 66, 84), (hx0+930, 300, 66, 84),
                            (hx0+180, 395, 66, 74), (hx0+330, 395, 66, 74), (hx0+480, 395, 66, 74),
                            (hx0+630, 395, 66, 74), (hx0+780, 395, 66, 74), (hx0+930, 395, 66, 74)]:
        dr.rectangle([wx, wy, wx + ww, wy + wh], fill=(48, 40, 34, 255))
        dr.rectangle([wx + 5, wy + 5, wx + ww - 5, wy + wh - 5], fill=win if (wx // 66 + wy) % 3 else win_dim)
        dr.line([wx + ww//2, wy + 5, wx + ww//2, wy + wh - 5], fill=(48, 40, 34, 255), width=3)
    # tall central attic window
    dr.rectangle([hx0 + 580, 105, hx1 - 580, 185], fill=(48, 40, 34, 255))
    dr.rectangle([hx0 + 590, 115, hx1 - 590, 145], fill=win)
    dr.rectangle([hx0 + 590, 155, hx1 - 590, 175], fill=win_dim)
    # porch columns
    for xx in (hx0 + 175, hx0 + 335, hx0 + 495, hx0 + 655, hx0 + 815, hx0 + 975):
        dr.rectangle([xx, 500, xx + 20, 620], fill=(96, 74, 52, 255))
    dr.rectangle([hx0 + 150, 470, hx1 - 105, 500], fill=(74, 54, 38, 255))
    # red door + tiny red figure at door
    dr.rectangle([hx0 + 350, 480, hx0 + 400, 545], fill=(164, 44, 44, 255))
    characters.draw_mc(canvas, hx0 + 376, 618, 44, dict(
        head=(228, 214, 192), face="scarf", torso=(56, 56, 62), arms=(44, 74, 205), legs=(176, 32, 36), facing="away"))

    # wheat field right foreground
    dr.rectangle([1180, 700, 2020, 1080], fill=(150, 122, 60, 255))
    r = np.random.default_rng(8)
    for i in range(700):
        x = 1190 + r.random() * 810; y = 705 + r.random() * 365
        hgt = 12 + r.random() * 22
        dr.line([x, y, x + r.random()*6 - 3, y - hgt], fill=(222, 190, 92, 255), width=2)
    # stone path
    dr.polygon([(0, 1080), (560, 1080), (760, 640), (560, 640)], fill=(158, 154, 146))
    # stone wall foreground center
    dr.rectangle([700, 800, 1150, 920], fill=(140, 136, 128))
    for yy in (830, 870, 905):
        dr.line([700, yy, 1150, yy], fill=(104, 100, 94), width=3)
    # tiny yellow harvester figure in field
    characters.draw_mc(canvas, 1420, 990, 52, dict(
        head=(196, 148, 108), face="harvester", torso=(226, 200, 70), arms=(196, 148, 108), legs=(60, 60, 66), crouch=0.7, facing="away"))
    characters.draw_mc(canvas, 1550, 1010, 46, dict(
        head=(40, 36, 30), face="plain", torso=(60, 52, 44), arms=(60, 52, 44), legs=(60, 52, 44), crouch=0.8, facing="away"))
    # right trees
    for x, h in [(1700, 150), (1810, 190), (1920, 160), (1230, 120), (1740, 90)]:
        blocky_tree(dr, x, 700, h, (48, 112, 46))
    # birds
    for bx, by in [(520, 130), (640, 105), (1500, 95)]:
        dr.line([bx - 12, by, bx, by - 6], fill=(40, 40, 46), width=2)
        dr.line([bx, by - 6, bx + 12, by], fill=(40, 40, 46), width=2)

    zoom = 1.06 - 0.05 * min(local / 1.1, 1.0)
    canvas = apply_camera(canvas, zoom, -30 + 60 * min(local / 1.1, 1.0), 40 - 40 * min(local / 1.1, 1.0))
    canvas = vignette(canvas, 48, 0.4)
    return canvas

# ============ S5: neon street leap (18.77 - 20.23) ============
def s05(t):
    local = t - 18.77
    horizon = 560
    img_np = sky_img((70, 165, 200), (130, 210, 215), (215, 240, 230), horizon)
    canvas = Image.fromarray(img_np, "RGB").convert("RGBA")
    dr = ImageDraw.Draw(canvas, "RGBA")
    draw_clouds(dr, [(300, 60, 0.9), (900, 35, 1.1), (1500, 80, 1.0)], t)
    # left dark building w/ arch
    dr.rectangle([-60, 90, 560, horizon + 100], fill=(52, 56, 74, 255))
    dr.rectangle([-60, 90, 90, horizon + 100], fill=(38, 41, 56, 255))
    dr.polygon([(-60, 92), (250, -30), (560, 92)], fill=(40, 43, 58, 255))
    dr.rectangle([130, 260, 360, 480], fill=(18, 16, 24, 255))   # arch tunnel
    dr.polygon([(130, 262), (245, 190), (360, 262)], fill=(18, 16, 24, 255))
    # hanging sign
    dr.rectangle([290, 150, 350, 240], fill=(70, 52, 36, 255))
    # right tan brick building
    dr.rectangle([1250, 60, 2020, horizon + 120], fill=(178, 146, 112, 255))
    for yy in range(60, horizon + 120, 30):
        dr.line([1250, yy, 2020, yy], fill=(148, 118, 88, 255), width=3)
    for xx in range(1250, 2020, 62):
        dr.line([xx, 60, xx, 240], fill=(148, 118, 88, 255), width=2)
    # right arch opening
    dr.rectangle([1330, 230, 1620, 505], fill=(26, 22, 20, 255))
    dr.polygon([(1330, 232), (1475, 150), (1620, 232)], fill=(26, 22, 20, 255))
    # boxes and crates center
    gfx.draw_box3d(dr, [620, 640, 760, 720], (120, 84, 52), depth=12)
    gfx.draw_box3d(dr, [760, 680, 850, 735], (150, 108, 60), depth=10)
    gfx.draw_box3d(dr, [1050, 620, 1160, 720], (140, 146, 152), depth=12)
    # chest on ledge right
    dr.rectangle([1700, 250, 1810, 310], fill=(150, 108, 52, 255))
    dr.rectangle([1700, 250, 1810, 272], fill=(120, 84, 40, 255))
    # street floor (stone paver)
    arr = np.array(canvas)
    arr = gfx.ground_plane(arr, "stonebrick", horizon, cam_h=1.35, focal=430, cam_x=150*math.sin(local*1.2), tex_scale=0.75, brightness=0.92, smooth=True)
    canvas = Image.fromarray(arr)
    dr = ImageDraw.Draw(canvas, "RGBA")
    # teal god ray center-right
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bd = ImageDraw.Draw(ov)
    bd.polygon([(1080, -20), (1330, -20), (1560, H), (1180, H)], fill=(140, 255, 235, 55))
    canvas.alpha_composite(ov)
    dr = ImageDraw.Draw(canvas, "RGBA")

    # ornate legend sword embedded in carved block (center-right)
    gfx.draw_box3d(dr, [1330, 700, 1565, 1010], (226, 222, 214), depth=26)
    # carved compass ring on block
    dr.ellipse([1358, 735, 1537, 915], outline=(120, 118, 112, 255), width=8)
    dr.ellipse([1395, 772, 1500, 878], outline=(120, 118, 112, 255), width=6)
    dr.polygon([(1447, 795), (1472, 855), (1422, 855)], fill=(120, 118, 112, 255))
    # big ornate sword embedded at angle into the block
    sw_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sdr = ImageDraw.Draw(sw_im)
    # blade (pink-white gradient), drawn vertically then rotated
    blade_pts = [(1352, 210), (1398, 210), (1408, 640), (1375, 668), (1342, 640)]
    sdr.polygon(blade_pts, fill=(233, 165, 210, 255))
    sdr.polygon([(1366, 220), (1384, 220), (1390, 622), (1375, 645), (1360, 622)], fill=(252, 235, 246, 255))
    sdr.line([1375, 250, 1375, 600], fill=(200, 130, 175, 255), width=6)
    # crossguard (gold ornate)
    sdr.polygon([(1290, 640), (1460, 640), (1480, 665), (1460, 690), (1290, 690), (1270, 665)], fill=(250, 226, 140, 255))
    sdr.ellipse([1300, 648, 1332, 682], fill=(214, 178, 74, 255))
    sdr.ellipse([1418, 648, 1450, 682], fill=(214, 178, 74, 255))
    # grip and pommel
    sdr.rectangle([1357, 690, 1393, 780], fill=(110, 56, 110, 255))
    sdr.ellipse([1346, 770, 1404, 822], fill=(250, 226, 140, 255))
    sw_im = sw_im.rotate(24, resample=Image.BICUBIC, center=(1375, 640))
    canvas.alpha_composite(sw_im)
    dr = ImageDraw.Draw(canvas, "RGBA")
    sparks(dr, 1330, 400, 22, seed=int(t*90), spread=140, color=(255, 190, 235))
    sparks(dr, 1450, 700, 12, seed=int(t*70)+3, spread=90, color=(160, 255, 235))

    # pursuers behind (left)
    S = characters
    chase = min(local / 1.45, 1.0)
    S.draw_mc(canvas, 320 + 260 * chase, 880, 200, dict(
        head=(196, 148, 108), face="blonde", torso=(240, 240, 244), arms=(240, 240, 244), legs=(240, 240, 244),
        walk=local * 10.5, sword="right", sword_kind="iron", sword_ang=-30, facing="front"))
    S.draw_mc(canvas, 215 + 300 * chase, 905, 175, dict(
        head=(120, 64, 60), face="plain", torso=(160, 60, 80), arms=(160, 60, 80), legs=(50, 44, 44),
        walk=local * 10.0 + 1.2, facing="front"))
    # purple leaping toward sword
    leap_u = min(local / 1.45, 1.0)
    leap_h = math.sin(leap_u * math.pi * 0.82) * 130
    S.draw_mc(canvas, 700 + 480 * leap_u, 905 - leap_h, 235, dict(
        head=(124, 47, 216), face="purple", torso=(26, 26, 34), torso_kind="plain",
        arms=(26, 26, 34), legs=(26, 26, 34), walk=None, lean=-0.55, crouch=0.3,
        sword="right", sword_kind="iron", sword_ang=-2.5, facing="front"))
    canvas = apply_camera(canvas, 1.0 + 0.06 * local, 20 * math.sin(local * 2.1), 0)
    canvas = vignette(canvas, 56, 0.4)
    return canvas

# ============ S6: market duel (20.23 - 25.1) ============
def s06(t):
    local = t - 20.23
    horizon = 470
    img_np = sky_img((74, 158, 196), (130, 205, 210), (235, 238, 220), horizon)
    canvas = Image.fromarray(img_np, "RGB").convert("RGBA")
    dr = ImageDraw.Draw(canvas, "RGBA")
    # back wall: stone arch building left, dark shopfront center
    dr.rectangle([-60, 20, 1920, horizon + 40], fill=(120, 108, 96, 255))
    # left arch (brick)
    dr.rectangle([30, 60, 560, horizon + 40], fill=(96, 84, 66, 255))
    for yy in range(60, horizon + 40, 26):
        dr.line([30, yy, 560, yy], fill=(70, 58, 44, 255), width=2)
    dr.rectangle([120, 190, 330, 520], fill=(16, 13, 11, 255))
    dr.polygon([(120, 192), (225, 110), (330, 192)], fill=(16, 13, 11, 255))
    # hanging lantern left
    dr.line([225, 110, 225, 180], fill=(40, 34, 28), width=4)
    dr.rectangle([212, 178, 240, 205], fill=(40, 34, 28, 255))
    dr.rectangle([216, 205, 236, 218], fill=(255, 196, 90, 255))
    # center stairs + dark doorway
    dr.rectangle([640, 90, 1280, 250], fill=(70, 74, 88, 255))
    for i in range(3):
        dr.rectangle([640 + i * 14, 90 + i * 30, 1280 - i * 14, 128 + i * 30], fill=(56, 60, 73, 255))
    dr.rectangle([880, 210, 1060, 470], fill=(12, 10, 9, 255))
    dr.polygon([(880, 212), (970, 150), (1060, 212)], fill=(12, 10, 9, 255))
    # right stone tower/building
    dr.rectangle([1330, -20, 2020, horizon + 40], fill=(146, 132, 112, 255))
    for yy in range(0, horizon + 40, 40):
        dr.line([1330, yy, 2020, yy], fill=(116, 102, 84, 255), width=3)
    for xx in range(1330, 2020, 84):
        dr.line([xx, 0, xx, 220], fill=(116, 102, 84, 255), width=2)
    dr.rectangle([1560, 240, 1740, 470], fill=(20, 17, 15, 255))
    dr.polygon([(1560, 242), (1650, 190), (1740, 242)], fill=(20, 17, 15, 255))
    # chest on a shelf high center-left
    dr.rectangle([760, 60, 865, 108], fill=(150, 108, 52, 255))
    dr.rectangle([760, 60, 865, 78], fill=(120, 84, 40, 255))
    # floor: tan stone tiles perspective
    arr = np.array(canvas)
    arr = gfx.ground_plane(arr, "sand", horizon, cam_h=1.5, focal=470, cam_x=90*math.sin(local*0.7), tex_scale=0.7, brightness=0.98, smooth=True)
    canvas = Image.fromarray(arr)
    dr = ImageDraw.Draw(canvas, "RGBA")
    # long shadows diagonally
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.polygon([(0, 1080), (1240, 520), (1420, 520), (320, 1080)], fill=(30, 24, 30, 78))
    canvas.alpha_composite(sh)
    dr = ImageDraw.Draw(canvas, "RGBA")

    S = characters
    # --- choreography ---
    # white crown guy left, purple right
    white_x, purple_x = 640, 1180
    white_crouch, purple_crouch = 0.0, 0.0
    white_lie, purple_lie = 0.0, 0.0
    white_flash, purple_flash = 0.0, 0.0
    white_arm, purple_arm = None, None
    white_walk = purple_walk = None
    crown_on_purple = t > 23.55
    dropped_items = t > 23.0
    leap = 0.0
    if local < 1.0:                      # circling
        white_x = 640 + math.sin(local * 2.4) * 40
        purple_x = 1180 - math.sin(local * 2.4 + 1) * 40
        white_walk = local * 5; purple_walk = local * 5 + 2
    elif local < 1.9:                    # white lunges
        u = (local - 1.0) / 0.9
        white_x = 640 + 260 * u
        white_arm = -2.4
        white_walk = local * 9
        purple_x = 1180 + 60 * math.sin(u * math.pi)
    elif local < 2.7:                    # purple leaps slash
        u = (local - 1.9) / 0.8
        white_x = 900 - 130 * u
        white_arm = -2.0
        purple_x = 1240 - 380 * u
        leap = math.sin(u * math.pi) * 150
        purple_arm = -2.35
        purple_walk = local * 9
        if 2.25 < local < 2.65:
            white_flash = 0.85 * (1 - abs(local - 2.45) / 0.2)
    elif local < 3.3:                    # white knocked back, falls
        u = (local - 2.7) / 0.6
        white_x = 770 - 260 * u
        white_lie = min(u * 1.6, 1.0)
        white_arm = -1.2
        purple_x = 860
        purple_arm = -1.6
        white_flash = max(0.0, 0.6 * (1 - u))
    else:                                # purple taunts, white stays down
        white_x = 505
        white_lie = 1.0
        purple_x = 830 + math.sin(local * 1.8) * 14
        purple_arm = -0.5 + math.sin(local * 5) * 0.15
    # purple returns to center-right standing (matches reference framing t>24)
    if t > 24.0:
        u = min((t - 24.0) / 1.1, 1.0)
        purple_x = 830 + (1020 - 830) * u
        purple_arm = None

    S.draw_mc(canvas, purple_x, 905 - leap, 235, dict(
        head=(124, 47, 216), face="purple", torso=(26, 26, 34), arms=(26, 26, 34), legs=(26, 26, 34),
        walk=purple_walk, arm_ang=purple_arm, sword="right", sword_kind="legend", sword_ang=-70 if purple_arm else -30,
        crown=crown_on_purple, facing="front", crouch=0.25 if leap > 10 else 0.0))
    S.draw_mc(canvas, white_x, 905, 225, dict(
        head=(196, 148, 108), face="elder", torso=(238, 238, 242), arms=(238, 238, 242), legs=(238, 238, 242),
        walk=white_walk, arm_ang=white_arm, sword="right", sword_kind="iron", sword_ang=-40,
        lie=white_lie, flash=white_flash, facing="front", crouch=white_crouch, crown=not dropped_items))

    # crown dropped + items on ground
    if dropped_items:
        dr.rectangle([560, 880, 640, 902], fill=(245, 215, 80, 255))
        dr.polygon([(560, 880), (580, 856), (600, 880)], fill=(245, 215, 80, 255))
        dr.polygon([(605, 880), (625, 856), (645, 880)], fill=(245, 215, 80, 255))
        dr.rectangle([660, 892, 700, 908], fill=(250, 240, 160, 255))
        gfx.draw_box3d(dr, [740, 860, 800, 890], (164, 60, 52), depth=8)
        dr.rectangle([810, 870, 835, 905], fill=(238, 238, 242, 255))

    if 2.15 < local < 2.75:  # impact slash + sparks + shake
        al = int(255 * (1 - abs(local - 2.45) / 0.3))
        sword_slash(dr, white_x + 60, 700, 130, 150, 280, alpha=al, width=30, color=(255, 235, 245))
        sparks(dr, white_x + 40, 720, 22, seed=int(t * 80), spread=100)

    shake = 0.0
    dt = local - 2.45
    if 0 < dt < 0.6:
        shake = math.sin(dt * 30) * 10 * math.exp(-dt * 5.5)
    canvas = apply_camera(canvas, 1.03 + 0.02 * math.sin(local * 0.8), 34 * math.sin(local * 0.62 + 0.5) + shake, 8)
    screen_flash(canvas, max(0.0, 0.5 * (1 - abs(local - 2.5) / 0.22)) if abs(local - 2.5) < 0.22 else 0.0)
    canvas = vignette(canvas, 52, 0.4)
    return canvas

# ============ S7: planks flash (25.97-26.3 transition, brief) ============
def s07(t):
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    arr = voxels.tiled(voxels.get("planks"), W + 80, H + 80).astype(np.float32)
    # vertical sun shaft modulating brightness
    for y in range(arr.shape[0]):
        arr[y] *= 0.96 + 0.06 * math.sin(y * 0.004 + t * 2)
    canvas = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    canvas = apply_camera(canvas, 1.04 + 0.03 * math.sin(t * 3), 0, 0)
    canvas = vignette(canvas, 66, 0.42)
    return canvas

# ============ S8: map on table (26.0 - 30.6) ============
_map_cache = {}
def build_map_terrain(wpx=300, hpx=190, seed=42):
    r = np.random.default_rng(seed)
    img = np.zeros((hpx, wpx, 3), np.float32)
    # base forest greens with clumps (smoothed noise)
    noise = r.random((hpx, wpx))
    sm = cv2.GaussianBlur(noise, (0, 0), 6)
    sm2 = cv2.GaussianBlur(r.random((hpx, wpx)), (0, 0), 3)
    for y in range(hpx):
        for x in range(wpx):
            v = sm[y, x]; v2 = sm2[y, x]
            if v > 0.56: base = np.array([47, 84, 32])       # dense dark
            elif v > 0.47: base = np.array([58, 99, 38])
            else: base = np.array([70, 116, 45])             # lighter grass
            img[y, x] = base * (0.85 + 0.3 * v2)
    # dirt clearings (cornucopia surrounds + random)
    clearings = [(0.465, 0.50, 0.115, (88, 88, 58)), (0.465, 0.50, 0.075, (64, 66, 44))]
    yy, xx = np.mgrid[0:hpx, 0:wpx]
    for cx, cy, rad, col in clearings:
        d = np.sqrt(((xx/wpx - cx))**2 + ((yy/hpx - cy))**2)
        m = d < rad
        img[m] = np.array(col, np.float32) * (0.85 + 0.3 * r.random((m.sum(), 1)))
    # snow blobs (gaussian masks)
    snow = [(0.23, 0.16, 0.16), (0.46, 0.115, 0.125), (0.825, 0.12, 0.095), (0.79, 0.47, 0.17),
            (0.095, 0.80, 0.115), (0.42, 0.86, 0.165), (0.655, 0.82, 0.085)]
    for cx, cy, rad in snow:
        d2 = ((xx/wpx - cx))**2 + ((yy/hpx - cy))**2
        m = np.exp(-d2 / (rad*rad*0.5)) > 0.32
        jitter = r.random((hpx, wpx)) < 0.85
        m = m & jitter
        shade = 200 + r.random((hpx, wpx))[m] * 55
        img[m] = np.stack([shade, shade + 4, shade + 9], axis=-1)
    # rivers / lakes (blue)
    river_pts = [(0.27, 0.02), (0.30, 0.12), (0.34, 0.22), (0.40, 0.33), (0.44, 0.42), (0.47, 0.50)]
    for (x0, y0), (x1, y1) in zip(river_pts, river_pts[1:]):
        n = 60
        for i in range(n):
            u = i / n
            px, py = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u
            cx, cy = int(px * wpx), int(py * hpx)
            rr = max(2, int(wpx * 0.014))
            yy2, xx2 = np.mgrid[0:hpx, 0:wpx]
            m = (xx2 - cx)**2 + (yy2 - cy)**2 < rr*rr
            img[m] = np.array([66, 118, 224], np.float32) * (0.8 + 0.4 * r.random((m.sum(), 1)))
    for cx, cy, rad in [(0.78, 0.44, 0.020), (0.845, 0.50, 0.028), (0.685, 0.79, 0.014)]:
        d2 = ((xx/wpx - cx))**2 + ((yy/hpx - cy))**2
        m = d2 < rad*rad
        img[m] = np.array([66, 118, 224], np.float32)
    # cornucopia ring wall (tan ring + buildings)
    ccx, ccy = 0.465 * wpx, 0.505 * hpx
    ring_r = 0.075 * wpx
    d = np.sqrt((xx - ccx)**2 + (yy - ccy)**2)
    m = (d < ring_r) & (d > ring_r * 0.72)
    img[m] = np.array([148, 146, 140], np.float32) * (0.8 + 0.4 * r.random((m.sum(), 1)))
    # buildings inside ring
    for bx, by, bw, bh, col in [(ccx-30, ccy-16, 20, 14, (88, 64, 44)), (ccx+6, ccy-20, 16, 12, (74, 70, 66)),
                                 (ccx-8, ccy+8, 26, 15, (96, 76, 52))]:
        img[int(by):int(by+bh), int(bx):int(bx+bw)] = np.array(col, np.float32)
    # tower bottom-center
    tx, ty = int(0.45 * wpx), int(0.735 * hpx)
    img[ty:ty+26, tx-10:tx+10] = np.array([126, 124, 120], np.float32)
    img[ty-12:ty, tx-6:tx+6] = np.array([52, 50, 56], np.float32)
    # castle right
    kx, ky = int(0.685 * wpx), int(0.28 * hpx)
    img[ky-14:ky+10, kx-16:kx+16] = np.array([112, 114, 122], np.float32)
    img[ky-24:ky-12, kx-6:kx+6] = np.array([64, 66, 74], np.float32)
    # temple left-center (grey slab + orange flames)
    ex, ey = int(0.33 * wpx), int(0.50 * hpx)
    img[ey-10:ey+16, ex-24:ex+24] = np.array([88, 92, 106], np.float32)
    img[ey+16:ey+22, ex-24:ex+24] = np.array([64, 66, 78], np.float32)
    img[ey-4:ey+2, ex-8:ex-2] = np.array([232, 120, 40], np.float32)
    img[ey-4:ey+2, ex+6:ex+12] = np.array([232, 120, 40], np.float32)
    # home far-left tower
    fx, fy = int(0.095 * wpx), int(0.46 * hpx)
    img[fy-12:fy+14, fx-8:fx+8] = np.array([96, 100, 112], np.float32)
    img[fy-20:fy-10, fx-4:fx+4] = np.array([56, 58, 66], np.float32)
    return np.clip(img, 0, 255).astype(np.uint8)

def torn_edge_poly(cx, cy, w, h, seed, jag=26):
    r = np.random.default_rng(seed)
    pts = []
    n = 34
    for i in range(n + 1):
        u = i / n
        pts.append((cx - w/2 + u * w, cy - h/2 + (r.random() - 0.5) * jag))
    for i in range(1, n + 1):
        u = i / n
        pts.append((cx + w/2 + (r.random() - 0.5) * jag, cy - h/2 + u * h))
    for i in range(1, n + 1):
        u = i / n
        pts.append((cx + w/2 - u * w, cy + h/2 + (r.random() - 0.5) * jag))
    for i in range(1, n + 1):
        u = i / n
        pts.append((cx - w/2 + (r.random() - 0.5) * jag, cy + h/2 - u * h))
    return pts

def s08(t):
    local = t - 26.0
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    arr = voxels.tiled(voxels.get("planks"), W, H).astype(np.float32)
    arr *= 0.62
    canvas = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    dr = ImageDraw.Draw(canvas, "RGBA")
    if "terrain" not in _map_cache:
        _map_cache["terrain"] = build_map_terrain()
    terrain = _map_cache["terrain"]
    base_zoom = 1.16 - 0.16 * min(local / 1.3, 1.0)

    # parchment
    mw, mh = 1560, 800
    cx, cy = W // 2, H // 2 - 20
    poly = torn_edge_poly(cx, cy, mw, mh, seed=9, jag=30)
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    shd = ImageDraw.Draw(shadow)
    shd.polygon([(x + 14, y + 18) for x, y in poly], fill=(0, 0, 0, 150))
    canvas.alpha_composite(shadow.filter(__import__("PIL.ImageFilter", fromlist=["GaussianBlur"]).GaussianBlur(9)))
    dr = ImageDraw.Draw(canvas, "RGBA")
    dr.polygon(poly, fill=(199, 172, 121, 255))
    # parchment noise
    yy, xx = np.mgrid[0:H, 0:W]
    noise_img = np.array(canvas)
    r2 = np.random.default_rng(3)
    grain = r2.normal(0, 6, (H, W, 1))
    # mask inside poly via draw on temp
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).polygon(poly, fill=255)
    m = np.array(mask) > 0
    canvas = Image.fromarray(np.clip(np.array(canvas).astype(np.float32) + grain * m[:, :, None], 0, 255).astype(np.uint8)).convert("RGBA")
    dr = ImageDraw.Draw(canvas, "RGBA")
    # inner darker rim
    m2 = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m2).polygon(torn_edge_poly(cx, cy, mw - 26, mh - 26, seed=9, jag=26), fill=255)
    inner_m = np.array(m2)
    edge = (m > 0) & (inner_m == 0)
    earr = np.array(canvas).astype(np.float32)
    earr[edge] *= 0.72
    canvas = Image.fromarray(np.clip(earr, 0, 255).astype(np.uint8)).convert("RGBA")
    dr = ImageDraw.Draw(canvas, "RGBA")
    # terrain
    tex = Image.fromarray(terrain, "RGB").resize((mw - 90, mh - 90), Image.NEAREST)
    canvas.paste(tex, (cx - (mw - 90)//2, cy - (mh - 90)//2))
    dr = ImageDraw.Draw(canvas, "RGBA")
    # inner frame line
    dr.rectangle([cx - (mw-90)//2, cy - (mh-90)//2, cx + (mw-90)//2, cy + (mh-90)//2], outline=(84, 70, 48, 255), width=3)

    def label(txt, lx, ly, tx_, ty_, alpha):
        if alpha <= 0: return
        dr.ellipse([tx_ - 5, ty_ - 5, tx_ + 5, ty_ + 5], fill=(255, 255, 255, alpha))
        f = gfx.font(21, True)
        bb = dr.textbbox((0, 0), txt, font=f)
        tw_, th_ = bb[2] - bb[0], bb[3] - bb[1]
        dr.rectangle([lx - 10, ly - 34, lx + tw_ + 10, ly + 8], fill=(20, 20, 20, alpha))
        dr.text((lx, ly - 31), txt, font=f, fill=(245, 245, 245, alpha))
        dr.line([lx + tw_/2, ly + 8, tx_, ty_], fill=(255, 255, 255, int(alpha * 0.85)), width=2)

    def ramp(start, dur=0.5):
        return int(255 * min(max((local - start) / dur, 0), 1))

    # label positions (absolute px)
    label("Cornucopia", int(0.435 * W), int(0.415 * H), int(0.462 * W), int(0.50 * H), ramp(0.7))
    label("Castle",    int(0.675 * W), int(0.225 * H), int(0.682 * W), int(0.285 * H), ramp(1.1))
    label("Tower",     int(0.425 * W), int(0.665 * H), int(0.447 * W), int(0.73 * H), ramp(1.5))
    label("Home",      int(0.215 * W), int(0.265 * H), int(0.238 * W), int(0.345 * H), ramp(1.9))

    canvas = apply_camera(canvas, base_zoom, 10 * math.sin(local * 1.1), 8 * math.sin(local * 0.8 + 2))
    canvas = vignette(canvas, 72, 0.44)
    return canvas

# ---------- vanilla helpers ----------
def vbox(dr, x, y, w, h, d, color):
    """Vanilla-ish box with MC face shading. (x,y) = front-top-left, d = depth extrusion px up-right."""
    c = np.array(color, np.float32)
    front = tuple((c * 0.8).astype(np.uint8))     # south face
    top = tuple(np.clip(c * 1.0, 0, 255).astype(np.uint8))
    side = tuple((c * 0.62).astype(np.uint8))     # east face (dark)
    dr.rectangle([x, y, x + w, y + h], fill=front)
    dr.polygon([(x, y), (x + d, y - d), (x + w + d, y - d), (x + w, y)], fill=top)
    dr.polygon([(x + w, y), (x + w + d, y - d), (x + w + d, y + h - d), (x + w, y + h)], fill=side)

def vanilla_sky(canvas, clouds=True, t=0, flat=(123, 167, 255)):
    img = Image.new("RGBA", (W, H), (*flat, 255))
    dr = ImageDraw.Draw(img, "RGBA")
    if clouds:
        draw_clouds(dr, [(150, 130, 1.6), (520, 70, 1.2), (760, 150, 1.9), (1100, 95, 1.3), (1420, 160, 1.7), (1780, 80, 1.4), (350, 220, 1.1), (950, 230, 1.5), (1350, 250, 1.0)], t, color=(255, 255, 255, 255))
    return img

def vanilla_grass_overlay(canvas, alpha=90):
    """Add Minecraft-style grass noise speckle."""
    r = np.random.default_rng(77)
    noise = r.normal(0, 12, (H, W, 1)).astype(np.float32)
    arr = np.array(canvas).astype(np.float32) + noise
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))

def avatar_minifig(dr, x, y, h, skin, shirt, pants, scale=1.0):
    w = h * 0.36
    dr.rectangle([x - w/2, y - h, x + w/2, y - h*0.62], fill=shirt)       # torso
    dr.rectangle([x - w*0.38, y - h*1.0 - h*0.24, x + w*0.38, y - h*1.0], fill=skin)  # head
    dr.rectangle([x - w/2, y - h*0.62, x - w*0.06, y], fill=pants)
    dr.rectangle([x + w*0.06, y - h*0.62, x + w/2, y], fill=pants)

# ============ S9: pedestal + Sword4000 (30.6 - 33.47) ============
def s09(t):
    local = t - 30.6
    canvas = vanilla_sky(None, t=t)
    dr = ImageDraw.Draw(canvas, "RGBA")
    horizon = 415
    arr = np.array(canvas)
    arr = gfx.ground_plane(arr, "meadow", horizon, cam_h=3.2, focal=560, cam_x=0, tex_scale=0.42, brightness=1.02, smooth=True)
    canvas = Image.fromarray(arr)
    dr = ImageDraw.Draw(canvas, "RGBA")

    # big house back-center (timber frame, dark roof)
    hx, hy = 660, 150
    vbox(dr, hx, hy + 120, 560, 190, 16, (186, 158, 122))           # walls
    dr.polygon([(hx - 40, hy + 122), (hx + 280, hy - 10), (hx + 600, hy + 122)], fill=(48, 44, 50))
    dr.polygon([(hx - 40, hy + 122), (hx + 280, hy - 10), (hx + 280, hy + 30)], fill=(36, 34, 40))
    dr.rectangle([hx + 180, hy + 200, hx + 260, hy + 310], fill=(96, 64, 36))
    dr.rectangle([hx + 330, hy + 150, hx + 420, hy + 215], fill=(226, 226, 230))
    dr.rectangle([hx + 60, hy + 160, hx + 130, hy + 215], fill=(226, 226, 230))
    # stone fence colonnade in front of house
    for i in range(9):
        px = 520 + i * 110
        vbox(dr, px, 320, 44, 95, 8, (150, 150, 152))
    vbox(dr, 480, 290, 1060, 34, 10, (158, 158, 160))
    # stone brick terrace base
    vbox(dr, 480, 405, 1060, 55, 12, (138, 138, 140))
    for yy in (420, 445):
        dr.line([480, yy, 1540, yy], fill=(100, 100, 102), width=2)

    # pine trees
    for x, h in [(180, 260), (330, 300), (480, 225), (1150, 320), (1330, 250), (1500, 290), (1700, 235), (60, 230), (1850, 250)]:
        pine_tree(dr, x, horizon + 130, h, (26, 74, 34))

    # distant smoke puffs above house
    for i, (sx, sy, sr) in enumerate([(1010, 210, 12), (1035, 185, 16), (1062, 158, 21), (1090, 128, 26)]):
        dr.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill=(215, 215, 215, 150))

    # pedestal center
    ped_scale = 0.55 + 0.5 * min(local / 2.2, 1.0)
    ped_w = int(210 * ped_scale); ped_h = int(120 * ped_scale)
    pcx, pbase = 960, 1000
    vbox(dr, pcx - ped_w//2, pbase - ped_h, ped_w, ped_h, int(26 * ped_scale) + 6, (142, 142, 144))
    dr.rectangle([pcx - ped_w//2, pbase - ped_h, pcx + ped_w//2, pbase - ped_h + int(26*ped_scale)], fill=(158, 158, 160))
    dr.line([pcx - ped_w//2, pbase - ped_h//2, pcx + ped_w//2, pbase - ped_h//2], fill=(104, 104, 106), width=3)
    vbox(dr, pcx - int(ped_w*0.62), pbase, int(ped_w*1.24), int(46*ped_scale), int(30*ped_scale)+8, (132, 132, 134))

    # Sword4000 standing on pedestal (facing away)
    S = characters
    S.draw_mc(canvas, pcx, pbase - ped_h + 4, int(300 * ped_scale), dict(
        head=(228, 214, 192), face="scarf", torso=(56, 56, 62), torso_kind="checker",
        arms=(44, 74, 205), legs=(176, 32, 36), facing="away"))
    # name tag (MC style)
    f = gfx.font(30, True)
    name = "Sword4000"
    bb = dr.textbbox((0, 0), name, font=f)
    tw_ = bb[2] - bb[0]
    tx = pcx - tw_/2
    ty = pbase - ped_h - int(315 * ped_scale) - 46
    dr.text((tx + 2, ty + 2), name, font=f, fill=(40, 40, 40, 255))
    dr.text((tx, ty), name, font=f, fill=(255, 255, 255, 255))

    zoom = 1.12 - 0.12 * min(local / 2.2, 1.0)
    canvas = apply_camera(canvas, zoom, 0, 130 - 130 * min(local / 2.2, 1.0))
    canvas = vanilla_grass_overlay(canvas, 60)
    canvas = vignette(canvas, 26, 0.35)
    return canvas

# ============ S10: castle town aerial (33.47 - 38.0) ============
def s10(t):
    local = t - 33.47
    horizon = 265
    canvas = vanilla_sky(None, t=t)
    dr = ImageDraw.Draw(canvas, "RGBA")
    arr = np.array(canvas)
    arr = gfx.ground_plane(arr, "meadow", horizon, cam_h=9.0, focal=430, cam_x=-80 + local * 22, tex_scale=0.6, brightness=1.02, smooth=True)
    canvas = Image.fromarray(arr)
    dr = ImageDraw.Draw(canvas, "RGBA")

    def house(dr, x, base_y, w, h, roof_h, wall=(186, 158, 122), roof=(44, 42, 48)):
        dr.rectangle([x, base_y - h, x + w, base_y], fill=wall)
        # timber beams
        for xx in range(x + 18, x + w, 62):
            dr.rectangle([xx, base_y - h, xx + 10, base_y], fill=(84, 62, 44, 255))
        dr.rectangle([x, base_y - int(h*0.42), x + w, base_y - int(h*0.42) + 8], fill=(84, 62, 44, 255))
        # roof (stepped gable)
        steps = 4
        for i in range(steps):
            sw = w + 60 - i * (w * 0.16)
            yy = base_y - h - i * (roof_h / steps)
            dr.rectangle([x + (w - sw) / 2, yy - roof_h / steps, x + (w + sw) / 2, yy], fill=roof if i % 2 else tuple(min(255, int(c*1.25)) for c in roof))
        dr.rectangle([x + w*0.38, base_y - h*0.52, x + w*0.62, base_y], fill=(84, 58, 34, 255))  # door
        # windows
        for wx in range(x + 24, x + w - 20, 74):
            dr.rectangle([wx, base_y - h*0.72, wx + 22, base_y - h*0.5], fill=(236, 236, 240, 255))

    # ground plaza (stone circle area)
    dr.ellipse([330, 420, 1560, 1010], fill=(148, 146, 142, 255))
    dr.ellipse([420, 470, 1470, 960], fill=(158, 156, 152, 255))

    # stone ring wall with archway
    wall_c = (138, 138, 140)
    dr.rectangle([250, 520, 1650, 585], fill=wall_c)
    for yy in (535, 560):
        dr.line([250, yy, 1650, yy], fill=(103, 103, 105), width=3)
    for i in range(9):
        px = 280 + i * 165
        if 850 < px < 1130:
            continue  # arch opening center
        vbox(dr, px, 480, 46, 105, 8, wall_c)
    # archway posts center
    vbox(dr, 815, 430, 60, 155, 10, (150, 150, 152))
    vbox(dr, 1035, 430, 60, 155, 10, (150, 150, 152))
    vbox(dr, 815, 395, 280, 40, 8, (158, 158, 160))

    # buildings inside ring
    house(dr, 470, 520, 260, 150, 85, wall=(196, 168, 130), roof=(44, 42, 48))
    house(dr, 800, 470, 330, 210, 110, wall=(206, 178, 138), roof=(52, 48, 54))
    house(dr, 1180, 530, 240, 140, 75, wall=(180, 154, 120), roof=(44, 42, 48))
    # central tall tower with spire
    dr.rectangle([870, 140, 1020, 480], fill=(60, 58, 64, 255))
    dr.rectangle([870, 140, 905, 480], fill=(44, 42, 48, 255))
    dr.polygon([(850, 140), (945, 10), (1040, 140)], fill=(38, 36, 42, 255))
    dr.polygon([(880, 140), (945, 40), (945, 140)], fill=(52, 50, 56, 255))
    dr.rectangle([920, 105, 970, 132], fill=(236, 220, 150, 255))
    dr.rectangle([905, 205, 935, 235], fill=(236, 220, 150, 255))
    dr.rectangle([955, 205, 985, 235], fill=(236, 220, 150, 255))
    # secondary spire
    dr.rectangle([1120, 300, 1200, 470], fill=(52, 50, 56, 255))
    dr.polygon([(1105, 300), (1160, 190), (1215, 300)], fill=(38, 36, 42, 255))

    # pines inside + outside ring
    for x, h, yb in [(380, 130, 560), (640, 150, 540), (760, 120, 545), (1300, 145, 555), (1420, 120, 560),
                     (200, 180, 640), (1700, 190, 650), (100, 150, 720), (1800, 160, 760), (520, 110, 620), (1220, 100, 610)]:
        pine_tree(dr, x, yb, h, (24, 66, 32))

    # dirt path bottom
    dr.polygon([(700, 1080), (1150, 1080), (1035, 900), (820, 900)], fill=(146, 112, 66, 255))

    # rows of tiny avatars on pedestals along bottom
    peds = [(150, 1015), (330, 1000), (505, 1018), (770, 1005), (980, 1020), (1155, 1000), (1330, 1018), (1510, 1003), (1700, 1016), (1855, 1005)]
    skins = [(220, 200, 180), (120, 90, 60), (200, 160, 120), (240, 230, 220), (80, 80, 110), (190, 140, 90), (160, 110, 200), (90, 140, 200), (210, 120, 120), (140, 200, 170)]
    shirts = [(60, 90, 200), (180, 40, 40), (70, 70, 120), (40, 160, 160), (120, 60, 180), (220, 200, 60), (60, 60, 60), (230, 230, 230), (140, 40, 160), (200, 130, 40)]
    pants  = [(30, 30, 40), (120, 40, 40), (60, 60, 60), (200, 200, 200), (40, 40, 70), (90, 70, 30), (120, 40, 40), (40, 40, 40), (200, 30, 30), (60, 60, 30)]
    for i, (px, py) in enumerate(peds):
        vbox(dr, px - 22, py - 16, 44, 16, 6, (132, 132, 134))
        avatar_minifig(dr, px, py - 16, 44, skins[i], shirts[i], pants[i])

    # chimney smoke
    for i, (sx, sy, sr) in enumerate([(940, 120, 9), (962, 96, 12), (986, 72, 15)]):
        dr.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill=(225, 225, 225, 165))

    canvas = apply_camera(canvas, 1.0 + 0.05 * local / 4.5, -60 + (local / 4.5) * 130, 14)
    canvas = vanilla_grass_overlay(canvas, 55)
    canvas = vignette(canvas, 20, 0.32)
    return canvas

# ============ S11: FP forest fight + golden apple (38.0 - 42.2) ============
def s11(t):
    local = t - 38.0
    H_hz = 640
    img_np = sky_img((52, 68, 96), (82, 104, 132), (150, 170, 190), H_hz)
    canvas = Image.fromarray(img_np, "RGB").convert("RGBA")
    dr = ImageDraw.Draw(canvas, "RGBA")

    # canopy overhead: dark mass with sky holes
    r = np.random.default_rng(21)
    canopy = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cd = ImageDraw.Draw(canopy)
    for i in range(46):
        x = r.random() * W
        y = r.random() * 260 - 80
        rw = 130 + r.random() * 210
        rh = 90 + r.random() * 130
        shade = int(18 + r.random() * 34)
        cd.ellipse([x - rw, y - rh, x + rw, y + rh], fill=(shade, shade + 26, shade + 12, 255))
    canvas.alpha_composite(canopy)
    dr = ImageDraw.Draw(canvas, "RGBA")

    # distant treeline silhouettes
    for x in range(0, W, 34):
        h = 120 + 130 * abs(math.sin(x * 1.7 + 0.4)) + 60 * math.sin(x * 4.3)
        dr.polygon([(x, H_hz + 30), (x + 17, H_hz + 30 - h), (x + 34, H_hz + 30)], fill=(30, 44, 36, 255))

    # ground: dark grass + path
    arr = np.array(canvas)
    arr = gfx.ground_plane(arr, "grass", H_hz, cam_h=1.7, focal=500, cam_x=30*math.sin(local*0.8), tex_scale=0.8, brightness=0.52)
    canvas = Image.fromarray(arr)
    dr = ImageDraw.Draw(canvas, "RGBA")
    # path center
    dr.polygon([(760, 1080), (1160, 1080), (1010, 645), (905, 645)], fill=(96, 84, 58, 255))
    dr.polygon([(760, 1080), (830, 1080), (925, 645), (905, 645)], fill=(74, 62, 40, 255))
    dr.polygon([(1090, 1080), (1160, 1080), (1010, 645), (985, 645)], fill=(74, 62, 40, 255))

    # god rays
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bd = ImageDraw.Draw(ov)
    for (x0, w0, al) in [(300, 120, 34), (760, 70, 44), (1120, 150, 30), (1500, 90, 38)]:
        bd.polygon([(x0, -20), (x0 + w0, -20), (x0 + w0 * 2.2, H), (x0 - w0 * 0.7, H)], fill=(214, 240, 235, al))
    canvas.alpha_composite(ov)
    dr = ImageDraw.Draw(canvas, "RGBA")

    # big foreground trunks
    def trunk(x, w, lean=0):
        dr.polygon([(x, 0), (x + w, 0), (x + w - 40 + lean, H), (x - 40 + lean, H)], fill=(46, 30, 18, 255))
        dr.line([x + w*0.28, 10, x + w*0.28 - 30 + lean, H], fill=(28, 18, 10, 255), width=10)
        dr.line([x + w*0.72, 10, x + w*0.72 - 45 + lean, H], fill=(66, 45, 28, 255), width=8)
    trunk(-30, 250, -25)
    trunk(1580, 330, 30)

    # bushes
    for x, y, s in [(210, 760, 1.1), (1650, 720, 1.3), (480, 700, 0.8), (1330, 690, 0.75)]:
        for i in range(7):
            ox = (i - 3) * 26 * s
            h = (34 + 30 * abs(math.sin(i * 2.3 + x))) * s
            dr.ellipse([x + ox - 24*s, y - h, x + ox + 24*s, y + 10], fill=(24, 46, 26, 255))

    S = characters
    # opponent conexion approaching
    approach = min(local / 1.75, 1.0)
    approach = approach * approach * (3 - 2 * approach)
    opp_h = 190 + (520 - 190) * approach
    opp_y = 815 + (905 - 815) * approach
    opp_x = 905 + 30 * math.sin(local * 1.3)
    hurt = math.exp(-max(0.0, t - 39.82) * 6.5) * 1.0 if t > 39.82 else 0.0
    flinch = -35 * min(max((t - 39.82) / 0.18, 0), 1) if t > 39.82 else 0
    opp_walk = t * 6.4 if t < 39.8 else None
    S.draw_mc(canvas, opp_x + flinch, opp_y, opp_h, dict(
        head=(110, 232, 235), face="connection", torso=(110, 232, 235), arms=(110, 232, 235), legs=(110, 232, 235),
        walk=opp_walk, red=hurt, sword="right", sword_kind="ice", sword_ang=-50, facing="front"))
    # opponent health for nametag
    health = 0.9 if t < 39.82 else 0.45
    overlays.draw_nametag(canvas, opp_x + flinch, opp_y - opp_h - 66, "conexion", health=health)

    # combat flash at 39.82
    if 39.7 < t < 40.35:
        al = int(255 * (1 - abs(t - 39.88) / 0.3))
        sword_slash(dr, opp_x - 60, opp_y - opp_h * 0.55, int(opp_h * 0.55), 120, 260, alpha=max(al, 0), width=34, color=(235, 255, 250))
        sparks(dr, opp_x - 40, opp_y - opp_h * 0.5, 26, seed=int(t * 77), spread=150, color=(180, 250, 240))

    # player hand + golden apple raising
    apple_u = min(max((t - 40.0) / 0.4, 0), 1)
    apple_u = 1 - (1 - apple_u) ** 2
    if apple_u > 0:
        bob = math.sin((t - 40.0) * 9) * 14 * (1 if (t - 40.0) < 1.7 else 0)
        # dark navy sleeve from bottom center-right
        arm_w = 150
        ax0 = int(gfx.W * 0.44) - arm_w // 2 + int(40 * apple_u)
        ay0 = int(gfx.H + 40 - (300 + 130 * apple_u))
        dr.polygon([(ax0 - 55, gfx.H + 30), (ax0 + arm_w + 55, gfx.H + 30), (ax0 + arm_w, ay0 + 150), (ax0, ay0 + 150)], fill=(30, 32, 46, 255))
        dr.polygon([(ax0 - 55, gfx.H + 30), (ax0 - 10, gfx.H + 30), (ax0 + 30, ay0 + 150), (ax0, ay0 + 150)], fill=(20, 22, 33, 255))
        # hand
        dr.polygon([(ax0 + 12, ay0 + 120), (ax0 + arm_w - 12, ay0 + 120), (ax0 + arm_w - 20, ay0 + 30), (ax0 + 20, ay0 + 30)], fill=(122, 84, 56, 255))
        # apple
        s = 62 * (1 + 0.12 * math.sin((t - 40.0) * 18) * (1 if (t - 40.0) < 1.7 else 0))
        characters.draw_golden_apple(canvas, int(gfx.W * 0.47) + int(30 * apple_u), ay0 + 30 + int(bob), s / 2.0)
        # bite particles
        if 40.35 < t < 41.9:
            pseed = int((t - 40.35) * 14)
            sparks(dr, int(gfx.W * 0.47) + 30, ay0 + 20 + int(bob), 8, seed=pseed + 400, spread=70, color=(255, 226, 110))
            # xp orbs (green)
            r2 = np.random.default_rng(pseed + 900)
            for i in range(6):
                a = r2.random() * math.tau
                d = 30 + r2.random() * 85 + (t - 40.35) * 30
                dr.ellipse([gfx.W*0.47 + 30 + math.cos(a)*d - 4, ay0 - 10 + bob + math.sin(a)*d*0.7 - 4,
                            gfx.W*0.47 + 30 + math.cos(a)*d + 4, ay0 - 10 + bob + math.sin(a)*d*0.7 + 4], fill=(140, 255, 90, 230))
    # diamond sword held lower-right
    characters.draw_diamond_sword_fp(canvas)

    # camera bob + shake on hit
    bob_y = math.sin(t * 1.9) * 6 + math.sin(t * 3.7) * 3
    shake = 0.0
    dt2 = t - 39.85
    if 0 < dt2 < 0.5:
        shake = math.sin(dt2 * 36) * 11 * math.exp(-dt2 * 6.5)
    canvas = apply_camera(canvas, 1.02, 24 * math.sin(t * 0.55) + shake, bob_y - 8 + shake * 0.6)
    damage_tint(canvas, max(0.0, math.exp(-max(0.0, t - 39.82) * 5.5) * 0.75 - 0.05) if t > 39.82 else 0.0)
    canvas = vignette(canvas, 60, 0.42)
    return canvas

# ============ S14: spawn field, FP (44.4 - 50.9) ============
def _spawn_complex(dr, base_y, scale=1.0, torch=True):
    """The Hunger Games spawn structure: colonnade + buildings."""
    sc = scale
    # back buildings
    dr.rectangle([int(W*0.30), int(base_y - 210*sc), int(W*0.47), int(base_y)], fill=(190, 162, 126))
    dr.polygon([(int(W*0.285), int(base_y - 208*sc)), (int(W*0.385), int(base_y - 300*sc)), (int(W*0.485), int(base_y - 208*sc))], fill=(52, 48, 54))
    dr.polygon([(int(W*0.285), int(base_y - 208*sc)), (int(W*0.385), int(base_y - 300*sc)), (int(W*0.385), int(base_y - 208*sc))], fill=(40, 37, 43))
    dr.rectangle([int(W*0.615), int(base_y - 235*sc), int(W*0.78), int(base_y)], fill=(172, 148, 116))
    dr.polygon([(int(W*0.60), int(base_y - 233*sc)), (int(W*0.6975), int(base_y - 330*sc)), (int(W*0.795), int(base_y - 233*sc))], fill=(50, 46, 52))
    # timber beams on buildings
    for i in range(4):
        x = int(W*0.315) + i * int(W*0.043)
        dr.rectangle([x, int(base_y - 208*sc), x + int(10*sc), int(base_y)], fill=(84, 62, 44))
    for i in range(4):
        x = int(W*0.625) + i * int(W*0.048)
        dr.rectangle([x, int(base_y - 233*sc), x + int(10*sc), int(base_y)], fill=(84, 62, 44))
    # windows warm
    for wx in [0.335, 0.40, 0.645, 0.725]:
        dr.rectangle([int(W*wx), int(base_y - 150*sc), int(W*(wx + 0.028)), int(base_y - 92*sc)], fill=(240, 224, 150))
    # side wall arms (stone)
    vbox(dr, int(W*0.20), int(base_y - 60*sc), int(W*0.14), int(60*sc), 10, (132, 132, 134))
    vbox(dr, int(W*0.66), int(base_y - 60*sc), int(W*0.16), int(60*sc), 10, (132, 132, 134))
    # colonnade pillars
    n = 9
    for i in range(n):
        px = int(W * (0.235 + i * 0.066))
        vbox(dr, px, int(base_y - 132*sc), int(34*sc), int(132*sc), 8, (148, 148, 150))
    vbox(dr, int(W*0.215), int(base_y - 160*sc), int(W*0.575), int(30*sc), 10, (156, 156, 158))
    # torch left foreground
    if torch:
        tx = int(W*0.10)
        vbox(dr, tx, int(base_y - 118*sc), int(26*sc), int(118*sc), 6, (118, 118, 120))
        dr.rectangle([tx + 2, int(base_y - 150*sc), tx + int(22*sc), int(base_y - 118*sc)], fill=(70, 46, 26))
        dr.polygon([(tx - 2, int(base_y - 150*sc)), (tx + int(12*sc), int(base_y - 196*sc)), (tx + int(26*sc), int(base_y - 150*sc))], fill=(255, 176, 46, 255))
        dr.polygon([(tx + 3, int(base_y - 150*sc)), (tx + int(12*sc), int(base_y - 178*sc)), (tx + int(21*sc), int(base_y - 150*sc))], fill=(255, 226, 120, 255))

def _field_grass(canvas, horizon, t, sway=True):
    dr = ImageDraw.Draw(canvas, "RGBA")
    # tall grass blades scattered (deterministic positions)
    r = np.random.default_rng(51)
    spots = []
    for i in range(240):
        x = r.random() * W
        y = horizon + 40 + r.random() * (H - horizon)
        depth = (y - horizon) / (H - horizon)
        s = 0.5 + depth * 1.6
        spots.append((x, y, s, 3000 + i))
    grass_tufts(dr, spots, t, sway=sway)
    # dirt patches
    r2 = np.random.default_rng(52)
    for i in range(26):
        x = r2.random() * W; y = horizon + 30 + r2.random() * (H - horizon)
        s = 14 + r2.random() * 46 * ((y - horizon) / (H - horizon) + 0.4)
        dr.ellipse([x - s, y - s*0.36, x + s, y + s*0.36], fill=(128, 96, 56, 200))

def s14(t):
    local = t - 44.4
    horizon = 480
    canvas = vanilla_sky(None, t=t)
    arr = np.array(canvas)
    arr = gfx.ground_plane(arr, "meadow", horizon, cam_h=1.62, focal=500, cam_x=12 * math.sin(t * 0.5), tex_scale=0.38, brightness=1.08, smooth=True)
    canvas = Image.fromarray(arr)
    dr = ImageDraw.Draw(canvas, "RGBA")
    # dirt path to arch
    dr.polygon([(830, 1080), (1130, 1080), (1018, 480), (935, 480)], fill=(146, 116, 70, 255))
    dr.polygon([(830, 1080), (880, 1080), (950, 480), (935, 480)], fill=(118, 90, 52, 255))
    # spawn complex
    _spawn_complex(dr, horizon + 205, scale=1.35, torch=True)
    # pines both sides
    for x, h in [(60, 330), (235, 390), (420, 300), (1600, 350), (1785, 420), (1880, 300), (1240, 260), (300, 210)]:
        pine_tree(dr, x, horizon + 190, h, (26, 72, 34))
    # tall grass
    _field_grass(canvas, horizon + 90, t)
    # FP blue item bottom-right
    im = Image.new("RGBA", (420, 420), (0, 0, 0, 0))
    dd = ImageDraw.Draw(im)
    dd.polygon([(350, 30), (400, 70), (210, 260), (170, 220)], fill=(36, 60, 220, 255))
    dd.polygon([(350, 30), (380, 45), (205, 235), (185, 210)], fill=(80, 110, 255, 255))
    for i in range(5):
        for j in range(5):
            if (i + j) % 3 == 0:
                bx = 240 + i * 22; by = 130 + j * 22
                dd.rectangle([bx, by, bx + 16, by + 16], fill=(18, 34, 150, 255))
    dd.polygon([(60, 400), (290, 150), (330, 190), (100, 420)], fill=(22, 36, 150, 255))
    canvas.alpha_composite(im, (1620, 700))

    # camera breathing sway
    bob_y = math.sin(t * 1.65) * 5 + math.sin(t * 2.9 + 1) * 2.4
    sway_x = math.sin(t * 0.62) * 16
    canvas = apply_camera(canvas, 1.0, sway_x, bob_y)
    canvas = vanilla_grass_overlay(canvas, 40)
    return canvas

# ============ S15: "Go" pop + third-person sprint (50.9 - 51.93) ============

def s15(t):
    """Third person wide shot of Sword4000 sprinting."""
    local = t - 51.93
    horizon = 560
    canvas = vanilla_sky(None, t=t)
    arr = np.array(canvas)
    arr = gfx.ground_plane(arr, "meadow", horizon, cam_h=2.6, focal=430, cam_x=40 * math.sin(t*0.4), tex_scale=0.5, brightness=1.1, smooth=True)
    canvas = Image.fromarray(arr)
    dr = ImageDraw.Draw(canvas, "RGBA")
    # dirt path
    dr.polygon([(600, 1080), (1100, 1080), (1000, 560), (820, 560)], fill=(148, 118, 70, 255))
    # distant treeline
    for x in range(0, W, 26):
        h = 55 + 75 * abs(math.sin(x * 1.31 + 0.7))
        dr.polygon([(x, horizon + 4), (x + 13, horizon - h), (x + 26, horizon + 4)], fill=(30, 60, 28, 255))
    # ruins in mid distance (small stone blocks)
    for rx, rw, rh in [(520, 42, 26), (640, 34, 20), (1250, 46, 24), (1380, 30, 18), (1480, 52, 30)]:
        dr.rectangle([rx, horizon - rh + 30, rx + rw, horizon + 30], fill=(120, 120, 122, 255))
        dr.rectangle([rx, horizon - rh + 30, rx + rw, horizon - rh + 38], fill=(150, 150, 152, 255))
    # hill right
    dr.polygon([(1560, 240), (1920, 120), (1920, 560), (1600, 560)], fill=(52, 72, 30, 255))
    for i in range(12):
        dr.polygon([(1620 + i*28, 330 - i*3), (1633 + i*28, 270 - i*3), (1646 + i*28, 330 - i*3)], fill=(30, 52, 24, 255))
    # cherry tree (pink pixels) right
    dr.rectangle([1690, 330, 1712, 430], fill=(72, 52, 32))
    for i in range(30):
        r = np.random.default_rng(i + 60)
        x = 1640 + r.random() * 150; y = 280 + r.random() * 90
        dr.rectangle([x, y, x + 5, y + 5], fill=(232, 176, 210, 255) if i % 3 else (214, 130, 170, 255))

    # characters running away from camera (facing away)
    S = characters
    phase = t * 11.0
    bounce = abs(math.sin(phase)) * 26
    S.draw_mc(canvas, 950, 1000 - bounce, 260, dict(
        head=(228, 214, 192), face="scarf", torso=(56, 56, 62), torso_kind="checker",
        arms=(44, 74, 205), legs=(176, 32, 36), walk=phase, facing="away"))
    S.draw_mc(canvas, 1300, 860 + 4 * math.sin(t * 7), 175, dict(
        head=(18, 18, 24), face="chazaa", torso=(20, 20, 28), arms=(20, 20, 28), legs=(20, 20, 28),
        walk=phase - 1.5, lean=0.3, facing="away"))
    # 'Chazaa' nametag
    f = gfx.font(19, True)
    dr.text((1300 - 30, 660), "Chazaa", font=f, fill=(40, 40, 40, 255))
    dr.text((1298, 658), "Chazaa", font=f, fill=(255, 255, 255, 255))
    # iron golem statue half-buried right
    dr.rectangle([1730, 590, 1852, 650], fill=(210, 214, 214, 255))
    dr.rectangle([1752, 560, 1830, 600], fill=(198, 202, 202, 255))
    dr.rectangle([1780, 525, 1802, 570], fill=(198, 202, 202, 255))
    dr.rectangle([1765, 535, 1790, 556], fill=(110, 120, 128, 255))
    # player shadow blobs
    dr.ellipse([880, 985, 1025, 1012], fill=(0, 0, 0, 60))
    dr.ellipse([1245, 845, 1355, 868], fill=(0, 0, 0, 60))

    _field_grass(canvas, horizon + 40, t)
    canvas = apply_camera(canvas, 1.0, 12 * math.sin(t * 0.8), 6 * math.sin(t * 1.3))
    canvas = vanilla_grass_overlay(canvas, 40)
    return canvas

def draw_big_go(img, t, y=0.435, size=150, alpha=1.0):
    """Yellow 3D 'Go' with punch-in."""
    punch = 1.0
    appear_t = 50.90 if y < 0.5 else 51.93
    dt = t - appear_t
    if dt < 0:
        return
    if dt < 0.28:
        punch = 1.55 - 0.55 * (1 - (1 - dt / 0.28) ** 2.4)
    txt = "Go"
    f = gfx.font(int(size * punch), True)
    dr = ImageDraw.Draw(img, "RGBA")
    bb = dr.textbbox((0, 0), txt, font=f)
    tw_, th_ = bb[2] - bb[0], bb[3] - bb[1]
    x0, y0 = (W - tw_) / 2, H * y - th_ / 2
    # outline passes
    offs = [(-6, 0), (6, 0), (0, -6), (0, 6), (-4, -4), (4, -4), (-4, 4), (4, 4)]
    for ox, oy in offs:
        dr.text((x0 + ox, y0 + oy), txt, font=f, fill=(90, 64, 12, int(255 * alpha)))
    dr.text((x0, y0), txt, font=f, fill=(255, 238, 64, int(255 * alpha)))

# ============ S16: FP sprint through archway (51.93 - 59.0) ============

def s17(t):
    local = t - 59.0
    # backdrop: night field, dim structures, obsidian player on bed
    horizon = 430
    img_np = sky_img((10, 16, 34), (22, 30, 54), (48, 56, 78), horizon)
    canvas = Image.fromarray(img_np, "RGB").convert("RGBA")
    dr = ImageDraw.Draw(canvas, "RGBA")
    arr = np.array(canvas)
    arr = gfx.ground_plane(arr, "meadow", horizon, cam_h=1.6, focal=480, cam_x=0, tex_scale=0.4, brightness=0.34, smooth=True)
    canvas = Image.fromarray(arr)
    dr = ImageDraw.Draw(canvas, "RGBA")
    _spawn_complex(dr, horizon + 190, scale=1.3, torch=False)
    # dark doorway silhouette + InProper player
    dr.rectangle([1180, 300, 1560, 720], fill=(12, 10, 16, 255))
    dr.polygon([(1180, 302), (1370, 230), (1560, 302)], fill=(12, 10, 16, 255))
    S = characters
    # obsidian skin player, facing front, cyan eyes
    S.draw_mc(canvas, 1440, 770, 265, dict(
        head=(8, 8, 12), face="chazaa", torso=(10, 10, 16), arms=(10, 10, 16), legs=(10, 10, 16), facing="front"))
    # bed beneath
    dr.rectangle([1330, 720, 1565, 780], fill=(196, 162, 92, 255))
    dr.rectangle([1330, 690, 1575, 726], fill=(214, 178, 106, 255))
    dr.rectangle([1330, 645, 1360, 725], fill=(150, 118, 64, 255))
    # InProper nametag
    f = gfx.font(26, True)
    dr.text((1440 - 64, 400), "InProper", font=f, fill=(20, 20, 20, 255))
    dr.text((1438, 398), "InProper", font=f, fill=(190, 220, 255, 255))

    # dim whole backdrop further
    ov = Image.new("RGBA", (W, H), (8, 10, 18, 120))
    canvas.alpha_composite(ov)
    dr = ImageDraw.Draw(canvas, "RGBA")

    # ---------- chest GUI ----------
    pw, ph = 460, 400
    px0, py0 = 690, 165
    # panel dropshadow
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rectangle([px0 + 5, py0 + 6, px0 + pw + 5, py0 + ph + 6], fill=(0, 0, 0, 130))
    canvas.alpha_composite(sh)
    dr = ImageDraw.Draw(canvas, "RGBA")
    dr.rectangle([px0, py0, px0 + pw, py0 + ph], fill=(198, 198, 198, 255))
    dr.rectangle([px0, py0, px0 + pw, py0 + 6], fill=(255, 255, 255, 255))
    dr.rectangle([px0, py0, px0 + 6, py0 + ph], fill=(255, 255, 255, 255))
    dr.rectangle([px0, py0 + ph - 6, px0 + pw, py0 + ph], fill=(85, 85, 85, 255))
    dr.rectangle([px0 + pw - 6, py0, px0 + pw, py0 + ph], fill=(85, 85, 85, 255))
    # title
    f_t = gfx.font(22, False)
    dr.text((px0 + 14, py0 + 12), "Chest", font=f_t, fill=(64, 64, 64, 255))
    f_i = gfx.font(20, False)
    dr.text((px0 + 14, py0 + 205), "Inventory", font=f_i, fill=(64, 64, 64, 255))

    def slot(x, y, icon=None, hovered=False):
        dr.rectangle([x, y, x + 46, y + 46], fill=(139, 139, 139, 255))
        dr.rectangle([x, y, x + 46, y + 3], fill=(55, 55, 55, 255))
        dr.rectangle([x, y, x + 3, y + 46], fill=(55, 55, 55, 255))
        dr.rectangle([x, y + 43, x + 46, y + 46], fill=(255, 255, 255, 255))
        dr.rectangle([x + 43, y, x + 46, y + 46], fill=(255, 255, 255, 255))
        if hovered:
            dr.rectangle([x, y, x + 46, y + 46], outline=(255, 255, 255, 255), width=3)

    # --- items (pixel drawings) ---
    def draw_flower(x, y):
        # white daisy: 8 petals + yellow center on stem
        cx, cy = x + 23, y + 18
        for ang in range(0, 360, 45):
            a = math.radians(ang)
            dr.ellipse([cx + math.cos(a)*9 - 5, cy + math.sin(a)*9 - 5, cx + math.cos(a)*9 + 5, cy + math.sin(a)*9 + 5], fill=(245, 245, 245, 255))
        dr.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], fill=(255, 226, 60, 255))
        dr.line([cx, cy + 6, cx, y + 42], fill=(46, 110, 40, 255), width=3)
        dr.polygon([(cx, y + 34), (cx - 7, y + 28), (cx, y + 24)], fill=(46, 110, 40, 255))

    def draw_sword_icon(x, y):
        dr.polygon([(x + 34, y + 6), (x + 40, y + 12), (x + 18, y + 34), (x + 12, y + 28)], fill=(200, 205, 212, 255))
        dr.polygon([(x + 10, y + 18), (x + 22, y + 30), (x + 15, y + 37), (x + 3, y + 25)], fill=(122, 84, 40, 255))
        dr.polygon([(x + 4, y + 38), (x + 12, y + 46), (x + 8, y + 49), (x, y + 41)], fill=(90, 60, 30, 255))

    def draw_helmet_icon(x, y):
        dr.ellipse([x + 6, y + 12, x + 40, y + 40], fill=(200, 205, 212, 255))
        dr.rectangle([x + 6, y + 26, x + 40, y + 40], fill=(200, 205, 212, 255))
        dr.rectangle([x + 13, y + 22, x + 19, y + 33], fill=(74, 74, 78, 255))
        dr.rectangle([x + 27, y + 22, x + 33, y + 33], fill=(74, 74, 78, 255))
        dr.rectangle([x + 6, y + 36, x + 40, y + 40], fill=(150, 155, 162, 255))

    def draw_berries_icon(x, y):
        for bx, by, br in [(x+13, y+28, 6), (x+24, y+20, 6), (x+31, y+31, 6), (x+17, y+13, 5), (x+30, y+12, 4)]:
            dr.ellipse([bx-br, by-br, bx+br, by+br], fill=(196, 34, 44, 255))
            dr.ellipse([bx-2, by-2, bx+1, by+1], fill=(255, 150, 150, 255))
        dr.polygon([(x+17, y+9), (x+24, y+2), (x+24, y+9)], fill=(70, 130, 60, 255))

    # chest grid (27 slots)
    gx, gy = px0 + 18, py0 + 42
    for row in range(3):
        for col in range(9):
            sx, sy = gx + col * 50, gy + row * 50
            if (row, col) == (0, 0):
                slot(sx, sy, hovered=False); draw_flower(sx, sy)
            elif (row, col) == (0, 6):
                slot(sx, sy, hovered=True); draw_sword_icon(sx, sy)
            else:
                slot(sx, sy)
    # inventory grid
    iy = py0 + 230
    for row in range(2):
        for col in range(9):
            sx, sy = gx + col * 50, iy + row * 50
            if (row, col) == (1, 4):
                slot(sx, sy, hovered=False); draw_helmet_icon(sx, sy)
            else:
                slot(sx, sy)
    # hotbar row
    hy = py0 + ph - 56
    for col in range(9):
        sx = gx + col * 50
        if col == 8:
            slot(sx, hy, hovered=False); draw_berries_icon(sx, hy)
        else:
            slot(sx, hy)

    # world label at top-right of panel in reference = player name; already drawn behind
    canvas = apply_camera(canvas, 1.0, 0, 0)
    return canvas

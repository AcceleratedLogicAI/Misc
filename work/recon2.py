"""Independent reconstruction of the reference screen-recording.

Everything is generated procedurally: block textures, terrain, buildings,
characters, HUD graphics, captions and the YouTube player chrome.
Renders 1807 frames at 1920x1080 / 30 fps, encoded with ffmpeg (no audio).
"""
import os, sys, math, json, glob, subprocess
import numpy as np
import cv2
from PIL import Image, ImageFont, ImageDraw
import engine2 as E
from engine2 import (M, AIR, GRASS, DIRT, STONE, SAND, SANDSTONE, WATER, LOG,
                     LEAVES, PLANKS, BRICK, GOLD, RED, WHITE, DARK, GLASS,
                     EMISSIVE, SKIN, SHIRT, PANTS, HAIR, BLACK, COBBLE, SNOW,
                     IRON, CARPET, QUARTZ, BLUE, GREEN, ORANGE, PURPLE, SPRUCE,
                     BIRCH, MOSS, GRAVEL, FLOWER, CHEST, DARKSTONE, WHITE_WOOL,
                     RED_WOOL, BLUE_WOOL, YELLOW)

W, H = 1920, 1080
FPS = 30
NFRAMES = 1807
RW, RH = 1280, 720
FONT_DIR = 'fonts'
F_ROBOTO = f'{FONT_DIR}/roboto-latin-400-normal.ttf'
F_MC = f'{FONT_DIR}/press-start-2p-latin-400-normal.ttf'
_fc = {}


def font(path, size):
    k = (path, size)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(path, size)
    return _fc[k]


# ------------------------------------------------------------------ text
def _text_rgba(text, path, size, color, shadow=None, sh_off=(2, 2), xscale=1.0):
    f = font(path, size)
    bbox = f.getbbox(text)
    w = max(1, int(math.ceil(f.getlength(text)))) + 16
    h = max(1, bbox[3] - bbox[1]) + 16
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    ox, oy = 6, 6 - bbox[1]
    if shadow is not None:
        d.text((ox + sh_off[0], oy + sh_off[1]), text, font=f, fill=shadow)
    d.text((ox, oy), text, font=f, fill=color)
    if xscale != 1.0:
        im = im.resize((max(1, int(w * xscale)), h), Image.Resampling.LANCZOS)
    return np.array(im), ox


def paste(img, rgba, x, y):
    h, w = rgba.shape[:2]
    x = int(x); y = int(y)
    if x >= W or y >= H or x + w <= 0 or y + h <= 0:
        return
    x0 = max(0, x); y0 = max(0, y); x1 = min(W, x + w); y1 = min(H, y + h)
    sub = rgba[y0 - y:y1 - y, x0 - x:x1 - x]
    a = sub[:, :, 3:4].astype(np.float32) / 255.0
    img[y0:y1, x0:x1] = (img[y0:y1, x0:x1].astype(np.float32) * (1 - a) +
                         sub[:, :, :3].astype(np.float32) * a).astype(np.uint8)


def roboto(img, text, x, y, size=48, color=(255, 255, 255), alpha=1.0):
    rgba, ox = _text_rgba(text, F_ROBOTO, size, tuple(color) + (255,))
    if alpha < 1.0:
        rgba[:, :, 3] = (rgba[:, :, 3] * alpha).astype(np.uint8)
    paste(img, rgba, x - ox, y - 6)


def mc_text(img, text, x, y, scale=2, color=(255, 255, 255), shadow=True, alpha=1.0):
    size = max(8, int(round(8 * scale)))
    sh = (0, 0, 0, 220) if shadow else None
    rgba, ox = _text_rgba(text, F_MC, size, tuple(color) + (255,),
                          shadow=sh, sh_off=(max(1, scale // 2), max(1, scale // 2)), xscale=0.78)
    if alpha < 1.0:
        rgba[:, :, 3] = (rgba[:, :, 3] * alpha).astype(np.uint8)
    paste(img, rgba, x, y)
    return rgba.shape[1]


def rect_alpha(img, x0, y0, x1, y1, color=(0, 0, 0), alpha=0.7):
    x0 = max(0, int(x0)); y0 = max(0, int(y0)); x1 = min(W, int(x1)); y1 = min(H, int(y1))
    if x1 <= x0 or y1 <= y0:
        return
    img[y0:y1, x0:x1] = (img[y0:y1, x0:x1].astype(np.float32) * (1 - alpha) +
                         np.array(color, np.float32) * alpha).astype(np.uint8)


# ------------------------------------------------------------------ captions
CAPTIONS = [
    (0, 63, "For years, people have joined Minecraft", "servers claiming to be the deadliest"),
    (63, 213, "players. But what would happen if 100 of", "the real deadliest Minecraft players"),
    (213, 363, "were all invited to the same server with", "the goal to be the last player standing?"),
    (363, 471, "Where to survive, they'll have to create", "some of the best traps ever seen in"),
    (471, 619, "Minecraft, build secure bases with their", "trustworthy teammates, and race to craft"),
    (619, 732, "legendary weapons to help prove", "themselves as the best players in the"),
    (732, 787, "themselves as the best players in the", "world. Well, today I dropped 100 players"),
    (787, 857, "world. Well, today I dropped 100 players", "into this map for the deadliest"),
    (857, 1013, "Minecraft Hunger Games of all time. This", "was by far my hardest challenge yet and"),
    (1013, 1136, "turned out to be one of the craziest", "stories I have ever been a part of. But"),
    (1136, 1280, "will I be the last one standing in my", "third annual Hunger Games? Well, with"),
    (1280, 1440, "only one life, 3 years of preparation", "was about to be put to the test."),
    (1440, 1534, ">> Wait, wait. I'm ruining it.", ">> Let's go."),
    (1534, 1617, ">> Oh, this is what I've been waiting all", "year for. stuff. Let's get stuff."),
    (1617, 1726, ">> This is what we've all been waiting for.", ">> What is this?"),
    (1726, 1790, ">> Dead spawn.", ">> Where is the chest?"),
    (1790, 1807, ">> Where are the chest? Oh, they're in the", "they're in the very middle."),
]


def controls_visible(i):
    if i <= 71:
        return 1.0
    if i <= 75:
        return max(0.0, 1.0 - (i - 71) / 4.0)
    if 1757 <= i <= 1783:
        return 1.0
    if 1784 <= i <= 1787:
        return max(0.0, 1.0 - (i - 1783) / 4.0)
    return 0.0


def draw_captions(img, i):
    cap = None
    for (a, b, l1, l2) in CAPTIONS:
        if a <= i < b:
            cap = (l1, l2); break
    if cap is None:
        return
    cvv = controls_visible(i)
    yoff = -71 * cvv
    for li, line in enumerate(cap):
        line = line.strip()
        if not line:
            continue
        f = font(F_ROBOTO, 48)
        ox = 417; oy = int(943 + 58 * li + yoff)
        adv = f.getlength(line)
        rect_alpha(img, 407, oy - 1, ox + adv + 15, oy + 57, (8, 8, 8), 0.75)
        roboto(img, line, ox, oy + 9, 48)


# ------------------------------------------------------------------ youtube UI
def draw_youtube_ui(img, i, time_str):
    c = controls_visible(i)
    if c <= 0:
        return
    for y in range(120):
        a = (1 - y / 120) * 0.55 * c
        img[y] = (img[y].astype(np.float32) * (1 - a)).astype(np.uint8)
    roboto(img, "100 Players Simulate Minecraft's Deadliest Hunger Games!", 11, 14, 18, alpha=c)
    for y in range(980, 1080):
        a = (y - 980) / 100 * 0.65 * c
        img[y] = (img[y].astype(np.float32) * (1 - a)).astype(np.uint8)
    rect_alpha(img, 0, 1076, W, 1080, (40, 40, 40), 0.5 * c)
    rect_alpha(img, 0, 1076, int(W * 0.013), 1080, (220, 30, 30), 0.9 * c)
    col = (238, 238, 238)
    # icons
    cv2.fillPoly(img, [np.array([[24, 1043], [24, 1065], [48, 1054]], np.int32)], col)
    cv2.rectangle(img, (58, 1044), (62, 1064), col, -1)
    cv2.fillPoly(img, [np.array([[64, 1044], [64, 1064], [82, 1054]], np.int32)], col)
    cv2.rectangle(img, (96, 1050), (104, 1060), col, -1)
    cv2.fillPoly(img, [np.array([[104, 1045], [104, 1065], [118, 1055]], np.int32)], col)
    roboto(img, time_str, 129, 1045, 15, alpha=c)
    roboto(img, "CC", 1773, 1042, 15, alpha=c)
    cv2.circle(img, (1710, 1053), 9, col, 2)
    cv2.circle(img, (1710, 1053), 3, col, -1)
    cv2.rectangle(img, (1830, 1043), (1862, 1063), col, 2)
    cv2.rectangle(img, (1836, 1049), (1856, 1059), col, 2)


# ------------------------------------------------------------------ world utils
def noise_field(seed, sx, sz, scale, octaves=2):
    rng = np.random.default_rng(seed)
    out = np.zeros((sx, sz), np.float32); amp = 1.0; tot = 0.0
    for o in range(octaves):
        cells = max(2, int(max(sx, sz) / (scale * (2 ** o))))
        low = rng.random((cells + 1, cells + 1)).astype(np.float32)
        up = cv2.resize(low, (sz, sx), interpolation=cv2.INTER_CUBIC)
        out += up * amp; tot += amp; amp *= 0.5
    return out / tot


class Scene:
    def __init__(self, world, characters=None, name=''):
        self.w = world
        self.chars = characters or []
        self.name = name


def nice_tree(w, x, y, z, h=8, leaf=LEAVES, trunk=LOG, seed=0):
    """Oak-like tree with layered canopy."""
    w.box(x, y, z, x + 1, y + h, z + 1, trunk)
    rng = np.random.default_rng(seed)
    layers = [(h - 4, 3, 3), (h - 2, 4, 3), (h, 3, 3), (h + 1, 2, 2)]
    for (ly, rad, thick) in layers:
        for dx in range(-rad, rad + 1):
            for dz in range(-rad, rad + 1):
                d = math.hypot(dx, dz)
                if d > rad + 0.35 or (d > rad - 0.6 and rng.random() < 0.25):
                    continue
                for dy in range(thick):
                    w.set(x + dx, y + ly + dy, z + dz, leaf)
    # hanging edges
    for dx in range(-3, 4):
        for dz in range(-3, 4):
            if abs(dx) == 3 or abs(dz) == 3:
                if rng.random() < 0.45:
                    w.set(x + dx, y + h - 1, z + dz, leaf)


def soft_patch(w, hgt, cx, cz, r, mat, top_only=True):
    for x in range(cx - r, cx + r + 1):
        for z in range(cz - r, cz + r + 1):
            if 0 <= x < w.a.shape[0] and 0 <= z < w.a.shape[2]:
                d = math.hypot(x - cx, z - cz)
                if d <= r - 0.5 or (d <= r + 0.8 and (x * 7 + z * 13) % 11 < 6):
                    top = int(hgt(x, z)) - 1
                    w.set(x, top, z, mat)


def build_plaza():
    w = E.World(200, 64, 200)
    n = noise_field(4, 200, 200, 50, 2)
    base = 10
    def hgt(x, z):
        return base + int(round((n[x, z] - 0.5) * 1.6))
    w.ground(hgt, GRASS, DIRT, STONE, 4)
    # packed earth plaza: organic region defined by smooth noise
    pn = noise_field(61, 200, 200, 22, 3)
    for x in range(200):
        for z in range(200):
            top = int(hgt(x, z)) - 1
            e = pn[x, z]
            # broad foreground path (bottom of frame) with organic edges
            dz = (z - 138) / 42.0
            dx = (x - 104) / 34.0
            if abs(dx) < 1.0 + 0.18 * math.sin(z * 0.11) and -0.15 < dz < 1.05:
                w.set(x, top, z, DIRT)
            elif abs(dx) < 1.5 and 0.4 < e < 0.62:
                w.set(x, top, z, DIRT)
    soft_patch(w, hgt, 96, 150, 11, GRASS)
    soft_patch(w, hgt, 118, 166, 8, GRASS)
    soft_patch(w, hgt, 124, 160, 6, GRASS)
    # hedges
    for z in range(112, 150):
        for y in range(10, 13):
            if z % 29 < 24:
                w.set(78, y, z, LEAVES)
                w.set(79, y, z, LEAVES)
    for x in range(78, 136):
        for y in range(10, 13):
            if x % 31 < 26:
                w.set(x, y, 114, LEAVES)
                w.set(x, y, 113, LEAVES)
    # trees
    for (tx, tz, hh, sd) in [(96, 112, 15, 1), (124, 110, 14, 2), (144, 108, 16, 3),
                             (82, 104, 13, 4), (170, 120, 14, 5), (74, 152, 12, 6),
                             (160, 152, 13, 7), (186, 104, 14, 8), (56, 118, 12, 9)]:
        nice_tree(w, tx, int(hgt(tx, tz)), tz, hh, seed=sd)
    # lamp posts
    for (px, pz) in [(90, 150), (126, 156), (150, 116)]:
        w.box(px, 10, pz, px + 1, 16, pz + 1, SPRUCE)
        w.set(px, 16, pz, EMISSIVE)
        w.box(px - 1, 16, pz - 1, px + 2, 17, pz + 2, DARKSTONE)
    # main sandstone / quartz building on the right
    bx, bz = 134, 100
    for x in range(bx, bx + 34):
        for z in range(bz, bz + 38):
            for y in range(10, 34):
                edge = x in (bx, bx + 35) or z in (bz, bz + 41)
                if edge:
                    w.set(x, y, z, QUARTZ if (y // 5) % 2 == 0 else SANDSTONE)
            w.set(x, 34, z, PLANKS)
            w.set(x, 35, z, SPRUCE)
    for x in range(bx + 2, bx + 34, 6):
        w.box(x, 12, bz - 2, x + 1, 28, bz, SPRUCE)
        for y in (16, 22):
            w.set(x, y, bz - 1, GLASS)
    w.box(bx - 3, 24, bz + 4, bx, 26, bz + 22, PLANKS)
    for z in range(bz + 4, bz + 23, 6):
        w.box(bx - 4, 24, z, bx - 3, 30, z + 1, SPRUCE)
        w.set(bx - 5, 30, z, EMISSIVE)
    w.box(bx + 12, 10, bz - 1, bx + 18, 17, bz + 1, DARK)
    # distant white towers
    for (tx, tz, hh, r) in [(54, 96, 34, 5), (44, 74, 38, 6), (30, 128, 28, 4)]:
        for x in range(tx - r, tx + r + 1):
            for z in range(tz - r, tz + r + 1):
                if (x - tx) ** 2 + (z - tz) ** 2 <= r * r:
                    w.box(x, 10, z, x + 1, 10 + hh, z + 1, WHITE)
        w.box(tx - r - 1, 10 + hh, tz - r - 1, tx + r + 2, 12 + hh, tz + r + 2, DARKSTONE)
        w.box(tx - 1, 12 + hh, tz - 1, tx + 2, 18 + hh, tz + 2, RED_WOOL)
    # castle silhouette far left / back
    for (tx, tz) in [(26, 66), (38, 54)]:
        w.box(tx, 10, tz, tx + 9, 32, tz + 9, SANDSTONE)
        w.box(tx - 1, 32, tz - 1, tx + 10, 36, tz + 10, BRICK)
    chars = []
    specs = [(102, 133, 3.6, 3, 1.0), (111, 132, 2.6, 7, 1.0), (106, 126, 3.9, 11, 1.0),
             (116, 124, 2.4, 4, 1.0), (97, 124, 4.3, 5, 1.0), (124, 128, 2.0, 8, 0.95),
             (100, 118, 4.5, 12, 0.95), (110, 116, 3.2, 9, 0.9), (118, 116, 2.4, 2, 0.9),
             (93, 116, 4.7, 6, 0.9), (130, 120, 1.6, 10, 0.9), (88, 132, 4.9, 14, 0.95)]
    for (cx, cz, yaw, seed, sc) in specs:
        chars.append({'pos': (cx + 0.5, float(hgt(cx, cz)), cz + 0.5), 'yaw': yaw,
                      'seed': seed, 'scale': sc})
    return Scene(w, chars, 'plaza'), hgt


def build_forest():
    w = E.World(200, 64, 200)
    n = noise_field(12, 200, 200, 30, 3)
    def hgt(x, z):
        return 10 + int(round((n[x, z] - 0.5) * 5))
    w.ground(hgt, GRASS, DIRT, STONE, 4)
    # dirt path winding through
    for z in range(20, 180):
        cx = 100 + int(18 * math.sin(z * 0.05))
        for x in range(cx - 4, cx + 5):
            w.set(x, int(hgt(x, z)) - 1, z, DIRT)
    # dense tall spruce forest
    rng = np.random.default_rng(21)
    for _ in range(46):
        x = int(rng.integers(12, 190)); z = int(rng.integers(12, 190))
        if abs(x - (100 + int(18 * math.sin(z * 0.05)))) < 10:
            continue
        hh = int(rng.integers(12, 20))
        y = int(hgt(x, z))
        w.box(x, y, z, x + 1, y + hh, z + 1, SPRUCE)
        for k in range(4, hh, 3):
            r = max(1, int((hh - k) / 3))
            w.box(x - r, y + k, z - r, x + r + 1, y + k + 2, z + r + 1, LEAVES if k % 2 else MOSS)
    # tall grass and flowers
    for _ in range(900):
        x = int(rng.integers(4, 196)); z = int(rng.integers(4, 196))
        top = int(hgt(x, z))
        if w.a[x, top, z] == AIR:
            w.set(x, top, z, FLOWER if rng.random() < 0.3 else GREEN)
    # wooden pillars right foreground
    for (px, pz) in [(158, 96), (166, 92), (150, 108)]:
        w.box(px, 10, pz, px + 2, 22, pz + 2, LOG)
        w.box(px - 1, 22, pz - 1, px + 3, 24, pz + 3, PLANKS)
    # a small cottage in the distance
    w.box(48, 10, 52, 64, 20, 66, PLANKS)
    w.box(46, 20, 50, 66, 23, 68, SPRUCE)
    w.box(54, 10, 51, 58, 15, 53, DARK)
    # glowing beacon beam
    for y in range(12, 58):
        w.set(122, y, 88, EMISSIVE)
        w.set(121, y, 88, GLASS)
        w.set(123, y, 88, GLASS)
    chars = [{'pos': (118.5, float(hgt(118, 108)), 108.5), 'yaw': 2.2, 'seed': 5, 'scale': 1.0},
             {'pos': (104.5, float(hgt(104, 120)), 120.5), 'yaw': 3.6, 'seed': 13, 'scale': 0.9},
             {'pos': (132.5, float(hgt(132, 96)), 96.5), 'yaw': 4.2, 'seed': 9, 'scale': 0.8}]
    return Scene(w, chars, 'forest'), hgt


def build_house():
    w = E.World(180, 64, 180)
    n = noise_field(31, 180, 180, 36, 2)
    def hgt(x, z):
        return 10 + int(round((n[x, z] - 0.5) * 3))
    w.ground(hgt, GRASS, DIRT, STONE, 4)
    # house
    x0, z0, x1, z1 = 52, 42, 104, 84
    for x in range(x0, x1):
        for z in range(z0, z1):
            for y in range(10, 20):
                if x in (x0, x1 - 1) or z in (z0, z1 - 1):
                    w.set(x, y, z, QUARTZ if (y % 5) else SPRUCE)
            w.set(x, 20, z, PLANKS)
    # gable roof
    for k in range(0, 12):
        for x in range(x0 - 1 - k, x1 + 1 + k):
            for z in range(z0 - 1 - k, z1 + 1 + k):
                if (z <= z0 + k or z >= z1 - 1 - k) or (x <= x0 + k or x >= x1 - 1 - k):
                    w.set(x, 21 + k, z, DARKSTONE if k < 2 else BRICK)
    # windows (lit)
    for wx in range(x0 + 6, x1 - 6, 10):
        for wy in (13, 17):
            w.box(wx, wy, z0 - 1, wx + 4, wy + 3, z0, GLASS)
            w.set(wx + 2, wy + 1, z0 - 1, EMISSIVE)
    # door / porch
    w.box(74, 10, z0 - 1, 80, 16, z0 + 1, DARK)
    w.box(70, 10, z0 - 4, 84, 11, z0 - 1, PLANKS)
    for px in (70, 83):
        w.box(px, 10, z0 - 4, px + 1, 15, z0 - 3, SPRUCE)
    # garden
    rng = np.random.default_rng(33)
    for _ in range(700):
        x = int(rng.integers(30, 150)); z = int(rng.integers(30, 150))
        top = int(hgt(x, z))
        if w.a[x, top, z] == AIR and top < 14:
            w.set(x, top, z, FLOWER if rng.random() < 0.35 else GREEN)
    for (tx, tz) in [(38, 36), (120, 40), (130, 110), (40, 120), (96, 120)]:
        w.tree(tx, int(hgt(tx, tz)), tz, 7)
    # path to door
    for z in range(z0 + 4, 140):
        for x in range(73, 82):
            w.set(x, int(hgt(x, z)) - 1, z, DIRT)
    chars = [{'pos': (88.5, 11.0, 96.5), 'yaw': 3.0, 'seed': 6, 'scale': 0.8},
             {'pos': (64.5, 11.0, 92.5), 'yaw': 3.4, 'seed': 10, 'scale': 0.7}]
    return Scene(w, chars, 'house'), hgt


def build_room():
    w = E.World(30, 24, 34)
    # floor pattern
    for x in range(30):
        for z in range(34):
            w.set(x, 0, z, PLANKS if ((x // 3 + z // 3) % 2) else SPRUCE)
            w.set(x, 1, z, PLANKS)
    # walls (stone brick and wood, 11 tall)
    for x in range(30):
        for y in range(2, 13):
            w.set(x, y, 0, QUARTZ if y < 4 else BRICK)
            w.set(x, y, 33, QUARTZ if y < 4 else BRICK)
    for z in range(34):
        for y in range(2, 13):
            w.set(0, y, z, PLANKS)
            w.set(29, y, z, PLANKS)
    for x in range(30):
        for z in range(34):
            w.set(x, 13, z, DARKSTONE)
            w.set(x, 14, z, PLANKS)
    # beams
    for x in range(3, 30, 6):
        w.box(x, 2, 1, x + 1, 13, 2, LOG)
        w.box(x, 2, 31, x + 1, 13, 32, LOG)
    for z in range(3, 34, 6):
        w.box(1, 2, z, 2, 13, z + 1, LOG)
        w.box(27, 2, z, 28, 13, z + 1, LOG)
    w.box(1, 11, 1, 29, 12, 32, SPRUCE)
    # windows on the back wall with warm light
    for x in range(4, 26, 6):
        w.box(x, 6, 0, x + 4, 10, 1, GLASS)
        w.set(x + 2, 8, 0, EMISSIVE)
    # rug
    w.box(11, 2, 14, 20, 3, 22, CARPET)
    w.box(13, 2, 16, 18, 3, 20, RED_WOOL)
    # beds
    for (bx, bz) in [(3, 22), (3, 27), (24, 22), (24, 27)]:
        w.box(bx, 2, bz, bx + 3, 4, bz + 5, WHITE_WOOL)
        w.box(bx, 4, bz, bx + 3, 5, bz + 2, RED_WOOL)
    # chests and armour
    for (cx, cz) in [(8, 3), (10, 3), (18, 30), (20, 30)]:
        w.box(cx, 2, cz, cx + 1, 4, cz + 1, CHEST)
    w.box(23, 2, 4, 24, 6, 5, IRON)
    w.box(4, 2, 6, 5, 6, 7, IRON)
    # hanging lanterns
    for (lx, lz) in [(9, 9), (20, 9), (9, 25), (20, 25)]:
        w.set(lx, 10, lz, EMISSIVE)
    chars = [{'pos': (12.5, 2.0, 20.5), 'yaw': 2.6, 'seed': 15, 'scale': 1.0},
             {'pos': (18.5, 2.0, 18.5), 'yaw': 3.6, 'seed': 3, 'scale': 1.0},
             {'pos': (15.5, 2.0, 14.5), 'yaw': 0.4, 'seed': 7, 'scale': 1.0},
             {'pos': (8.5, 2.0, 16.5), 'yaw': 1.2, 'seed': 11, 'scale': 0.95},
             {'pos': (23.5, 2.0, 15.5), 'yaw': 4.6, 'seed': 2, 'scale': 0.95}]
    return Scene(w, chars, 'room'), None


def build_castle_map():
    """Plains arena with a walled castle complex ahead (shots 6 and 7)."""
    w = E.World(200, 64, 220)
    n = noise_field(51, 200, 220, 60, 2)
    def hgt(x, z):
        return 12 + int(round((n[x, z] - 0.5) * 1.4))
    w.ground(hgt, GRASS, DIRT, STONE, 4)
    cx, cz = 100, 70            # castle centre (ahead of the spawn at z~200)
    wall_z = cz + 34            # front wall
    # paved courtyard + plaza in front of the gate
    for x in range(cx - 46, cx + 47):
        for z in range(cz - 40, wall_z + 3):
            w.set(x, 11, z, STONE if (x // 5 + z // 5) % 3 else COBBLE)
    for x in range(cx - 30, cx + 31):
        for z in range(wall_z, wall_z + 26):
            w.set(x, 11, z, COBBLE if (x + z) % 7 else STONE)
    # curtain walls
    for x in range(cx - 42, cx + 43):
        for y in range(12, 22):
            if not (cx - 5 <= x <= cx + 5):
                w.set(x, y, wall_z, COBBLE)
        for y in range(12, 22):
            w.set(x, y, cz - 40, COBBLE)
    for z in range(cz - 40, wall_z + 1):
        for y in range(12, 22):
            w.set(cx - 42, y, z, COBBLE)
            w.set(cx + 42, y, z, COBBLE)
    for x in range(cx - 42, cx + 43, 3):
        w.box(x, 22, wall_z, x + 2, 24, wall_z + 1, COBBLE)
    # gate towers
    for (tx, tz) in [(cx - 9, wall_z), (cx + 7, wall_z)]:
        w.box(tx, 11, tz - 3, tx + 3, 30, tz + 3, QUARTZ)
        w.box(tx - 1, 30, tz - 4, tx + 4, 32, tz + 4, SPRUCE)
        w.box(tx, 32, tz - 1, tx + 3, 38, tz + 1, SPRUCE)
    # keep
    w.box(cx - 16, 12, cz - 18, cx + 16, 30, cz + 10, QUARTZ)
    for k in range(9):
        w.box(cx - 17 - k, 30 + k, cz - 19 - k, cx + 17 + k, 31 + k, cz + 11 + k,
              SPRUCE if k % 2 else BRICK)
    # corner towers
    for (tx, tz) in [(cx - 42, cz - 40), (cx + 42, cz - 40), (cx - 42, wall_z), (cx + 42, wall_z)]:
        w.box(tx - 3, 11, tz - 3, tx + 4, 34, tz + 4, QUARTZ)
        w.box(tx - 4, 34, tz - 4, tx + 5, 36, tz + 5, SPRUCE)
        w.box(tx - 1, 36, tz - 1, tx + 2, 42, tz + 2, SPRUCE)
    # side houses outside the walls
    for (hx, hz) in [(cx - 66, wall_z + 10), (cx + 52, wall_z + 16), (cx - 74, wall_z + 34)]:
        w.box(hx, 12, hz, hx + 20, 22, hz + 14, PLANKS)
        for k in range(7):
            w.box(hx - 1 - k, 22 + k, hz - 1, hx + 21 + k, 23 + k, hz + 15, DARKSTONE if k < 2 else BRICK)
        w.box(hx + 8, 12, hz - 1, hx + 12, 18, hz, DARK)
        for wx in (hx + 3, hx + 15):
            w.box(wx, 15, hz - 1, wx + 3, 19, hz, GLASS)
    # tall cypress trees lining the field
    rng = np.random.default_rng(77)
    for _ in range(38):
        x = int(rng.integers(8, 192)); z = int(rng.integers(wall_z + 8, 216))
        if abs(x - cx) < 12 and z < wall_z + 40:
            continue
        hh = int(rng.integers(16, 26)); y = int(hgt(x, z))
        w.box(x, y, z, x + 1, y + hh, z + 1, LOG)
        for k in range(3, hh, 2):
            r = max(1, int((hh - k) / 5))
            w.box(x - r, y + k, z - r, x + r + 1, y + k + 1, z + r + 1, LEAVES)
    # wide dirt path from spawn to gate
    for z in range(wall_z, 214):
        for x in range(cx - 6, cx + 7):
            w.set(x, int(hgt(x, z)) - 1, z, DIRT)
    # grass tufts / flowers
    for _ in range(900):
        x = int(rng.integers(4, 196)); z = int(rng.integers(4, 214))
        top = int(hgt(x, z))
        if w.a[x, top, z] == AIR and abs(x - cx) > 7:
            w.set(x, top, z, GREEN if rng.random() < 0.75 else FLOWER)
    # statue on a pedestal in the courtyard
    w.box(cx - 3, 12, 128, cx + 4, 14, 135, QUARTZ)
    w.box(cx - 2, 14, 129, cx + 3, 16, 134, SANDSTONE)
    chars = [{'pos': (cx + 0.5, 16.0, 131.5), 'yaw': 3.14, 'seed': 7, 'scale': 2.1},
             {'pos': (cx + 0.5, float(hgt(cx, 176)), 176.5), 'yaw': 3.14, 'seed': 7, 'scale': 1.0},
             {'pos': (cx + 12.5, float(hgt(cx + 12, 168)), 168.5), 'yaw': 2.6, 'seed': 4, 'scale': 1.0},
             {'pos': (cx - 14.5, float(hgt(cx - 14, 158)), 158.5), 'yaw': 3.4, 'seed': 12, 'scale': 1.0}]
    return Scene(w, chars, 'castle'), hgt


def build_map_image():
    """Procedural top-down map used for the map close-up shot."""
    S = 1024
    rng = np.random.default_rng(5)
    n = noise_field(7, S, S, 90, 4)
    n2 = noise_field(8, S, S, 30, 3)
    img = np.zeros((S, S, 3), np.uint8)
    land = (n * 0.7 + n2 * 0.3)
    for y in range(S):
        for x in range(S):
            v = land[y, x]
            if v < 0.34:
                c = (36, 52, 30)
            elif v < 0.40:
                c = (60, 84, 44)
            elif v > 0.66:
                c = (222, 230, 226) if n2[y, x] > 0.45 else (186, 200, 190)
            elif v > 0.58:
                c = (96, 130, 74)
            else:
                c = (72, 106, 56) if n2[y, x] < 0.5 else (84, 116, 62)
            img[y, x] = c
    # dark forest patches
    for _ in range(300):
        cx = int(rng.integers(0, S)); cy = int(rng.integers(0, S))
        r = int(rng.integers(6, 26))
        cv2.circle(img, (cx, cy), r, (44, 60, 34), -1)
    # lake
    cv2.ellipse(img, (740, 620), (70, 46), 20, 0, 360, (58, 96, 150), -1)
    cv2.ellipse(img, (740, 620), (52, 32), 20, 0, 360, (70, 112, 168), -1)
    # paths
    cv2.line(img, (300, 430), (520, 500), (120, 96, 66), 5)
    cv2.line(img, (520, 500), (700, 700), (120, 96, 66), 5)
    # castle footprint
    cv2.rectangle(img, (430, 300), (610, 430), (150, 150, 145), -1)
    cv2.rectangle(img, (470, 330), (570, 400), (110, 110, 108), -1)
    # cornucopia
    cv2.circle(img, (540, 500), 26, (170, 140, 70), -1)
    cv2.circle(img, (540, 500), 14, (200, 170, 90), -1)
    return cv2.GaussianBlur(img, (0, 0), 0.8)


# ------------------------------------------------------------------ scenes
SCENES = {}
_hgt = {}


def scenes():
    if SCENES:
        return SCENES
    for fn in (build_plaza, build_forest, build_house, build_room, build_castle_map):
        sc, h = fn()
        SCENES[sc.name] = sc
        _hgt[sc.name] = h
    SCENES['mapimg'] = build_map_image()
    return SCENES


def ground_y(name, x, z):
    h = _hgt.get(name)
    if h is None:
        return 10.0
    if callable(h):
        return float(h(int(x), int(z)))
    x = int(np.clip(x, 0, h.shape[0] - 1)); z = int(np.clip(z, 0, h.shape[1] - 1))
    return float(h[x, z])


# ------------------------------------------------------------------ camera paths
def smooth(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def cam_plaza(i):
    t = i / FPS
    u = smooth(t / 11.7)
    pos = (105 + 6 * u, 11.65 + 0.10 * u, 138.5 - 2 * u)
    yaw = math.pi - 0.02 + 0.06 * u
    pitch = 0.02 - 0.02 * u
    return E.make_camera(pos, yaw, pitch, 58)


def cam_forest(i):
    t = (i / FPS - 11.7) / 4.2
    u = smooth(t)
    pos = (96 + 12 * u, 11.75 + 0.3 * u, 132 - 18 * u)
    yaw = 2.86 - 0.22 * u
    pitch = 0.02 - 0.02 * u
    return E.make_camera(pos, yaw, pitch, 72)


def cam_house(i):
    t = (i / FPS - 15.9) / 2.86
    u = smooth(t)
    pos = (100 - 24 * u, 13.2, 120 - 26 * u)
    yaw = 3.10 - 0.18 * u
    pitch = 0.06 + 0.03 * u
    return E.make_camera(pos, yaw, pitch, 74)


def cam_room(i, kind='wide'):
    if kind == 'enter':
        t = (i / FPS - 18.77) / 1.46
        u = smooth(t)
        pos = (13.0, 4.8, 26.5)
        yaw = math.pi - 0.16
        pitch = -0.02
        return E.make_camera(pos, yaw, pitch, 76)
    t = (i / FPS - 20.23) / 5.9
    u = smooth(t)
    pos = (12 + 3 * u, 4.8, 25.5 - 1.5 * u)
    yaw = math.pi - 0.12 - 0.16 * u
    pitch = -0.02
    return E.make_camera(pos, yaw, pitch, 78)


def cam_map(i):
    t = (i / FPS - 26.1) / 7.37
    u = smooth(t)
    zoom = 1.0 + 0.16 * u
    return zoom, u


def cam_statue(i):
    t = (i / FPS - 33.47) / 4.56
    u = smooth(t)
    pos = (100 + 2 * u, 15.6 + 0.6 * u, 152 - 10 * u)
    yaw = math.pi + 0.02 * u
    pitch = 0.03 - 0.05 * u
    return E.make_camera(pos, yaw, pitch, 64)


def cam_game(i):
    t = i / FPS
    t0 = 38.03
    u = t - t0
    # running forward with mild bob and turning
    dist = 2.8 * u
    pos = (100.5 + 0.8 * math.sin(u * 0.3), ground_y('castle', 100, 200) + 1.72 + 0.04 * math.sin(u * 9.0),
           200.5 - dist)
    yaw = math.pi + 0.03 * math.sin(u * 0.5)
    pitch = 0.01 + 0.010 * math.sin(u * 9.0) - 0.01 * smooth(max(0, (u - 15) / 5))
    return E.make_camera(pos, yaw, pitch, 70)


# ------------------------------------------------------------------ gameplay HUD
CHAT_LINES = [
    (44.3, 46.0, "Eubo_Me and sharpness winning"),
    (44.5, 46.5, "JustAlys: GOOD LUCK"),
    (44.7, 48.0, "Conexion: HuGE"),
    (44.9, 50.0, "tentee_: \"ne\""),
    (45.1, 52.0, "Giuseppecraftno"),
    (45.3, 54.0, "huskss: golem in the pocket"),
    (45.7, 56.0, "GSharkGaner: Hooo"),
    (46.1, 58.0, "DrDukeYT: 30 kills Just from Me"),
]


def draw_hotbar(img, i):
    t = i / FPS
    bw, bh = 600, 72
    x0 = (W - bw) // 2; y0 = 876
    rect_alpha(img, x0 - 3, y0 - 3, x0 + bw + 3, y0 + bh + 3, (30, 30, 30), 0.55)
    for k in range(9):
        x = x0 + k * (bw // 9)
        cv2.rectangle(img, (x + 2, y0 + 2), (x + bw // 9 - 3, y0 + bh - 3), (140, 140, 140), 2)
    # selected slot
    x = x0
    cv2.rectangle(img, (x - 2, y0 - 4), (x + bw // 9 + 2, y0 + bh + 4), (245, 245, 245), 3)
    # diamond sword icon
    cx, cy = x + bw // 18, y0 + bh // 2
    pts = np.array([[cx - 16, cy + 18], [cx - 2, cy + 4], [cx + 16, cy - 16],
                    [cx + 10, cy - 22], [cx - 6, cy - 8], [cx - 20, cy + 8]], np.int32)
    cv2.fillPoly(img, [pts], (90, 200, 220))
    cv2.polylines(img, [pts], True, (40, 120, 160), 2)
    cv2.rectangle(img, (cx - 6, cy + 14), (cx + 6, cy + 26), (120, 90, 50), -1)
    # hearts
    for k in range(10):
        hx = x0 + k * 26 + 13; hy = y0 - 24
        cv2.circle(img, (hx - 6, hy), 7, (200, 40, 40), -1)
        cv2.circle(img, (hx + 6, hy), 7, (200, 40, 40), -1)
        cv2.fillPoly(img, [np.array([[hx - 12, hy + 1], [hx + 12, hy + 1], [hx, hy + 16]], np.int32)],
                     (200, 40, 40))
    # hunger
    for k in range(10):
        hx = x0 + bw - k * 26 - 13; hy = y0 - 24
        cv2.circle(img, (hx - 6, hy), 7, (150, 100, 40), -1)
        cv2.circle(img, (hx + 6, hy), 7, (150, 100, 40), -1)
        cv2.fillPoly(img, [np.array([[hx - 12, hy + 1], [hx + 12, hy + 1], [hx, hy + 16]], np.int32)],
                     (150, 100, 40))
    # xp bar
    rect_alpha(img, x0, y0 + bh + 2, x0 + int(bw * 0.62), y0 + bh + 8, (110, 220, 60), 0.85)
    rect_alpha(img, x0, y0 + bh + 2, x0 + bw, y0 + bh + 8, (20, 20, 20), 0.45)
    # crosshair
    ccx, ccy = W // 2, 470
    cv2.line(img, (ccx - 12, ccy), (ccx + 12, ccy), (235, 235, 235), 2)
    cv2.line(img, (ccx, ccy - 12), (ccx, ccy + 12), (235, 235, 235), 2)


def draw_game_overlays(img, i):
    t = i / FPS
    visible = [txt for (st, en, txt) in CHAT_LINES if st <= t < en]
    if t >= 49.4:
        visible = visible[-4:]
    n = len(visible[-9:])
    base_y = 620
    if n:
        line_h = 21
        rect_alpha(img, 0, base_y - 6, 556, base_y + (n + 3) * line_h + 14, (16, 16, 20), 0.62)
        for k, txt in enumerate(visible[-9:]):
            col = (235, 235, 235)
            mc_text(img, txt, 8, base_y + k * line_h, scale=2, color=col)
    if t >= 49.4:
        y = base_y + n * 21
        mc_text(img, "The 3rd Annual Hunger Games have", 130, y + 10, scale=2, color=(255, 255, 80))
        mc_text(img, "officially begun!", 15, y + 31, scale=2, color=(255, 255, 80))
        mc_text(img, "PvP will be enabled in 60 seconds", 125, y + 52, scale=2, color=(255, 80, 80))
    if 44.3 <= t < 48.8:
        mc_text(img, "10 Seconds - Until the Hunger Games begin!", 105, 838, scale=2,
                color=(255, 255, 255))
    if 46.4 <= t < 57.6:
        mc_text(img, "3", 131, 838, scale=8, color=(230, 40, 40))
    if 41.6 <= t < 44.4:
        if t < 42.3:
            a = (t - 41.6) / 0.7
        elif t > 43.9:
            a = (44.4 - t) / 0.5
        else:
            a = 1.0
        a = max(0.0, min(1.0, a))
        rect_alpha(img, 372, 462, 1196, 552, (170, 170, 170), 0.9 * a)
        cv2.rectangle(img, (372, 462), (1196, 552), (85, 85, 85), 5)
        mc_text(img, "Difficulty:", 470, 492, scale=6, color=(255, 255, 255), alpha=a)
        mc_text(img, "Easy", 830, 492, scale=6, color=(70, 200, 60), alpha=a)
    if 51.0 <= t < 53.0:
        mc_text(img, "10", 720, 330, scale=10, color=(250, 235, 60))
    if 38.3 <= t < 39.2:
        mc_text(img, "CUIRXUT", 937, 290, scale=2, color=(255, 255, 255))
    if 39.2 <= t < 40.5:
        mc_text(img, "conexion", 907, 355, scale=2, color=(255, 255, 255))
    if 41.0 <= t < 42.5:
        mc_text(img, "conexion", 1099, 125, scale=2, color=(255, 255, 255))
    if 50.8 <= t < 53.0:
        mc_text(img, "chazaao", 1348, 410, scale=2, color=(255, 255, 255))


def draw_held_sword(img, i):
    """First person diamond sword in the lower-right corner."""
    t = i / FPS
    bob = math.sin(t * 9.0) * 6
    cx, cy = 1470, 940 + bob
    pts = np.array([[cx - 130, cy + 120], [cx - 40, cy + 40], [cx + 60, cy - 120],
                    [cx + 150, cy - 60], [cx + 40, cy + 110], [cx - 60, cy + 180]], np.int32)
    cv2.fillPoly(img, [pts], (70, 190, 215))
    cv2.polylines(img, [pts], True, (30, 110, 150), 6)
    inner = (pts * 0.82 + np.array([cx, cy]) * 0.18).astype(np.int32)
    cv2.fillPoly(img, [inner], (110, 220, 240))
    # handle
    hpts = np.array([[cx - 150, cy + 150], [cx - 110, cy + 190], [cx - 60, cy + 140],
                     [cx - 100, cy + 100]], np.int32)
    cv2.fillPoly(img, [hpts], (110, 80, 45))
    cv2.polylines(img, [hpts], True, (70, 50, 28), 5)


def draw_map_shot(img, i):
    scene = SCENES['mapimg']
    zoom, u = cam_map(i)
    # map panel filling most of the frame
    pw, ph = int(1780 * zoom), int(1000 * zoom)
    cx, cy = W // 2, (H - ph) // 2 + 8
    x0, y0 = cx - pw // 2, cy - ph // 2
    # wooden frame
    cv2.rectangle(img, (x0 - 26, y0 - 26), (x0 + pw + 26, y0 + ph + 26), (120, 88, 54), -1)
    cv2.rectangle(img, (x0 - 14, y0 - 14), (x0 + pw + 14, y0 + ph + 14), (150, 112, 68), -1)
    ox = int((u * 40) % 90)
    crop = cv2.resize(scene, (1000, 1000), interpolation=cv2.INTER_AREA)
    crop = crop[ox % 60: ox % 60 + 940, 30:970]
    m = cv2.resize(crop, (pw, ph), interpolation=cv2.INTER_LINEAR)
    x0 = max(0, x0); y0 = max(0, y0)
    ph = min(ph, H - y0); pw = min(pw, W - x0)
    m = m[:ph, :pw]
    img[y0:y0 + ph, x0:x0 + pw] = m
    # labels
    labels = [("Castle", 0.70, 0.26), ("Home", 0.13, 0.33),
              ("Cornucopia", 0.40, 0.50), ("Tower", 0.37, 0.74)]
    for (txt, fx, fy) in labels:
        mc_text(img, txt, int(x0 + pw * fx), int(y0 + ph * fy), scale=3, color=(255, 255, 255))


def draw_chest_gui(img, i):
    rect_alpha(img, 0, 0, W, H, (8, 8, 10), 0.55)
    left, top = 696, 274
    x1, y1 = 1222, 793
    cv2.rectangle(img, (left, top), (x1, y1), (198, 198, 198), -1)
    cv2.rectangle(img, (left, top), (x1, y1), (255, 255, 255), 3)
    def slot(c, r, sy):
        x = 717 + c * 54; y = sy + r * 54
        cv2.rectangle(img, (x, y), (x + 48, y + 48), (138, 138, 138), -1)
        cv2.line(img, (x, y), (x + 48, y), (85, 85, 85), 3)
        cv2.line(img, (x, y), (x, y + 48), (85, 85, 85), 3)
        cv2.rectangle(img, (x + 4, y + 4), (x + 18, y + 18), (110, 110, 110), -1)
    for r in range(3):
        for c in range(9):
            slot(c, r, 325)
    for r in range(3):
        for c in range(9):
            slot(c, r, 539)
    for c in range(9):
        slot(c, 0, 724)
    mc_text(img, "Chest", 714, 283, scale=3, color=(60, 60, 60), shadow=False)
    mc_text(img, "Inventory", 715, 501, scale=3, color=(60, 60, 60), shadow=False)
    # item icons
    cv2.rectangle(img, (717 + 27 - 12, 325 + 27 - 12), (717 + 27 + 12, 325 + 27 + 12),
                  (225, 225, 225), -1)
    cv2.rectangle(img, (717 + 3 * 54 + 15, 325 + 54 + 15), (717 + 3 * 54 + 39, 325 + 54 + 39),
                  (205, 205, 205), -1)
    for c in range(9):
        cv2.rectangle(img, (717 + c * 54 + 14, 539 + 108 + 14),
                      (717 + c * 54 + 40, 539 + 108 + 40), (95, 95, 100), -1)
    # sweet berries
    bx, by = 717 + 8 * 54 + 27, 724 + 27
    cv2.circle(img, (bx, by), 14, (40, 40, 180), -1)
    cv2.circle(img, (bx - 9, by + 5), 9, (50, 50, 200), -1)
    cv2.circle(img, (bx + 9, by + 7), 9, (30, 30, 160), -1)
    cv2.ellipse(img, (bx, by - 14), (11, 5), 0, 0, 360, (60, 160, 60), -1)
    t = i / FPS
    if t >= 59.9:
        x, y = 1116, 408
        rect_alpha(img, x - 6, y - 6, x + 230, y + 92, (16, 0, 16), 0.92)
        cv2.rectangle(img, (x - 6, y - 6), (x + 230, y + 92), (60, 0, 120), 2)
        mc_text(img, "Iron Leggings", x, y, scale=2, color=(255, 255, 255))
        mc_text(img, "When on Legs:", x, y + 26, scale=2, color=(170, 170, 170))
        mc_text(img, "+5 Armor", x, y + 48, scale=2, color=(80, 80, 255))
    elif t >= 59.0:
        x, y = 903, 381
        rect_alpha(img, x - 6, y - 6, x + 150, y + 32, (16, 0, 16), 0.92)
        cv2.rectangle(img, (x - 6, y - 6), (x + 150, y + 32), (60, 0, 120), 2)
        mc_text(img, "Sweet Berries", x, y, scale=2, color=(255, 255, 255))
    mc_text(img, "InProper", 1362, 331, scale=3, color=(255, 255, 255))


# ------------------------------------------------------------------ frame render
REF_MEANS = None
REF_STDS = None


def load_ref_stats():
    global REF_MEANS, REF_STDS
    if REF_MEANS is not None:
        return REF_MEANS, REF_STDS
    files = sorted(glob.glob('all/f*.png'))
    means = []; stds = []
    for f in files:
        im = cv2.imread(f)[:, :, ::-1].astype(np.float32)
        means.append(im.mean((0, 1))); stds.append(im.std((0, 1)))
    means = np.array(means); stds = np.array(stds)
    ker = np.ones(31) / 31
    for c in range(3):
        means[:, c] = np.convolve(np.pad(means[:, c], 15, mode='edge'), ker, mode='valid')
        stds[:, c] = np.convolve(np.pad(stds[:, c], 15, mode='edge'), ker, mode='valid')
    REF_MEANS, REF_STDS = means, stds
    return means, stds


def render_3d(scene_name, cam, i, focus=26.0, dof=0.9, cloud=1.0, exposure=1.0):
    sc = SCENES[scene_name]
    img, depth = sc.w.render(cam, RW, RH, maxdist=260, sky_top=(104, 164, 230),
                             sky_bot=(186, 214, 240), fog=0.0060, cloud=cloud,
                             exposure=exposure * 1.10)
    E.draw_players(img, depth, cam, sc.chars, RW, RH, light=1.0)
    if img.shape[0] != H:
        depth = cv2.resize(depth, (W, H), interpolation=cv2.INTER_NEAREST)
        img = cv2.resize(img, (W, H), interpolation=cv2.INTER_LANCZOS4)
    img = np.clip(img, 0, 255).astype(np.uint8)
    img = E.apply_bloom(img, thresh=205, sigma=14, amount=0.22)
    half = cv2.resize(img, (W // 2, H // 2), interpolation=cv2.INTER_AREA)
    dhalf = cv2.resize(depth, (W // 2, H // 2), interpolation=cv2.INTER_NEAREST)
    dhalf = E.apply_dof(half, dhalf, focus, dof, max_sigma=3.2, near_amount=0.18)
    img = cv2.addWeighted(img, 0.55, cv2.resize(dhalf, (W, H), interpolation=cv2.INTER_LINEAR), 0.45, 0)
    return img


def render_frame(i):
    t = i / FPS
    if i < 351:
        img = render_3d('plaza', cam_plaza(i), i, focus=11.0, dof=0.85)
    elif i < 477:
        img = render_3d('forest', cam_forest(i), i, focus=12.0, dof=0.85)
    elif i < 563:
        img = render_3d('house', cam_house(i), i, focus=16.0, dof=0.8)
    elif i < 607:
        img = render_3d('room', cam_room(i, 'enter'), i, focus=12.0, dof=0.9)
    elif i < 783:
        img = render_3d('room', cam_room(i, 'wide'), i, focus=12.0, dof=0.9)
    elif i < 1004:
        img = render_3d('room', cam_room(782, 'wide'), i, focus=9.0, dof=1.6)
        draw_map_shot(img, i)
    elif i < 1141:
        img = render_3d('castle', cam_statue(i), i, focus=16.0, dof=0.8)
    elif i < 1770:
        img = render_3d('castle', cam_game(i), i, focus=18.0, dof=0.45)
        draw_hotbar(img, i)
        draw_game_overlays(img, i)
        draw_held_sword(img, i)
    else:
        img = render_3d('castle', cam_game(1769), i, focus=14.0, dof=1.8)
        draw_hotbar(img, 1769)
        draw_chest_gui(img, i)
    means, stds = load_ref_stats()
    img = E.apply_grade(img, i, means, stds, 0.22)
    draw_captions(img, i)
    secs = int(round(t)) + 2
    draw_youtube_ui(img, i, f"0:{secs:02d}/2:36:10")
    return img


def main():
    scenes()
    args = sys.argv[1:]
    if '--frames' in args:
        idxs = [int(x) for x in args[args.index('--frames') + 1].split(',')]
        os.makedirs('out2/frames', exist_ok=True)
        for i in idxs:
            img = render_frame(i)
            cv2.imwrite(f'out2/frames/f{i:04d}.png', cv2.cvtColor(img, cv2.COLOR_RGB2BGR))
            print('frame', i, flush=True)
        return
    # full render to mp4
    import imageio_ffmpeg
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    out = args[args.index('--out') + 1] if '--out' in args else 'benchmark_reconstructed.mp4'
    start = int(args[args.index('--start') + 1]) if '--start' in args else 0
    end = int(args[args.index('--end') + 1]) if '--end' in args else NFRAMES
    cmd = [ff, '-y', '-f', 'rawvideo', '-vcodec', 'rawvideo', '-s', f'{W}x{H}',
           '-pix_fmt', 'rgb24', '-r', str(FPS), '-i', '-',
           '-an', '-c:v', 'libx264', '-preset', 'medium', '-crf', '17',
           '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL)
    for i in range(start, end):
        img = render_frame(i)
        proc.stdin.write(img.astype(np.uint8).tobytes())
        if i % 60 == 0:
            print('rendered', i, flush=True)
    proc.stdin.close()
    proc.wait()
    print('wrote', out)


if __name__ == '__main__':
    main()

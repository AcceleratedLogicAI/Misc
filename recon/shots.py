"""Shot list: worlds, camera choreography, entities and overlays per shot."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import world as W
import render as R
import overlay as OV


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def smoothstep(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def ease_io(t):
    t = min(1.0, max(0.0, t))
    return 0.5 - 0.5 * math.cos(math.pi * t)


def lerp(a, b, t):
    return a + (b - a) * t


# ---------------------------------------------------------------------------
# worlds
# ---------------------------------------------------------------------------
_CACHE = {}


def village():
    """Street set: paved street with two rows of houses, castle wall + gate."""
    if 'village' in _CACHE:
        return _CACHE['village']
    w = W.World(200, 80, 200)
    w.terrain(seed=11, base=27, amp=1, water_level=0, hilly=False)
    w.flatten(115, 130, 70, 27)
    # street (narrow paved centre with grass verges)
    for x in range(104, 128):
        for z in range(84, 176):
            w.set(x, 26, z, 'stonebrick')
    for x in list(range(98, 104)) + list(range(128, 134)):
        for z in range(84, 176):
            w.set(x, 26, z, 'grass')
    # houses: west row faces +x, east row faces -x
    w.house(84, 96, 13, 12, 27, wall='oak_planks', wall2='stonebrick', roof='spruce_planks')
    w.house(84, 116, 13, 14, 27, wall='spruce_planks', wall2='stonebrick', roof='dark_planks', floors=1)
    w.house(84, 138, 13, 12, 27, wall='oak_planks', wall2='stonebrick', roof='spruce_planks')
    w.house(84, 156, 13, 13, 27, wall='spruce_planks', wall2='stonebrick', roof='dark_planks')
    w.house(135, 100, 13, 13, 27, wall='spruce_planks', wall2='stonebrick', roof='dark_planks', floors=1)
    w.house(135, 120, 13, 12, 27, wall='oak_planks', wall2='stonebrick', roof='spruce_planks')
    w.house(135, 140, 13, 12, 27, wall='spruce_planks', wall2='stonebrick', roof='dark_planks')
    w.house(135, 158, 13, 12, 27, wall='oak_planks', wall2='stonebrick', roof='spruce_planks')
    # castle wall across the street end with a gatehouse
    w.wall(60, 84, 170, 84, 27, h=9, block='stonebrick', thick=2)
    w.tower(66, 82, 5, 27, 20)
    w.tower(164, 82, 5, 27, 20)
    for (tx, tz, th) in [(88, 80, 26), (140, 80, 24), (115, 78, 30)]:
        w.tower(tx, tz, 3, 27, th)
    # gatehouse: tall arch opening framed by towers
    for x in range(108, 124):
        for y in range(27, 38):
            w.set(x, y, 84, 0); w.set(x, y, 85, 0)
    for x in range(106, 126):
        for y in range(38, 40):
            w.set(x, y, 84, 0); w.set(x, y, 85, 0)
    for x in range(106, 126):
        for y in range(37, 44):
            w.set(x, y, 83, 'stonebrick'); w.set(x, y, 84, 'stonebrick'); w.set(x, y, 85, 'stonebrick')
    for y in range(27, 44):
        for z in range(83, 87):
            w.set(107, y, z, 'stonebrick'); w.set(108, y, z, 'stonebrick')
            w.set(123, y, z, 'stonebrick'); w.set(124, y, z, 'stonebrick')
    for x in range(106, 126):
        for z in range(83, 87):
            w.set(x, 44, z, 'dark_planks')
    for (tx, tz) in [(104, 82), (127, 82)]:
        w.tower(tx, tz, 3, 27, 22)
    # hedges + street lamps
    for z in range(90, 176, 2):
        if (z // 2) % 3 == 0:
            w.set(96, 28, z, 'oak_leaves'); w.set(96, 29, z, 'oak_leaves')
            w.set(134, 28, z, 'oak_leaves'); w.set(134, 29, z, 'oak_leaves')
    for (lx, lz) in [(96, 108), (134, 108), (96, 152), (134, 152)]:
        for y in range(28, 32):
            w.set(lx, y, lz, 'oak_log')
        w.set(lx, 32, lz, 'glowstone')
    # background castle mass + trees behind the wall
    rng = np.random.default_rng(5)
    for i in range(26):
        x = int(rng.integers(64, 168)); z = int(rng.integers(40, 76))
        w.tree(x, z, 'spruce', int(rng.integers(10, 16)), 2)
    for i in range(14):
        x = int(rng.integers(60, 172)); z = int(rng.integers(178, 196))
        w.tree(x, z, 'oak', int(rng.integers(6, 9)), 3)
    w.house(104, 60, 18, 16, 27, wall='stonebrick', wall2='stonebrick', roof='dark_planks',
            floors=2, log='spruce_log')
    # grass field to the south with a low wall (gameplay shots)
    for x in range(70, 180):
        for z in range(152, 199):
            w.set(x, 26, z, 'grass')
            for yy in range(28, 34):
                w.set(x, yy, z, 0)
    w.wall(70, 152, 180, 152, 27, h=3, block='stonebrick', thick=1)
    for (lx, lz) in [(80, 156), (150, 156)]:
        for y in range(27, 33):
            w.set(lx, y, lz, 'stonebrick')
    for i in range(10):
        x = int(rng.integers(72, 178)); z = int(rng.integers(160, 196))
        w.tree(x, z, 'oak', int(rng.integers(6, 9)), 2)
    # small dirt path in the field
    for z in range(152, 200):
        for x in range(112, 120):
            w.set(x, 26, z, 'path')
    sc = W.build_env(w, sun_dir=(0.38, 0.74, 0.42), cloud_cover=0.5, fog_density=0.0035,
                     bloom=0.3, vignette=0.16, exposure=1.05)
    _CACHE['village'] = (w, sc)
    return w, sc


def forest():
    if 'forest' in _CACHE:
        return _CACHE['forest']
    w = W.World(180, 90, 180)
    w.terrain(seed=23, base=24, amp=4, water_level=0, hilly=True)
    w.flatten(90, 100, 40, 25)
    rng = np.random.default_rng(9)
    for i in range(70):
        x = int(rng.integers(6, 174)); z = int(rng.integers(6, 174))
        if abs(x - 90) < 16 and abs(z - 100) < 16:
            continue
        kind = 'spruce'
        w.tree(x, z, kind, int(rng.integers(10, 18)), 2)
    # a few giant trunks for the jungle look
    for (tx, tz, hh) in [(70, 112, 26), (112, 88, 30), (96, 122, 24)]:
        for y in range(25, 25 + hh):
            for dx in range(-2, 3):
                for dz in range(-2, 3):
                    if dx * dx + dz * dz <= 5:
                        w.set(tx + dx, y, tz + dz, 'spruce_log')
    w.tall_grass(density=0.06, seed=3)
    sc = W.build_env(w, sun_dir=(0.3, 0.78, 0.55), fog_density=0.0075,
                     bloom=0.35, vignette=0.2, exposure=1.0, seed=3)
    _CACHE['forest'] = (w, sc)
    return w, sc


def hall():
    """Torch-lit stone/wood interior hall (shot 6)."""
    if 'hall' in _CACHE:
        return _CACHE['hall']
    w = W.World(70, 50, 70)
    w.terrain(seed=31, base=12, amp=1, water_level=0)
    w.flatten(35, 35, 30, 12)
    w.pave(12, 12, 58, 58, 12, 'stonebrick')
    # walls
    for x in range(12, 59):
        for y in range(13, 26):
            if x in (12, 58):
                w.set(x, y, 12, 'stonebrick'); w.set(x, y, 58, 'stonebrick')
    for z in range(12, 59):
        for y in range(13, 26):
            w.set(12, y, z, 'stonebrick'); w.set(58, y, z, 'stonebrick')
    # ceiling
    w.box(12, 26, 12, 58, 26, 58, 'dark_planks')
    # wooden beam arches
    for z in range(16, 56, 6):
        for x in range(14, 57):
            w.set(x, 25, z, 'spruce_log')
        for y in range(13, 25):
            w.set(14, y, z, 'spruce_log')
            w.set(56, y, z, 'spruce_log')
    # big arch opening at the far end
    for y in range(13, 26):
        for x in range(26, 44):
            if abs(x - 35) < 8 and y > 16:
                w.set(x, y, 57, 0)
    # torches (glowstone) on the walls and pillars
    for tz in (16, 24, 32, 40, 48, 54):
        w.set(15, 20, tz, 'glowstone')
        w.set(55, 20, tz, 'glowstone')
    for (tx, tz) in [(24, 46), (46, 46), (24, 34), (46, 34), (35, 44), (35, 26)]:
        w.set(tx, 21, tz, 'glowstone')
    # banners / props
    for (bx, bz) in [(18, 30), (18, 40), (52, 30), (52, 40)]:
        for y in range(14, 20):
            w.set(bx, y, bz, 'wool_blue')
    # crates / chests
    for (cx, cz) in [(40, 30), (24, 36), (44, 44)]:
        w.box(cx, 13, cz, cx + 1, 13, cz + 1, 'oak_planks')
        w.set(cx, 14, cz, 'hay')
    sc = W.build_env(w, sun_dir=(0.1, 0.9, 0.4), sun_color=(0.8, 0.78, 0.7),
                     fog_density=0.012, fog_color=(0.20, 0.15, 0.11),
                     sky_top=(0.10, 0.12, 0.16), sky_horizon=(0.26, 0.21, 0.16),
                     exposure=1.35, bloom=0.55, vignette=0.28, seed=13,
                     cloud_cover=0.0)
    _CACHE['hall'] = (w, sc)
    return w, sc


def cave():
    if 'cave' in _CACHE:
        return _CACHE['cave']
    w = W.World(60, 40, 60)
    rng = np.random.default_rng(17)
    w.blocks[:, :, :] = 0
    # solid rock with a carved tunnel
    w.box(0, 0, 0, 59, 0, 59, 'stone')
    w.box(0, 30, 0, 59, 30, 59, 'stone')
    for x in range(2, 58):
        for z in range(2, 58):
            for y in range(1, 30):
                w.set(x, y, z, 'stone')
    for x in range(6, 54):
        for z in range(8, 52):
            for y in range(10, 16):
                w.set(x, y, z, 0)
    # floor
    for x in range(4, 56):
        for z in range(6, 54):
            w.set(x, 9, z, 'mossy' if (x + z) % 5 else 'stone')
    for (tx, tz) in [(14, 20), (14, 40), (46, 22), (46, 40), (30, 30), (24, 44), (40, 16)]:
        w.set(tx, 14, tz, 'glowstone')
    sc = W.build_env(w, sun_dir=(0, 0.9, 0), sun_color=(0.6, 0.6, 0.65),
                     fog_density=0.035, fog_color=(0.09, 0.09, 0.10),
                     sky_top=(0.04, 0.05, 0.07), sky_horizon=(0.06, 0.07, 0.09),
                     exposure=1.5, bloom=0.5, vignette=0.45, seed=21, cloud_cover=0.0)
    _CACHE['cave'] = (w, sc)
    return w, sc


# ---------------------------------------------------------------------------
# top-down map render (shot 8)
# ---------------------------------------------------------------------------
def map_image():
    if 'map' in _CACHE:
        return _CACHE['map']
    w, sc = village()
    n = 180
    img = np.zeros((n, n, 3), np.float32)
    colmax = sc.colmax
    for i in range(n):
        for j in range(n):
            x = min(10 + i, 199); z = min(10 + j, 199)
            y = int(colmax[x, z])
            b = int(w.blocks[x, max(0, y - 1), z])
            name = W.BLOCK_SPECS[b][0]
            if y <= 1:
                c = (60, 110, 210)
            elif name in ('oak_leaves', 'azalea'):
                c = (46, 88, 44)
            elif name == 'spruce_leaves':
                c = (34, 66, 40)
            elif name in ('oak_log', 'spruce_log'):
                c = (66, 52, 34)
            elif name in ('stonebrick', 'cobble', 'stone', 'mossy'):
                c = (120, 120, 120)
            elif name in ('oak_planks', 'spruce_planks', 'dark_planks'):
                c = (140, 108, 66)
            elif name == 'path':
                c = (150, 122, 74)
            elif name == 'sand':
                c = (216, 204, 158)
            else:
                c = (104, 152, 72)
            img[j, i] = c
    # snow patches on high ground
    rng = np.random.default_rng(4)
    snow = np.zeros((n, n), np.float32)
    from world import value_noise
    sm = value_noise((n, n), 6, 91)
    sm2 = value_noise((n, n), 14, 77)
    mask = (sm * 0.7 + sm2 * 0.3) > 0.62
    img[mask] = img[mask] * 0.25 + np.array([236, 240, 245]) * 0.75
    img = np.clip(img, 0, 255)
    im = Image.fromarray(img.astype(np.uint8)).resize((1600, 1600), Image.NEAREST)
    _CACHE['map'] = im
    return im


def map_frame(frame, f0, f1):
    """Composite the map onto a wooden wall, with reveal + slow zoom."""
    t = (frame - f0) / max(1, (f1 - f0))
    zoom = lerp(1.06, 0.94, smoothstep(t))
    base = np.zeros((1080, 1920, 3), np.float32)
    # wooden wall background: big planks
    rng = np.random.default_rng(2)
    for by in range(0, 1080, 96):
        tone = 0.85 + 0.15 * rng.random()
        base[by:by + 96] = np.array([150, 108, 62]) * tone
        base[by:by + 3] = np.array([104, 72, 40])
    base += rng.normal(0, 6, base.shape)
    base *= 0.85
    im = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))
    # frame border (light wood) + map content
    layer = Image.new('RGBA', (1920, 1080), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    msize = int(1290 * zoom)
    x0 = (1920 - msize) // 2
    y0 = (1080 - msize) // 2 + 10
    d.rectangle([x0 - 26, y0 - 26, x0 + msize + 26, y0 + msize + 26], fill=(206, 184, 140, 255))
    d.rectangle([x0 - 22, y0 - 22, x0 + msize + 22, y0 + msize + 22], fill=(150, 126, 88, 255))
    mp = map_image().resize((msize, msize), Image.LANCZOS)
    layer.paste(mp, (x0, y0))
    # labels
    f = ImageFont.truetype(OV.FONT_BOLD, int(30 * zoom) + 6)
    for (lx, ly, label) in [(0.34, 0.30, 'Home'), (0.52, 0.62, 'Tower')]:
        tx = x0 + int(msize * lx); ty = y0 + int(msize * ly)
        bb = d.textbbox((0, 0), label, font=f)
        tw = bb[2] - bb[0]; th = bb[3] - bb[1]
        d.rectangle([tx - 6, ty - th - 10, tx + tw + 6, ty + 6], fill=(0, 0, 0, 235))
        d.text((tx, ty - th - 8), label, font=f, fill=(255, 255, 255, 255))
        d.rectangle([tx + 4, ty + 8, tx + 8, ty + 22], fill=(230, 230, 230, 255))
    out = Image.alpha_composite(im.convert('RGBA'), layer)
    arr = np.array(out.convert('RGB')).astype(np.float32)
    # reveal wipe during the first ~70 frames
    if frame - f0 < 66:
        p = (frame - f0) / 66.0
        hh = int(1080 * smoothstep(p))
        arr[hh:] = arr[hh:] * 0.0 + 40
    return arr


# ---------------------------------------------------------------------------
# character staging helpers
# ---------------------------------------------------------------------------
def chars(spec, t):
    """spec: list of (name, (x,z), yaw, optional motion) -> Entity list."""
    ents = []
    for item in spec:
        name, pos, yaw = item[0], item[1], item[2]
        walk = item[3] if len(item) > 3 else 0.0
        x, z = pos
        sw = math.sin(t * 6.0) * walk
        ents.append(W.make_character(name, (x, 27.0, z), yaw, 1.0, 'stand', sw, -sw * 0.7))
    return ents


# ---------------------------------------------------------------------------
# shots
# ---------------------------------------------------------------------------
FRAME_COUNT = 1807


class Shot:
    def __init__(self, name, f0, f1, fn):
        self.name = name
        self.f0 = f0
        self.f1 = f1
        self.fn = fn

    def frame(self, f):
        return self.fn(f)


def _village_intro(f):
    w, sc = village()
    t = (f - 0) / 351.0
    e = ease_io(t)
    pos = (lerp(123.0, 122.0, e), lerp(28.60, 28.57, e), lerp(146.0, 143.5, e))
    tgt = (lerp(118.0, 118.5, e), lerp(28.32, 28.35, e), lerp(139.0, 138.0, e))
    cam = R.Camera(pos, tgt, 58)
    ents = [
        W.make_character('shadow', (116.5 + 0.25 * t, 27.0, 140.5), 0.35, 1.0, 'stand', 0.22 * math.sin(f * 0.11), 0.12),
        W.make_character('checker', (120.0 + 0.3 * t, 27.0, 138.6), -0.25, 1.0, 'stand', -0.22 * math.sin(f * 0.10), 0.12),
        W.make_character('wizard', (123.4, 27.0, 136.2), 2.5, 1.0),
        W.make_character('robot', (113.2, 27.0, 135.0), 1.1, 1.0),
        W.make_character('knight', (126.2, 27.0, 133.5), -1.9, 1.0),
    ]
    return sc, cam, ents, {}


def _forest(f):
    w, sc = forest()
    t = (f - 351) / 126.0
    e = ease_io(t)
    pos = (lerp(92.0, 94.0, e), lerp(26.7, 26.6, e), lerp(112.0, 116.0, e))
    tgt = (lerp(89.0, 88.0, e), lerp(27.30, 27.10, e), lerp(101.0, 99.0, e))
    cam = R.Camera(pos, tgt, 62)
    ents = [W.make_character('wizard', (89.5, 25.0, 102.0), 0.2, 1.0)]
    return sc, cam, ents, {}


def _house_exit(f):
    w, sc = village()
    t = (f - 477) / 86.0
    e = ease_io(t)
    pos = (lerp(116.5, 116.0, e), lerp(28.62, 28.60, e), lerp(134.0, 131.0, e))
    tgt = (lerp(112.0, 111.0, e), lerp(28.52, 28.50, e), lerp(108.0, 106.0, e))
    cam = R.Camera(pos, tgt, 62)
    ents = [W.make_character('checker', (105.0, 27.0, 122.5), 1.3, 1.0, 'stand', 0.3, 0.2),
            W.make_character('shadow', (108.0, 27.0, 119.5), 2.0, 1.0)]
    return sc, cam, ents, {}


def _house_wide(f):
    w, sc = village()
    t = (f - 563) / 44.0
    e = ease_io(t)
    pos = (lerp(118.0, 117.0, e), lerp(28.85, 28.80, e), lerp(146.0, 142.0, e))
    tgt = (lerp(104.0, 103.0, e), lerp(29.10, 29.05, e), lerp(136.0, 134.0, e))
    cam = R.Camera(pos, tgt, 60)
    ents = [W.make_character('gold', (107.0, 27.0, 140.0), 0.6, 1.0),
            W.make_character('blueknight', (112.0, 27.0, 138.0), -0.6, 1.0),
            W.make_character('checker', (115.0, 27.0, 141.0), 1.4, 1.0)]
    return sc, cam, ents, {}


def _gate(f):
    w, sc = village()
    t = (f - 607) / 65.0
    e = ease_io(t)
    pos = (lerp(116.0, 115.0, e), lerp(28.62, 28.60, e), lerp(114.0, 110.0, e))
    tgt = (lerp(116.0, 115.5, e), lerp(31.60, 31.40, e), lerp(86.0, 85.0, e))
    cam = R.Camera(pos, tgt, 66)
    ents = [W.make_character('king', (113.0, 27.0, 93.0), 0.5, 1.0),
            W.make_character('wizard', (118.0, 27.0, 91.0), -1.2, 1.0, 'stand', 0.2, 0.3)]
    return sc, cam, ents, {}


def _hall(f):
    w, sc = hall()
    t = (f - 672) / 82.0
    e = ease_io(t)
    pos = (lerp(41.0, 39.5, e), lerp(14.75, 14.70, e), lerp(42.0, 39.0, e))
    tgt = (lerp(34.0, 33.0, e), lerp(14.35, 14.30, e), lerp(30.0, 29.0, e))
    cam = R.Camera(pos, tgt, 62)
    ents = [W.make_character('wizard', (33.0, 13.0, 31.0), 2.6, 1.0),
            W.make_character('king', (29.0, 13.0, 28.0), 1.1, 1.0)]
    return sc, cam, ents, {}


def _wall_pan(f):
    w, sc = hall()
    t = (f - 754) / 43.0
    e = ease_io(t)
    pos = (lerp(20.0, 26.0, e), lerp(15.4, 15.2, e), lerp(30.0, 34.0, e))
    tgt = (lerp(13.5, 20.0, e), lerp(15.6, 15.4, e), lerp(26.0, 31.0, e))
    cam = R.Camera(pos, tgt, 58)
    return sc, cam, [], {}


def _castle_pan(f):
    w, sc = village()
    t = (f - 1004) / 131.0
    e = ease_io(t)
    pos = (lerp(118.0, 116.0, e), lerp(40.0, 39.0, e), lerp(192.0, 186.0, e))
    tgt = (lerp(114.0, 114.0, e), lerp(31.0, 31.5, e), lerp(96.0, 96.0, e))
    cam = R.Camera(pos, tgt, 46)
    ents = [W.make_character('blueknight', (110.0, 27.0, 168.0), 0.4, 1.0),
            W.make_character('gold', (124.0, 27.0, 165.0), -0.8, 1.0),
            W.make_character('checker', (117.0, 27.0, 172.0), 2.0, 1.0)]
    return sc, cam, ents, {}


def _gameplay_field(f):
    """Gameplay: standing in a field looking at a stone wall + village."""
    w, sc = village()
    t = (f - 1135) / 212.0
    e = ease_io(t)
    pos = (lerp(116.0, 115.2, e), 28.62, lerp(186.0, 178.0, e))
    tgt = (lerp(115.0, 116.5, e), 28.35 + 0.012 * math.sin(f * 0.23), lerp(150.0, 148.0, e))
    cam = R.Camera(pos, tgt, 70)
    return sc, cam, [], {}


def _gameplay_arch(f):
    w, sc = village()
    t = (f - 1558) / 139.0
    e = ease_io(t)
    pos = (lerp(116.0, 117.0, e), 28.62, lerp(176.0, 166.0, e))
    tgt = (lerp(115.0, 114.0, e), 28.4, lerp(150.0, 140.0, e))
    cam = R.Camera(pos, tgt, 70)
    return sc, cam, [], {}


def _gameplay_dark(f):
    w, sc = cave()
    t = (f - 1697) / 110.0
    e = ease_io(t)
    pos = (lerp(24, 27, e), 10.62, lerp(24, 30, e))
    tgt = (lerp(34, 36, e), 10.4, lerp(34, 36, e))
    cam = R.Camera(pos, tgt, 70)
    return sc, cam, [], {}


SHOTS = [
    Shot('intro', 0, 350, _village_intro),
    Shot('forest', 351, 476, _forest),
    Shot('house_exit', 477, 562, _house_exit),
    Shot('house_wide', 563, 606, _house_wide),
    Shot('gate', 607, 671, _gate),
    Shot('hall', 672, 753, _hall),
    Shot('wall_pan', 754, 796, _wall_pan),
    Shot('map', 797, 1003, None),
    Shot('castle', 1004, 1134, _castle_pan),
    Shot('gp_field', 1135, 1346, _gameplay_field),
    Shot('gp_field2', 1347, 1557, _gameplay_field),
    Shot('gp_arch', 1558, 1696, _gameplay_arch),
    Shot('gp_dark', 1697, 1806, _gameplay_dark),
]


def shot_for(frame):
    for s in SHOTS:
        if s.f0 <= frame <= s.f1:
            return s
    return SHOTS[-1]


# ---------------------------------------------------------------------------
# captions
# ---------------------------------------------------------------------------
CINEMATIC_CAPTIONS = [
    (0, ["For years, people have joined Minecraft", "servers claiming to be the deadliest"]),
    (63, ["players. But what would happen if 100 of"]),
    (212, ["were all invited to the same server with", "the goal to be the last player standing?"]),
    (363, ["Where to survive, they'll have to create", "some of the best traps ever seen in"]),
    (453, ["Minecraft, build secure bases with their", "trustworthy teammates, and race to craft"]),
    (619, ["legendary weapons to help prove", "themselves as the best players in the"]),
    (672, ["world. Well, today I dropped 100 players", "into this map for the deadliest"]),
    (857, ["Minecraft Hunger Games of all time. This", "was by far my hardest challenge yet and"]),
    (1013, ["turned out to be one of the craziest", "stories I have ever been a part of. But"]),
    (1135, ["it will be the last one standing in my", "third annual Hunger Games? Well, with"]),
    (1329, ["only one life, 3 years of preparation", "was about to be put to the test."]),
]
GAMEPLAY_CAPTIONS = [
    (1440, [">> Wait, wait. I'm ruining it."]),
    (1558, [">> Oh, this is what I've been waiting all", "year for stuff. Let's get stuff."]),
    (1697, [">> Dead spawn.", ">> Where is the chest?"]),
    (1785, [">> Where is th chest? Oh, they're in the"]),
]
CAP_Y_OFF_CINE = 0
CAP_Y_OFF_GAME = 73


def caption_for(frame):
    if frame < 1440:
        cur = None
        for f0, lines in CINEMATIC_CAPTIONS:
            if frame >= f0:
                cur = (f0, lines)
        return (cur[1], CAP_Y_OFF_CINE) if cur else (None, 0)
    cur = None
    for f0, lines in GAMEPLAY_CAPTIONS:
        if frame >= f0:
            cur = (f0, lines)
    return (cur[1], CAP_Y_OFF_GAME) if cur else (None, 0)


CHAT_LINES = [
    ("<Cubo_,> me and sharpness winning", (255, 255, 255)),
    ("<conexion> HUGE", (255, 255, 255)),
    ("<tenkee> \"ne\"", (255, 255, 255)),
    ("<Gaspercraft> no", (255, 255, 255)),
    ("<Huskss> golem in the pocket", (255, 255, 255)),
    ("<G5sharkGamer> L000", (255, 255, 255)),
    ("<DrDukeTT> 30 kills just from me", (255, 255, 255)),
]

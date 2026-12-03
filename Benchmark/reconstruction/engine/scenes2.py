"""Scenes S5, S7-S12 of the reconstruction."""
import numpy as np
import cv2
from engine.scenes_base import (W, H, D, GY, World, Char, MatBank, CamTrack,
                                render, hash2, smooth, lerp)
from engine.scenes import (_mb, PARAMS_DAY, PARAMS_TEAL, SCENE_CACHE, FPS, NF)
from engine import overlay
from engine.pixelfont import draw_text_shadowed

SKIN = (222, 168, 132)


def get_static2(idx):
    if idx in SCENE_CACHE:
        return SCENE_CACHE[idx]
    builders = {7: build_s7, 8: build_s8, 10: build_s10,
                11: build_s11, 12: build_s12}
    mb, w, cam, chars = builders[idx]()
    SCENE_CACHE[idx] = w
    return mb, w, cam, chars


# ============================================================ S7 town
def build_s7():
    mb = _mb()
    w = World()
    w.ground(21, 2, 0.65)
    for x in range(W):
        for z in range(D):
            n = hash2(x // 8, z // 8)
            w.g[x, GY, z] = 2 if n > 0.78 else 21
    # town strip: houses
    for hx in range(14, 180, 16):
        if abs(hx - 96) < 10:
            continue
        w.house(hx, 100, 14, 12, 9, wall=22, roof=8)
    # church: tower + spire
    w.box(89, GY + 1, 98, 102, GY + 19, 111, 13)
    w.box(90, GY + 20, 102, 101, GY + 21, 113, 8)
    w.box(92, GY + 22, 104, 99, GY + 25, 111, 8)
    w.box(94, GY + 26, 106, 97, GY + 29, 109, 8)
    w.box(95, GY + 30, 107, 96, GY + 32, 108, 8)
    # pines between houses
    for px in range(16, 180, 8):
        if abs(px - 96) < 10:
            continue
        x, z = px, 104
        w.box(x, GY + 1, z, x + 1, GY + 4, z + 1, 5)
        for k in range(7):
            r = 3 - k // 2
            w.box(x - r, GY + 4 + k, z - r, x + 1 + r, GY + 4 + k, z + 1 + r, 6)
    # foreground monuments (pedestals with figures)
    chars = {}
    for (mx, key) in [(58, 'a'), (80, 'b'), (112, 'c'), (138, 'd')]:
        w.box(mx, GY + 1, 122, mx + 2, GY + 2, 124, 4)
        cols = {'a': ((200, 200, 210), (60, 60, 70)),
                'b': ((230, 230, 235), (40, 40, 45)),
                'c': ((240, 180, 90), (60, 90, 160)),
                'd': ((30, 30, 34), (30, 30, 34))}[key]
        mb.color('mon_' + key, cols[0])
        mb.color('monp_' + key, cols[1])
        chars[key] = Char((mb.ids['skin'], mb.ids['mon_' + key],
                           mb.ids['monp_' + key], 0, 0, 0))
    cam = CamTrack([(33.43, 96, GY + 9.0, 178, 180, -2.0),
                    (38.00, 96, GY + 8.0, 162, 179.5, -2.4)])
    return mb, w, cam, chars


def frame_s7(i, t, grid, mb, cam, chars):
    grid[:] = SCENE_CACHE[7].g
    for k, (mx, key) in enumerate([(58, 'a'), (80, 'b'), (112, 'c'), (138, 'd')]):
        chars[key].write(grid, (mx + 1, GY + 3, 123), np.pi, 0.0)
    return None


# ============================================================ S8 forest fp
def build_s8():
    mb = _mb()
    w = World()
    w.ground(21, 2, 0.6)
    for x in range(W):
        for z in range(D):
            n = hash2(x // 6, z // 6)
            w.g[x, GY, z] = 2 if n > 0.68 else 21
    rng = np.random.RandomState(21)
    for k in range(46):
        x, z = rng.randint(20, 172), rng.randint(80, 150)
        if 88 < x < 108 and 108 < z < 130:
            continue
        w.tree(x, z, h=6, leafm=6, r=3, htrunk=7)
        if k % 7 == 0:
            w.box(x, GY + 3, z + 2, x, GY + 4, z + 2, 27)
    for x in range(24, 170):
        for z in range(84, 146):
            n = hash2(x // 3, z // 3)
            if n > 0.45:
                w.g[x, GY + 10, z] = 6
    # crafting table foreground
    w.box(94, GY + 1, 130, 96, GY + 2, 132, 8)
    w.box(94, GY + 3, 130, 96, GY + 3, 132, 22)
    cam = CamTrack([(38.03, 96, GY + 3.7, 136, 180, -7),
                    (41.67, 96, GY + 3.7, 135, 180, -7)])
    chars = {'cyan': Char((mb.ids['cyan'], mb.ids['cyan'], mb.ids['cyan_d'],
                           0, 0, mb.ids['steel']))}
    return mb, w, cam, chars


def frame_s8(i, t, grid, mb, cam, chars):
    grid[:] = SCENE_CACHE[8].g
    lt = t - 38.03
    # camera sway / bob applied by caller through cam override
    ex, ez = 96, 124
    chars['cyan'].write(grid, (ex + 1.5 * np.sin(lt * 1.3), GY + 1 + 0.3 * abs(np.sin(lt * 2.2)), ez),
                        np.pi + 0.5 * np.sin(lt * 0.9), phase=lt * 6,
                        swing=0.5 + 0.5 * np.sin(lt * 8))
    # blue spiral particles
    for k in range(16):
        a = lt * 3.5 + k * 0.42
        r = 2.4 - 0.05 * k % 2
        px = int(ex + r * np.cos(a))
        pz = int(ez + r * np.sin(a))
        py = GY + 1 + int(1 + 1.5 * np.sin(a * 0.7 + k))
        grid[px, py, pz] = mb.ids['blue_item'] if k % 3 else 18
    return None


# ============================================================ S10 fp run grassland
def build_s10():
    mb = _mb()
    w = World()
    w.ground(21, 2, 0.62)
    for x in range(W):
        for z in range(D):
            n = hash2(x // 7, z // 7)
            w.g[x, GY, z] = 2 if n > 0.82 else 21
    # ruin wall + ruins far
    w.box(36, GY + 1, 92, 156, GY + 6, 95, 26)
    for ax in range(40, 152, 14):
        w.box(ax, GY + 1, 91, ax + 5, GY + 4, 96, 0)
    for px in range(24, 170, 8):
        x, z = px, 88
        w.box(x, GY + 1, z, x + 1, GY + 4, z + 1, 5)
        for k in range(8):
            r = 3 - k // 2
            w.box(x - r, GY + 4 + k, z - r, x + 1 + r, GY + 4 + k, z + 1 + r, 6)
    rng = np.random.RandomState(31)
    for k in range(18):
        x, z = rng.randint(24, 168), rng.randint(96, 140)
        w.tree(x, z, h=6, leafm=6, r=3, htrunk=6)
    cam = CamTrack([(44.43, 96, GY + 3.7, 170, 180, -6),
                    (51.10, 96, GY + 3.7, 132, 180, -6)])
    return mb, w, cam, {}


def frame_s10(i, t, grid, mb, cam, chars):
    grid[:] = SCENE_CACHE[10].g
    lt = t - 44.43
    yaw = np.deg2rad(180 + 2.5 * np.sin(lt * 1.1))
    pos = (96 + 1.2 * np.sin(lt * 0.7), GY + 3.7 + 0.07 * np.sin(lt * 7.5),
           lerp(170, 132, smooth(lt / 6.67)))
    return (np.array(pos), yaw, np.deg2rad(-6 + 1.0 * np.sin(lt * 1.9)))


# ============================================================ S11 fp ruins
def build_s11():
    mb = _mb()
    w = World()
    w.ground(26, 29, 0.5)
    for x in range(W):
        for z in range(D):
            n = hash2(x // 5, z // 5)
            w.g[x, GY, z] = 29 if n > 0.6 else 26
    # colonnade
    for z in range(64, 108, 8):
        for x in (74, 86, 106, 118):
            w.box(x, GY + 1, z, x + 1, GY + 7, z + 1, 29)
            w.box(x - 1, GY + 8, z - 1, x + 2, GY + 8, z + 2, 3)
    # broken walls
    w.box(60, GY + 1, 70, 66, GY + 5, 86, 26)
    w.box(126, GY + 1, 70, 132, GY + 6, 86, 26)
    # building facade
    w.box(58, GY + 1, 54, 134, GY + 14, 58, 26)
    w.box(88, GY + 1, 53, 104, GY + 9, 59, 0)
    w.box(88, GY + 10, 53, 104, GY + 11, 59, 3)
    w.box(56, GY + 16, 52, 136, GY + 17, 60, 8)
    for wx in (66, 78, 114, 126):
        w.box(wx, GY + 6, 53, wx + 2, GY + 9, 53, 18)
    # interior floor/ceiling for final approach
    w.box(80, GY + 1, 40, 112, GY + 1, 60, 22)
    cam = CamTrack([(51.10, 96, GY + 3.7, 128, 180, -5),
                    (56.00, 96, GY + 3.7, 100, 180, -4),
                    (59.00, 96, GY + 3.5, 76, 180, -2)])
    return mb, w, cam, {}


def frame_s11(i, t, grid, mb, cam, chars):
    grid[:] = SCENE_CACHE[11].g
    lt = t - 51.1
    u = smooth(lt / 7.9)
    pos = (96, GY + 3.7 + 0.06 * np.sin(lt * 7.0), lerp(128, 76, u))
    yaw = np.deg2rad(180 + 1.5 * np.sin(lt * 0.9))
    return (np.array(pos), yaw, np.deg2rad(-4))


# ============================================================ S12 dark room
def build_s12():
    mb = _mb()
    w = World()
    w.box(70, GY - 4, 96, 122, GY - 4, 140, 22)      # wood floor
    w.box(70, GY + 1, 96, 122, GY + 10, 96, 26)     # back wall
    w.box(70, GY + 1, 140, 122, GY + 10, 140, 26)
    w.box(70, GY + 1, 96, 70, GY + 10, 140, 26)
    w.box(122, GY + 1, 96, 122, GY + 10, 140, 26)
    w.box(70, GY + 11, 96, 122, GY + 11, 140, 8)    # ceiling
    # candles on back wall
    for cx in (84, 96, 108):
        w.box(cx, GY + 5, 97, cx, GY + 6, 97, 27)
    # banners
    w.box(78, GY + 4, 97, 81, GY + 8, 97, 21)
    w.box(111, GY + 4, 97, 114, GY + 8, 97, 21)
    cam = CamTrack([(59.0, 96, GY + 3.6, 128, 180, -2),
                    (60.23, 96, GY + 3.5, 127, 180, -2)])
    chars = {'dark': Char((mb.ids['dark'], mb.ids['dark'], mb.ids['dark'],
                           0, 0, mb.ids['steel']))}
    return mb, w, cam, chars


def frame_s12(i, t, grid, mb, cam, chars):
    grid[:] = SCENE_CACHE[12].g
    chars['dark'].write(grid, (97, GY - 3, 112), np.pi + 0.3, phase=t * 3)
    return None

# ============================================================ S5 map (2D)
_WOOD = None


def _wood_bg():
    global _WOOD
    if _WOOD is not None:
        return _WOOD
    rng = np.random.RandomState(5)
    img = np.zeros((1080, 1920, 3), np.float32)
    bh = 72
    for b in range(1080 // bh + 2):
        base = np.array([158, 116, 68], np.float32) * (0.92 + 0.16 * rng.rand())
        y0, y1 = b * bh, (b + 1) * bh
        if y0 >= 1080:
            break
        y1 = min(y1, 1080)
        grad = np.linspace(1.06, 0.94, y1 - y0)[:, None, None]
        img[y0:y1] = base * grad
        # horizontal seam
        img[y1 - 3:y1] = base * 0.55
        # vertical joints
        off = (b * 137) % 260
        for vx in range(off, 1920, 260):
            img[y0:y1 - 3, vx:vx + 4] = base * 0.6
    noise = (rng.rand(1080, 1920, 1) - 0.5) * 14
    img += noise
    _WOOD = np.clip(img, 0, 255).astype(np.uint8)
    return _WOOD


def _map_art(size):
    """Procedural top-down map: green continent + white cloud blobs."""
    s = size
    rng = np.random.RandomState(9)
    yy, xx = np.mgrid[0:s, 0:s].astype(np.float32) / s
    v = np.zeros_like(xx)
    for (fx, fy, amp) in [(1, 1, 1.0), (2, 3, 0.5), (4, 3, 0.25), (8, 7, 0.12)]:
        ph = rng.rand() * 6.28
        v += amp * np.sin(xx * fx * 6.28 + ph) * np.cos(yy * fy * 6.28 + ph * 0.7)
    v = (v - v.min()) / (v.max() - v.min())
    # radial falloff -> continent
    d = np.sqrt((xx - 0.5) ** 2 + (yy - 0.45) ** 2) * 2.0
    land = (v * 0.75 + (1 - d) * 0.45) > 0.62
    img = np.zeros((s, s, 3), np.float32)
    img[:] = (226, 228, 220)          # paper
    img[land] = (106, 140, 74)
    # darker forest speckles
    speck = (np.sin(xx * 90) * np.cos(yy * 87)) > 0.75
    img[land & speck] = (86, 118, 60)
    # water edges
    img[~land & (d < 0.75)] = (196, 208, 214)
    # clouds
    cl = np.zeros_like(xx)
    for (fx, fy, amp) in [(3, 2, 1.0), (5, 5, 0.6), (9, 8, 0.3)]:
        ph = rng.rand() * 6.28
        cl += amp * np.sin(xx * fx * 6.28 + ph) * np.cos(yy * fy * 6.28)
    cl = (cl - cl.min()) / (cl.max() - cl.min())
    img[cl > 0.72] = (240, 242, 240)
    return np.clip(img, 0, 255).astype(np.uint8)


def render_s5(t):
    img = _wood_bg().copy().astype(np.float32)
    zoom = 1.0 + 0.20 * smooth((t - 26.0) / 4.0)
    cx, cy = 960, 540
    if t > 29.9:
        zoom = 1.55
        cx, cy = 900, 660
    base = 780
    s = int(base * zoom)
    art = _map_art(512)
    art = cv2.resize(art, (s, s), interpolation=cv2.INTER_LINEAR)
    x0, y0 = int(cx - s / 2), int(cy - s / 2)
    # clip paste
    xa, ya = max(0, x0), max(0, y0)
    xb, yb = min(1920, x0 + s), min(1080, y0 + s)
    if xb > xa and yb > ya:
        img[ya:yb, xa:xb] = art[ya - y0:yb - y0, xa - x0:xb - x0]
    if t > 29.9:
        img[760:880, 930:946] = (196, 44, 40)
        img[760:880, 962:978] = (44, 66, 196)
    out = np.clip(img, 0, 255).astype(np.uint8)
    return out


# ============================================================ S9 blurred bg
_BG1 = _BG2 = None


def _blurred_bg(kind):
    global _BG1, _BG2
    rng = np.random.RandomState(17)
    img = np.zeros((1080, 1920, 3), np.float32)
    for y in range(1080):
        k = y / 1080
        if kind == 0:
            if k < 0.42:
                img[y] = (150, 188, 226)
            else:
                img[y] = (104, 146, 76)
        else:
            if k < 0.35:
                img[y] = (140, 180, 220)
            else:
                img[y] = (96, 140, 70)
    for k in range(9):
        x, y = rng.randint(0, 1920), rng.randint(200, 800)
        r = rng.randint(90, 220)
        cv2.circle(img, (x, y), r, (58, 96, 48), -1)
    if kind == 1:
        cv2.rectangle(img, (1300, 700), (1750, 1080), (30, 50, 190), -1)
        cv2.rectangle(img, (200, 800), (600, 1080), (150, 110, 60), -1)
    img = cv2.GaussianBlur(img, (0, 0), 34)
    if kind == 0:
        _BG1 = img.astype(np.uint8)
        return _BG1
    _BG2 = img.astype(np.uint8)
    return _BG2


def render_s9(t):
    if t < 43.1:
        bg = _blurred_bg(0)
        text, col = "Easy", (85, 235, 85)
    else:
        bg = _blurred_bg(1)
        text, col = "Hardcore", (250, 60, 60)
    img = bg.copy()
    hl = 42.55 <= t <= 43.30
    cursor = None
    if hl:
        cursor = (1105, 585)
    elif 41.9 <= t < 42.55:
        k = smooth((t - 41.9) / 0.6)
        cursor = (int(lerp(1250, 1105, k)), int(lerp(520, 585, k)))
    import engine.overlay as ov
    out = img
    pil_bg = ov.draw_dialog(out, text, col, highlight=hl, cursor=cursor)
    return pil_bg

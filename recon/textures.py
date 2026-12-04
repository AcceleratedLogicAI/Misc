"""textures.py - procedural Minecraft-style block textures, skins, items"""
import numpy as np

_rng = np.random.default_rng(12345)


def _value_noise(shape, scale, seed, octaves=3, persistence=0.5):
    """value noise via bilinear-upsampled random grids"""
    rs = np.random.default_rng(seed)
    h, w = shape
    out = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    s = scale
    for _ in range(octaves):
        gh, gw = max(2, int(h / s) + 2), max(2, int(w / s) + 2)
        g = rs.random((gh, gw)).astype(np.float32)
        yi = np.linspace(0, gh - 1.001, h)
        xi = np.linspace(0, gw - 1.001, w)
        y0 = yi.astype(int); x0 = xi.astype(int)
        fy = (yi - y0)[:, None]; fx = (xi - x0)[None, :]
        # smoothstep
        fy = fy * fy * (3 - 2 * fy); fx = fx * fx * (3 - 2 * fx)
        a = g[np.ix_(y0, x0)]; b = g[np.ix_(y0, x0 + 1)]
        c = g[np.ix_(y0 + 1, x0)]; d = g[np.ix_(y0 + 1, x0 + 1)]
        out += amp * ((a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy)
        tot += amp
        amp *= persistence
        s /= 2.0
    return out / tot


def _px(base, noise, lo, hi, seed=None):
    """map noise [0,1] -> color range lo..hi (each 3,)"""
    n = noise[..., None]
    lo = np.array(lo, np.float32) / 255.0
    hi = np.array(hi, np.float32) / 255.0
    col = lo + (hi - lo) * n
    return (np.clip(col, 0, 1) * 255).astype(np.uint8)


def grass_top(seed=1):
    n = _value_noise((16, 16), 4, seed, 3)
    return _px(0, n, (78, 140, 52), (110, 175, 66))


def dirt(seed=2):
    n = _value_noise((16, 16), 3, seed, 3)
    return _px(0, n, (110, 74, 46), (146, 100, 64))


def grass_side(seed=3):
    base = dirt(seed)
    n = _value_noise((16, 16), 3, seed + 1, 2)
    top = _px(0, n, (78, 140, 52), (110, 175, 66))
    out = base.copy()
    # green overlay top with jagged edge
    rs = np.random.default_rng(seed)
    edge = 4 + (rs.random(16) * 3).astype(int)
    for x in range(16):
        out[:edge[x], x] = top[:edge[x], x]
        # a couple of dangling pixels
        if rs.random() < 0.5:
            out[edge[x], x] = top[edge[x], x]
    return out


def stone(seed=4):
    n = _value_noise((16, 16), 4, seed, 3)
    return _px(0, n, (110, 110, 110), (140, 140, 140))


def cobble(seed=5):
    n = _value_noise((16, 16), 3, seed, 3)
    base = _px(0, n, (95, 95, 95), (135, 135, 135))
    # dark mortar pattern
    rs = np.random.default_rng(seed)
    for _ in range(6):
        x, y = rs.integers(0, 14, 2)
        base[y:y + 2, x:x + 5] = (60, 60, 60)
    return base


def stone_bricks(seed=6):
    n = _value_noise((16, 16), 5, seed, 2)
    base = _px(0, n, (118, 118, 118), (145, 145, 145))
    base[7:9, :] = (95, 95, 95)
    base[0:1, 7:9] = (95, 95, 95)
    base[8:9, 0:1] = (95, 95, 95)
    base[15:16, 7:9] = (95, 95, 95)
    base[8:9, 15:16] = (95, 95, 95)
    return base


def sand(seed=7):
    n = _value_noise((16, 16), 3, seed, 3)
    return _px(0, n, (214, 200, 150), (236, 224, 176))


def planks(color, seed=8, dark=None):
    dark = dark or tuple(max(0, c - 30) for c in color)
    n = _value_noise((16, 16), 6, seed, 2)
    base = _px(0, n, color, tuple(min(255, c + 18) for c in color))
    for y in (3, 7, 11, 15):
        base[y, :] = dark
    rs = np.random.default_rng(seed)
    for y in (0, 4, 8, 12):
        x = int(rs.integers(0, 16))
        base[y:y + 3, x] = dark
    return base


def log_side(bark, inner, seed=9):
    n = _value_noise((16, 16), 3, seed, 2)
    base = _px(0, n, bark, tuple(min(255, c + 14) for c in bark))
    rs = np.random.default_rng(seed)
    for _ in range(4):
        x = int(rs.integers(0, 16))
        base[:, x] = inner
    return base


def log_top(bark, inner, seed=10):
    n = _value_noise((16, 16), 3, seed, 2)
    base = _px(0, n, bark, tuple(min(255, c + 14) for c in bark))
    base[3:13, 3:13] = np.array(inner, np.uint8)
    n2 = _value_noise((16, 16), 2, seed + 1, 1)
    ring = _px(0, n2, inner, tuple(min(255, c + 20) for c in inner))
    base[3:13, 3:13] = ring[3:13, 3:13]
    return base


def leaves(color, seed=11):
    n = _value_noise((16, 16), 3, seed, 3)
    base = _px(0, n, color, tuple(min(255, c + 30) for c in color))
    rs = np.random.default_rng(seed)
    # darker holes for depth
    for _ in range(14):
        x, y = int(rs.integers(0, 16)), int(rs.integers(0, 16))
        base[y, x] = tuple(max(0, c - 35) for c in color)
    return base


def water(seed=12):
    n = _value_noise((16, 16), 5, seed, 3)
    return _px(0, n, (38, 92, 168), (70, 130, 205))


def path_top(seed=13):
    n = _value_noise((16, 16), 3, seed, 3)
    base = _px(0, n, (140, 105, 62), (170, 132, 80))
    rs = np.random.default_rng(seed)
    for _ in range(8):
        x, y = int(rs.integers(0, 16)), int(rs.integers(0, 16))
        base[y, x] = (110, 80, 46)
    return base


def terracotta(c1, c2, seed=14):
    n = _value_noise((16, 16), 4, seed, 3)
    return _px(0, n, c1, c2)


def wool(color, seed=15):
    n = _value_noise((16, 16), 2, seed, 2)
    lo = tuple(max(0, c - 14) for c in color)
    hi = tuple(min(255, c + 14) for c in color)
    return _px(0, n, lo, hi)


def concrete(color):
    n = _value_noise((16, 16), 8, 99, 1)
    lo = tuple(max(0, c - 8) for c in color)
    hi = tuple(min(255, c + 8) for c in color)
    return _px(0, n, lo, hi)


def gravel(seed=16):
    n = _value_noise((16, 16), 2, seed, 3)
    return _px(0, n, (110, 106, 100), (150, 146, 140))


def glass():
    out = np.zeros((16, 16, 3), np.uint8)
    out[:, :] = (200, 230, 240)
    out[0, :] = (235, 245, 250); out[15, :] = (235, 245, 250)
    out[:, 0] = (235, 245, 250); out[:, 15] = (235, 245, 250)
    # diagonal highlight
    for i in range(2, 8):
        out[i, i] = (245, 250, 255)
        out[i + 1, i] = (245, 250, 255)
    return out


def snow(seed=17):
    n = _value_noise((16, 16), 4, seed, 2)
    return _px(0, n, (235, 240, 245), (250, 252, 255))


def bricks(brick_color, mortar=(160, 155, 150), seed=18):
    n = _value_noise((16, 16), 5, seed, 2)
    base = _px(0, n, brick_color, tuple(min(255, c + 20) for c in brick_color))
    base[3:5, :] = mortar
    base[8:10, :] = mortar
    base[13:15, :] = mortar
    base[0:3, 7:9] = mortar
    base[5:8, 0:2] = mortar; base[5:8, 14:16] = mortar
    base[10:13, 7:9] = mortar
    return base


def crafting_top(seed=19):
    n = _value_noise((16, 16), 4, seed, 2)
    base = _px(0, n, (150, 110, 66), (180, 140, 90))
    base[0:4, :] = (110, 80, 46)
    base[:, 0:4] = (110, 80, 46)
    base[0:4, 0:4] = (160, 120, 72)
    base[6:10, 6:10] = (90, 66, 40)
    return base


def bookshelf(seed=20):
    n = _value_noise((16, 16), 3, seed, 2)
    base = _px(0, n, (150, 110, 66), (180, 140, 90))
    rs = np.random.default_rng(seed)
    cols = [(180, 60, 50), (60, 120, 180), (200, 180, 60), (90, 160, 70), (150, 80, 160)]
    for row in (1, 6, 11):
        x = 0
        while x < 16:
            w = int(rs.integers(2, 4))
            c = cols[int(rs.integers(0, len(cols)))]
            base[row:row + 4, x:min(16, x + w)] = c
            x += w
    return base


def glowstone(seed=21):
    n = _value_noise((16, 16), 3, seed, 3)
    base = _px(0, n, (200, 160, 90), (255, 230, 150))
    rs = np.random.default_rng(seed)
    for _ in range(10):
        x, y = int(rs.integers(0, 16)), int(rs.integers(0, 16))
        base[y, x] = (255, 245, 200)
    return base


# ---------- item textures (16x16 RGBA) ----------

def _blank():
    return np.zeros((16, 16, 4), np.uint8)


def item_sword(blade=(200, 200, 205), handle=(90, 62, 34), guard=(150, 150, 155)):
    """diagonal sword pointing up-right (Minecraft style)"""
    out = _blank()
    # blade from bottom-left to top-right
    for i in range(9):
        x, y = 3 + i, 12 - i
        out[y, x] = (*blade, 255)
        out[y, x + 1] = (*blade, 255)
        out[y - 1, x] = (*tuple(min(255, c + 30) for c in blade), 255)
    # tip
    out[3, 11] = (*blade, 255); out[3, 12] = (*blade, 255); out[2, 12] = (*blade, 255)
    # guard
    for dx, dy in [(1, -2), (2, -1), (1, 0), (0, 1)]:
        out[13 + dy - 1 + 2, 4 + dx] = (*guard, 255)
    out[14, 3] = (*guard, 255); out[13, 4] = (*guard, 255); out[12, 5] = (*guard, 255)
    out[15, 2] = (*guard, 255); out[14, 3 - 0, ] = (*guard, 255)
    # handle
    out[14, 2] = (*handle, 255)
    out[15, 1] = (*handle, 255)
    out[13, 3] = (*handle, 255)
    out[15, 0] = (*handle, 255)
    return out


def item_apple(gold=True):
    out = _blank()
    if gold:
        body = (250, 200, 60); hi = (255, 235, 140); dk = (200, 150, 30)
    else:
        body = (200, 50, 40); hi = (240, 110, 100); dk = (150, 30, 25)
    for y in range(4, 13):
        for x in range(3, 13):
            out[y, x] = (*body, 255)
    out[4, 4] = (*hi, 255); out[4, 5] = (*hi, 255); out[5, 4] = (*hi, 255)
    out[12, 11] = (*dk, 255); out[11, 12] = (*dk, 255)
    out[3, 8] = (110, 70, 30, 255)   # stem
    out[2, 9] = (60, 140, 50, 255)   # leaf
    out[2, 10] = (60, 140, 50, 255)
    return out


def item_block_solid(color):
    out = _blank()
    out[:, :] = (*color, 255)
    n = _value_noise((16, 16), 4, 7, 2)
    for y in range(16):
        for x in range(16):
            v = n[y, x]
            out[y, x, :3] = np.clip(np.array(color) * (0.85 + 0.3 * v), 0, 255).astype(np.uint8)
    return out


def item_bow():
    out = _blank()
    wood = (140, 100, 60, 255)
    for i in range(10):
        y = 2 + i
        x = 4 + int(abs(i - 5) * 0.8)
        out[y, x] = wood
        out[y, x + 1] = wood
    string = (230, 230, 230, 255)
    for y in range(3, 13):
        out[y, 6] = string
    return out


# ---------- skins ----------

def _skin_blank():
    return np.zeros((64, 64, 4), np.uint8)


def _fill(s, rect, color, alpha=255):
    x, y, w, h = rect
    s[y:y + h, x:x + w] = (*color, alpha)


def _noise_fill(s, rect, color, seed, spread=14):
    x, y, w, h = rect
    n = _value_noise((h, w), 3, seed, 2)
    lo = np.array(color, np.float32) - spread
    hi = np.array(color, np.float32) + spread
    region = lo + (hi - lo) * n[..., None]
    s[y:y + h, x:x + w, :3] = np.clip(region, 0, 255).astype(np.uint8)
    s[y:y + h, x:x + w, 3] = 255


def make_skin(base_color, face=None, hair=None, extra=None, seed=30, layer2_color=None):
    """build a 64x64 skin; face = dict(eye_l, eye_r, mouth, skin) drawn on head front"""
    s = _skin_blank()
    # standard rects
    head = [(8, 0, 8, 8), (16, 0, 8, 8), (0, 8, 8, 8), (8, 8, 8, 8), (16, 8, 8, 8), (24, 8, 8, 8)]
    body = [(20, 0, 8, 4), (28, 0, 8, 4), (16, 4, 4, 12), (20, 4, 8, 12), (28, 4, 4, 12), (32, 4, 8, 12)]
    rarm = [(44, 0, 8, 4), (52, 0, 8, 4), (40, 4, 4, 12), (44, 4, 4, 12), (48, 4, 4, 12), (52, 4, 4, 12)]
    rleg = [(4, 0, 8, 4), (12, 0, 8, 4), (0, 4, 4, 12), (4, 4, 4, 12), (8, 4, 4, 12), (12, 4, 4, 12)]
    lleg = [(20, 16, 8, 4), (28, 16, 8, 4), (16, 20, 4, 12), (20, 20, 4, 12), (24, 20, 4, 12), (28, 20, 4, 12)]
    larm = [(32, 48, 8, 4), (40, 48, 8, 4), (28, 52, 4, 12), (32, 52, 4, 12), (36, 52, 4, 12), (40, 52, 4, 12)]
    for grp in (head, body, rarm, rleg, lleg, larm):
        for i, r in enumerate(grp):
            col = base_color
            if hair and grp is head and i in (0, 1, 2, 4, 5):  # head top/sides/back hair
                col = hair
            _noise_fill(s, r, col, seed + i, 10)
    # face on head front (8,8,8,8)
    if face:
        fx, fy = 8, 8
        skin_col = face.get("skin", base_color)
        _fill(s, (fx, fy, 8, 8), skin_col)
        if hair:
            hy = fy + face.get("hairline", 2)
            _fill(s, (fx, fy, 8, hy - fy), hair)
        if "eye_l" in face:
            _fill(s, (fx + 1, fy + 3, 2, 2), face["eye_l"])
            _fill(s, (fx + 5, fy + 3, 2, 2), face.get("eye_r", face["eye_l"]))
            if "pupil" in face:
                _fill(s, (fx + 2, fy + 3, 1, 2), face["pupil"])
                _fill(s, (fx + 6, fy + 3, 1, 2), face["pupil"])
        if "mouth" in face:
            _fill(s, (fx + 2, fy + 6, 4, 1), face["mouth"])
        if "mask" in face:
            # checkered mask band across lower face
            for yy in range(4, 8):
                for xx in range(8):
                    c = face["mask"][0] if ((xx // 2 + yy // 2) % 2 == 0) else face["mask"][1]
                    s[fy + yy, fx + xx] = (*c, 255)
    if extra:
        extra(s)
    if layer2_color:
        # simple outer layer: hat region
        _fill(s, (40, 0, 8, 8), layer2_color)
        _fill(s, (40, 8, 8, 8), layer2_color)
        _fill(s, (48, 8, 8, 8), layer2_color)
        _fill(s, (32, 8, 8, 8), layer2_color)
        _fill(s, (56, 8, 8, 8), layer2_color)
        _fill(s, (40, 16, 8, 8), layer2_color)
    return s

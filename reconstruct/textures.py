"""Procedurally generated Minecraft-style 16x16 block textures.

Every texture here is synthesised from deterministic noise / geometric rules -
no image assets are used.  Each texture is returned as a (16,16,3) float32
array in sRGB space with values in [0,1].
"""
import numpy as np

S = 16          # texture resolution
_rng_cache = {}


def _rng(seed):
    if seed not in _rng_cache:
        _rng_cache[seed] = np.random.default_rng(seed)
    return _rng_cache[seed]


def flat(col, seed=0, amp=0.035):
    r = _rng(seed)
    a = r.normal(0.0, amp, (S, S))
    return np.clip(np.array(col, np.float32)[None, None, :] + a[..., None], 0, 1)


def speckle(col, col2, seed=0, density=0.35):
    r = _rng(seed)
    img = np.empty((S, S, 3), np.float32)
    img[:] = np.array(col, np.float32)
    m = r.random((S, S)) < density
    img[m] = np.array(col2, np.float32)
    # a bit of per-pixel jitter
    img += r.normal(0, 0.02, (S, S, 1))
    return np.clip(img, 0, 1)


def vstreaks(col, dark, seed=0, n=3):
    """Vertical wood-grain-like streaks."""
    r = _rng(seed)
    img = flat(col, seed, 0.02)
    for _ in range(n):
        x = r.integers(0, S)
        w = r.integers(1, 2)
        img[:, x:x + w] = np.array(dark, np.float32) * (1 + r.normal(0, 0.02))
    img += r.normal(0, 0.015, (S, S, 1))
    return np.clip(img, 0, 1)


def grass_top():
    r = _rng(11)
    base = np.array([0.34, 0.57, 0.21], np.float32)
    img = base[None, None, :].repeat(S, 0).repeat(S, 1)
    n = r.normal(0, 0.055, (S, S, 1))
    img = img + n
    m = r.random((S, S)) < 0.25
    img[m] *= 0.82
    m2 = r.random((S, S)) < 0.12
    img[m2] *= 1.18
    return np.clip(img, 0, 1)


def grass_side():
    r = _rng(12)
    dirt = speckle((0.42, 0.30, 0.20), (0.35, 0.25, 0.16), 13, 0.4)
    img = dirt.copy()
    depth = r.integers(3, 6, S)
    for x in range(S):
        d = depth[x]
        img[:d, x] = np.array([0.34, 0.57, 0.21]) * (0.95 + 0.1 * r.random())
    img[:depth.min(), :] *= 1.0
    return np.clip(img, 0, 1)


def dirt():
    return speckle((0.44, 0.31, 0.20), (0.34, 0.24, 0.15), 21, 0.42)


def coarse_dirt():
    return speckle((0.42, 0.30, 0.19), (0.30, 0.21, 0.13), 22, 0.5)


def stone():
    return speckle((0.50, 0.50, 0.51), (0.44, 0.44, 0.46), 31, 0.45)


def cobble():
    r = _rng(32)
    img = np.array([0.36, 0.36, 0.37], np.float32)[None, None, :].repeat(S, 0).repeat(S, 1)
    # random stones
    for _ in range(9):
        y = r.integers(0, S)
        x = r.integers(0, S)
        h = r.integers(3, 6)
        w = r.integers(3, 7)
        c = 0.42 + r.normal(0, 0.07)
        ys = np.arange(y, min(y + h, S))
        xs = np.arange(x, min(x + w, S))
        img[np.ix_(ys, xs)] = np.array([c, c, c * 1.02], np.float32)
    img += r.normal(0, 0.02, (S, S, 1))
    return np.clip(img, 0, 1)


def stone_brick():
    r = _rng(33)
    c0 = np.array([0.56, 0.56, 0.56], np.float32)
    img = np.array(c0)[None, None, :].repeat(S, 0).repeat(S, 1)
    img += r.normal(0, 0.025, (S, S, 1))
    # mortar lines: bricks 8x4 half offset
    for row in range(0, S, 4):
        img[row, :] = 0.38
        off = 0 if (row // 4) % 2 == 0 else 4
        for col in range(0, S, 8):
            img[row:row + 4, (col + off) % S] = 0.38
    return np.clip(img, 0, 1)


def bricks():
    c0 = np.array([0.55, 0.29, 0.24], np.float32)
    img = np.array(c0)[None, None, :].repeat(S, 0).repeat(S, 1)
    for row in range(0, S, 4):
        img[row, :] = 0.42
        img[row + 3, :] = 0.45
        off = 0 if (row // 4) % 2 == 0 else 4
        for col in range(0, S, 8):
            img[row:row + 4, (col + off) % S] = 0.42
    r = _rng(34)
    img += r.normal(0, 0.02, (S, S, 1))
    return np.clip(img, 0, 1)


def planks(col=(0.56, 0.42, 0.25), seed=41, dark=None):
    if dark is None:
        dark = tuple(c * 0.72 for c in col)
    r = _rng(seed)
    img = flat(col, seed, 0.02)
    for y in range(0, S, 4):
        img[y, :] = np.array(dark) * 0.85
        # nail / grain
    for _ in range(6):
        y = r.integers(1, S)
        if y % 4 == 0:
            continue
        x = r.integers(0, S)
        img[y, x] = np.array(dark)
    img += r.normal(0, 0.012, (S, S, 1))
    return np.clip(img, 0, 1)


def log_side(col=(0.40, 0.29, 0.17), dark=(0.26, 0.18, 0.10), seed=42):
    r = _rng(seed)
    img = flat(col, seed, 0.02)
    for x in range(S):
        if r.random() < 0.35:
            img[:, x] *= 0.82 + 0.2 * r.random()
    img[4:12, 4:12] *= 0.9
    return np.clip(img, 0, 1)


def log_top(col=(0.62, 0.48, 0.28), seed=43):
    img = flat(col, seed, 0.02)
    yy, xx = np.mgrid[0:S, 0:S]
    d = np.sqrt((yy - 7.5) ** 2 + (xx - 7.5) ** 2)
    ring = (np.sin(d * 2.4) > 0.35)
    img[ring] *= 0.82
    return np.clip(img, 0, 1)


def leaves(col=(0.20, 0.44, 0.14), seed=44, density=0.3):
    r = _rng(seed)
    img = flat(col, 0, 0.03)
    m = r.random((S, S)) < density
    img[m] *= 0.68
    m2 = r.random((S, S)) < density * 0.6
    img[m2] *= 1.25
    return np.clip(img, 0, 1)


def water(col=(0.16, 0.34, 0.66), seed=45):
    r = _rng(seed)
    img = flat(col, seed, 0.025)
    for _ in range(4):
        y = r.integers(0, S)
        img[y:y + 1, :] *= 1.14
    return np.clip(img, 0, 1)


def sand():
    return speckle((0.78, 0.71, 0.50), (0.71, 0.64, 0.44), 51, 0.4)


def path():
    return speckle((0.52, 0.40, 0.26), (0.44, 0.33, 0.21), 52, 0.45)


def roof(col=(0.22, 0.23, 0.27), seed=61, rows=4):
    r = _rng(seed)
    img = flat(col, seed, 0.025)
    for y in range(0, S, rows):
        img[y, :] *= 0.66
        for x in range(0, S, 4):
            img[y, (x + (y // rows) % 2 * 2) % S] *= 0.85
    return np.clip(img, 0, 1)


def plaster(col=(0.86, 0.83, 0.74), seed=62):
    r = _rng(seed)
    img = flat(col, seed, 0.025)
    m = r.random((S, S)) < 0.06
    img[m] *= 0.9
    return np.clip(img, 0, 1)


def glass(col=(0.62, 0.78, 0.86), seed=63):
    img = flat(col, seed, 0.02)
    img[:1, :] *= 0.8
    img[-1:, :] *= 0.8
    img[:, :1] *= 0.8
    img[:, -1:] *= 0.8
    img[3:6, 4:6] = np.array([0.95, 0.98, 1.0])
    return np.clip(img, 0, 1)


def gold():
    img = flat((0.86, 0.68, 0.20), 71, 0.03)
    img[1:3, :] *= 1.08
    return np.clip(img, 0, 1)


def emissive_cyan():
    r = _rng(72)
    img = flat((0.35, 0.85, 0.95), 72, 0.03)
    img += r.normal(0, 0.03, (S, S, 1))
    return np.clip(img, 0, 1)


def teal_stone(col=(0.32, 0.55, 0.55), seed=73):
    img = speckle(col, tuple(c * 0.85 for c in col), seed, 0.35)
    return img


def terracotta(col=(0.63, 0.44, 0.32), seed=74):
    return speckle(col, tuple(c * 0.9 for c in col), seed, 0.3)


def wheat(col=(0.72, 0.62, 0.22), seed=81):
    r = _rng(seed)
    img = np.zeros((S, S, 3), np.float32)
    img[:] = np.array([0.30, 0.45, 0.18], np.float32)
    for x in range(0, S, 2):
        h = r.integers(8, 15)
        img[S - h:, x] = np.array(col) * (0.9 + 0.2 * r.random())
        img[S - h:S - h + 2, x] = np.array(col) * 1.12
    return np.clip(img, 0, 1)


def flower_red(seed=91):
    img = np.zeros((S, S, 3), np.float32)
    img[:] = np.array([0.28, 0.45, 0.17], np.float32)
    img[10:15, 7:8] = np.array([0.25, 0.42, 0.15])
    img[5:9, 6:9] = np.array([0.75, 0.15, 0.15])
    img[6:8, 6:9] = np.array([0.85, 0.25, 0.2])
    return np.clip(img, 0, 1)


def flower_yellow(seed=92):
    img = np.zeros((S, S, 3), np.float32)
    img[:] = np.array([0.30, 0.47, 0.18], np.float32)
    img[10:15, 7:8] = np.array([0.25, 0.42, 0.15])
    img[6:9, 6:9] = np.array([0.85, 0.78, 0.20])
    return np.clip(img, 0, 1)


def tall_grass(seed=93):
    r = _rng(seed)
    img = np.zeros((S, S, 3), np.float32)
    img[:] = np.array([0.33, 0.50, 0.19], np.float32)
    for _ in range(9):
        x = r.integers(0, S)
        h = r.integers(6, 14)
        img[S - h:, x] = np.array([0.36, 0.56, 0.22]) * (0.85 + 0.3 * r.random())
    return np.clip(img, 0, 1)


def dark_wood(col=(0.32, 0.22, 0.14), seed=44):
    return planks(col, seed)


def netherrack():
    return speckle((0.40, 0.16, 0.16), (0.28, 0.10, 0.10), 101, 0.45)


def obsidian():
    return speckle((0.11, 0.08, 0.16), (0.18, 0.12, 0.26), 102, 0.4)


def snow():
    return speckle((0.94, 0.95, 0.97), (0.88, 0.90, 0.94), 103, 0.3)


def quartz(col=(0.92, 0.90, 0.86), seed=104):
    return speckle(col, tuple(c * 0.94 for c in col), seed, 0.25)


TEXTURES = {
    "grass_top": grass_top(),
    "grass_side": grass_side(),
    "dirt": dirt(),
    "coarse_dirt": coarse_dirt(),
    "stone": stone(),
    "cobble": cobble(),
    "stone_brick": stone_brick(),
    "bricks": bricks(),
    "planks": planks(),
    "dark_wood": dark_wood(),
    "log_side": log_side(),
    "log_top": log_top(),
    "leaves": leaves(),
    "leaves_dark": leaves((0.15, 0.33, 0.11), 45, 0.35),
    "water": water(),
    "sand": sand(),
    "path": path(),
    "roof": roof(),
    "roof_blue": roof((0.17, 0.21, 0.30), 64),
    "roof_red": roof((0.42, 0.24, 0.20), 65),
    "plaster": plaster(),
    "glass": glass(),
    "gold": gold(),
    "glow": emissive_cyan(),
    "teal": teal_stone(),
    "terracotta": terracotta(),
    "wheat": wheat(),
    "flower_red": flower_red(),
    "flower_yellow": flower_yellow(),
    "tall_grass": tall_grass(),
    "netherrack": netherrack(),
    "obsidian": obsidian(),
    "snow": snow(),
    "quartz": quartz(),
}


def build_atlas():
    """Returns (atlas, index) where atlas is (N,16,16,3) float32."""
    names = list(TEXTURES.keys())
    atlas = np.stack([TEXTURES[n] for n in names]).astype(np.float32)
    return atlas, {n: i for i, n in enumerate(names)}

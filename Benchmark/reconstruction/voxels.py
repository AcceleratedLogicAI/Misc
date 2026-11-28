"""Procedural voxel/Minecraft-style tile texture generator (all art generated from scratch)."""
import numpy as np

def _rng(seed):
    return np.random.default_rng(seed)

def tile_grass(size=32, seed=1):
    r = _rng(seed)
    base = np.array([93,162,74], np.float32)
    noise = r.normal(0, 14, (size, size, 1))
    img = base + noise
    # darker speckles
    m = r.random((size, size)) < 0.18
    img[m] *= 0.82
    m2 = r.random((size, size)) < 0.10
    img[m2] = img[m2] * 0.7 + 30
    return np.clip(img, 0, 255).astype(np.uint8)

def tile_dirt_orange(size=32, seed=2):
    r = _rng(seed)
    base = np.array([176,102,52], np.float32)   # terracotta
    noise = r.normal(0, 16, (size, size, 1))
    img = base + noise
    m = r.random((size, size)) < 0.22
    img[m] *= 0.75
    m2 = r.random((size, size)) < 0.12
    img[m2] = np.array([214,150,96], np.float32) * (0.85 + 0.3*r.random((m2.sum(),1)))
    return np.clip(img, 0, 255).astype(np.uint8)

def tile_stone(size=32, seed=3, base=(140,140,146)):
    r = _rng(seed)
    b = np.array(base, np.float32)
    noise = r.normal(0, 12, (size, size, 1))
    img = b + noise
    m = r.random((size, size)) < 0.15
    img[m] *= 0.8
    return np.clip(img, 0, 255).astype(np.uint8)

def tile_cobble(size=32, seed=4):
    r = _rng(seed)
    img = np.zeros((size, size, 3), np.float32)
    # 4x4 stones
    s = size // 4
    for gy in range(4):
        for gx in range(4):
            shade = 120 + r.integers(-25, 25)
            col = np.array([shade, shade, shade+6], np.float32)
            img[gy*s:(gy+1)*s, gx*s:(gx+1)*s] = col + r.normal(0, 8, (s, s, 1))
    # mortar lines
    img[::s, :] *= 0.45
    img[:, ::s] *= 0.45
    img[1::s, :] *= 1.15
    return np.clip(img, 0, 255).astype(np.uint8)

def tile_stonebrick(size=32, seed=5, base=(150,150,156)):
    r = _rng(seed)
    b = np.array(base, np.float32)
    img = np.ones((size, size, 3), np.float32) * b
    img += r.normal(0, 8, (size, size, 1))
    # brick rows: 8px tall, offset every other row
    bh = size // 4
    for row in range(4):
        y0, y1 = row*bh, (row+1)*bh
        img[y0:y0+2, :] *= 0.55
        off = (row % 2) * (size // 2)
        for vx in [off, (off + size//2) % size]:
            img[y0:y1, vx:vx+2] *= 0.55
    m = r.random((size, size)) < 0.08
    img[m] *= 0.75
    return np.clip(img, 0, 255).astype(np.uint8)

def tile_planks(size=32, seed=6, base=(162,116,66)):
    r = _rng(seed)
    b = np.array(base, np.float32)
    img = np.ones((size, size, 3), np.float32) * b
    ph = size // 4
    for row in range(4):
        y0, y1 = row*ph, (row+1)*ph
        shade = 1.0 + r.normal(0, 0.09)
        img[y0:y1] *= shade
        img[y0:y0+2] *= 0.5
        # wood grain streaks
        for _ in range(3):
            yy = y0 + r.integers(3, ph)
            img[yy:yy+1, :] *= 0.85
    return np.clip(img, 0, 255).astype(np.uint8)

def tile_log(size=32, seed=7):
    r = _rng(seed)
    img = np.ones((size, size, 3), np.float32) * np.array([102, 78, 46], np.float32)
    for x in range(0, size, 4):
        img[:, x:x+2] *= 0.62
    img += r.normal(0, 9, (size, size, 1))
    m = r.random((size, size)) < 0.1
    img[m] *= 0.8
    return np.clip(img, 0, 255).astype(np.uint8)

def tile_leaves(size=32, seed=8, base=(52, 122, 44)):
    r = _rng(seed)
    b = np.array(base, np.float32)
    img = np.ones((size, size, 3), np.float32) * b
    noise = r.normal(0, 22, (size, size, 1))
    img += noise
    m = r.random((size, size)) < 0.12
    img[m] *= 0.55
    m2 = r.random((size, size)) < 0.12
    img[m2] *= 1.35
    return np.clip(img, 0, 255).astype(np.uint8)

def tile_snow(size=32, seed=9):
    r = _rng(seed)
    img = np.ones((size, size, 3), np.float32) * np.array([228, 234, 240], np.float32)
    img += r.normal(0, 7, (size, size, 1))
    m = r.random((size, size)) < 0.1
    img[m] *= 0.92
    return np.clip(img, 0, 255).astype(np.uint8)

def tile_sand(size=32, seed=10, base=(219, 207, 163)):
    r = _rng(seed)
    img = np.ones((size, size, 3), np.float32) * np.array(base, np.float32)
    img += r.normal(0, 9, (size, size, 1))
    m = r.random((size, size)) < 0.12
    img[m] *= 0.9
    return np.clip(img, 0, 255).astype(np.uint8)

def tile_quartz(size=32, seed=11):
    r = _rng(seed)
    b = np.array([224, 220, 212], np.float32)
    img = np.ones((size, size, 3), np.float32) * b
    img += r.normal(0, 6, (size, size, 1))
    for _ in range(4):
        x = r.integers(0, size - 2); y = r.integers(0, size - 2)
        img[y:y+2, x:x+2] *= 0.78
    return np.clip(img, 0, 255).astype(np.uint8)

def tile_meadow(size=256, seed=30):
    r = _rng(seed)
    import cv2 as _cv2
    base = np.array([94, 158, 66], np.float32)
    n1 = _cv2.GaussianBlur(r.random((size, size)).astype(np.float32), (0, 0), 18)
    n2 = _cv2.GaussianBlur(r.random((size, size)).astype(np.float32), (0, 0), 5)
    img = np.stack([base[0] * (0.82 + 0.36 * n1) + 14 * n2,
                    base[1] * (0.82 + 0.36 * n1) + 14 * n2,
                    base[2] * (0.82 + 0.36 * n1) + 12 * n2], axis=-1)
    m = r.random((size, size)) < 0.05
    img[m] *= 0.78
    return np.clip(img, 0, 255).astype(np.uint8)

def tile_fieldpath(size=256, seed=31):
    r = _rng(seed)
    import cv2 as _cv2
    base = np.array([118, 142, 52], np.float32)
    n1 = _cv2.GaussianBlur(r.random((size, size)).astype(np.float32), (0, 0), 14)
    img = np.stack([base[0]*(0.85+0.3*n1), base[1]*(0.85+0.3*n1), base[2]*(0.85+0.3*n1)], axis=-1)
    return np.clip(img, 0, 255).astype(np.uint8)

def tile_gold(size=32, seed=12):
    img = np.ones((size, size, 3), np.float32) * np.array([240, 215, 90], np.float32)
    r = _rng(seed)
    img += r.normal(0, 10, (size, size, 1))
    return np.clip(img, 0, 255).astype(np.uint8)

def make_checker_ground(size=64, seed=20):
    """Large patch pattern: grass greens vs orange terracotta like the reference S1 ground."""
    r = _rng(seed)
    img = np.zeros((size, size, 3), np.float32)
    cell = size // 8
    for gy in range(8):
        for gx in range(8):
            if (gx + gy) % 2 == 0:
                base = np.array([95, 158, 66], np.float32)
            else:
                base = np.array([172, 96, 48], np.float32)
            img[gy*cell:(gy+1)*cell, gx*cell:(gx+1)*cell] = base * (0.9 + 0.2*r.random())
    img += r.normal(0, 13, (size, size, 1))
    m = r.random((size, size)) < 0.15
    img[m] *= 0.8
    return np.clip(img, 0, 255).astype(np.uint8)

TEXTURES = {}
def get(name):
    if name not in TEXTURES:
        fn = {
            "grass": tile_grass, "dirt_orange": tile_dirt_orange, "cobble": tile_cobble,
            "stonebrick": tile_stonebrick, "planks": tile_planks, "log": tile_log,
            "leaves": tile_leaves, "snow": tile_snow, "sand": tile_sand, "quartz": tile_quartz,
            "gold": tile_gold, "checker": make_checker_ground,
            "meadow": tile_meadow, "fieldpath": tile_fieldpath,
        }[name]
        TEXTURES[name] = fn()
    return TEXTURES[name]

def tiled(tex, w, h):
    """Tile a square texture to w*h."""
    t = tex
    ty, tx = t.shape[:2]
    reps_y = int(np.ceil(h / ty)); reps_x = int(np.ceil(w / tx))
    big = np.tile(t, (reps_y, reps_x, 1))
    return big[:h, :w]

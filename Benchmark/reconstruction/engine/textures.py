"""Procedural 16x16 block textures (Minecraft-like pixel art), generated from noise.

Every texture is synthesised from scratch with seeded random generators; colours were
chosen by measuring average colours of the corresponding surfaces in reference frames.
"""
import numpy as np


def _rng(seed):
    return np.random.default_rng(seed)


def hexc(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255.0


def to_lin(c):
    return np.asarray(c, np.float32)


def noise_tex(base, var=0.08, seed=0, alpha=None, blotch=0.0, size=16):
    r = _rng(seed)
    base = np.asarray(base, np.float32)
    n = r.normal(0, 1, (size, size, 1)).astype(np.float32)
    lum = 1 + var * n
    if blotch > 0:
        b = r.normal(0, 1, (size // 4, size // 4, 1)).astype(np.float32)
        b = np.kron(b, np.ones((4, 4, 1), np.float32))
        lum += blotch * b
    t = np.zeros((size, size, 4), np.float32)
    t[..., :3] = np.clip(base[None, None, :] * lum, 0, 1.5)
    t[..., 3] = 1.0 if alpha is None else alpha
    return t


def palette_tex(colors, probs=None, seed=0, cluster=1):
    """Random pixels drawn from a palette (good for stone / dirt / gravel look)."""
    r = _rng(seed)
    colors = np.asarray(colors, np.float32)
    k = len(colors)
    s = 16 // cluster
    idx = r.choice(k, size=(s, s), p=probs)
    idx = np.kron(idx, np.ones((cluster, cluster), int))
    t = np.ones((16, 16, 4), np.float32)
    t[..., :3] = colors[idx]
    return t


def planks(c_light, c_dark, seed=0):
    r = _rng(seed)
    t = np.ones((16, 16, 4), np.float32)
    cl = np.asarray(c_light, np.float32)
    cd = np.asarray(c_dark, np.float32)
    for y in range(16):
        for x in range(16):
            band = y // 4
            off = (band * 7) % 16
            edge = (y % 4 == 3) or ((x + off) % 16 == 0 and band % 2 == 0) or ((x + off) % 8 == 0 and band % 2 == 1)
            c = cl * (1 + 0.05 * r.normal())
            if edge:
                c = cd
            t[y, x, :3] = c
    return t


def log_side(c_bark, c_dark, seed=0):
    r = _rng(seed)
    t = np.ones((16, 16, 4), np.float32)
    cb = np.asarray(c_bark, np.float32)
    cd = np.asarray(c_dark, np.float32)
    cols = r.random(16)
    for x in range(16):
        stripe = cols[x] < 0.35
        for y in range(16):
            c = cd if (stripe and r.random() < 0.8) else cb * (1 + 0.07 * r.normal())
            t[y, x, :3] = c
    return t


def log_top(c_ring, c_bark, seed=0):
    t = np.ones((16, 16, 4), np.float32)
    yy, xx = np.mgrid[0:16, 0:16]
    d = np.maximum(abs(xx - 7.5), abs(yy - 7.5))
    ring = (np.floor(d) % 3 == 0)
    cr = np.asarray(c_ring, np.float32)
    t[..., :3] = cr
    t[ring, :3] = cr * 0.82
    t[d > 6.6, :3] = np.asarray(c_bark, np.float32)
    return t


def bricks(c_brick, c_mortar, seed=0, bw=8, bh=4):
    r = _rng(seed)
    t = np.ones((16, 16, 4), np.float32)
    cb = np.asarray(c_brick, np.float32)
    cm = np.asarray(c_mortar, np.float32)
    for y in range(16):
        row = y // bh
        off = (bw // 2) * (row % 2)
        for x in range(16):
            if y % bh == bh - 1 or (x + off) % bw == bw - 1:
                t[y, x, :3] = cm
            else:
                t[y, x, :3] = cb * (1 + 0.06 * r.normal())
    return t


def leaves(c, seed=0, hole=0.18, var=0.18):
    r = _rng(seed)
    t = noise_tex(c, var, seed)
    m = r.random((16, 16)) < hole
    t[m, 3] = 0.0
    dark = r.random((16, 16)) < 0.25
    t[dark, :3] *= 0.7
    return t


def cross_grass(c, seed=0, density=0.55, height=0.8):
    """Tall grass sprite (alpha cut-out blades)."""
    r = _rng(seed)
    t = np.zeros((16, 16, 4), np.float32)
    c = np.asarray(c, np.float32)
    for x in range(16):
        if r.random() < density:
            h = int(16 * height * (0.45 + 0.55 * r.random()))
            for y in range(16 - h, 16):
                k = (y - (16 - h)) / max(h, 1)
                t[y, x, :3] = c * (0.75 + 0.45 * (1 - k)) * (1 + 0.08 * r.normal())
                t[y, x, 3] = 1
    return t


def flower(stem, petal, seed=0):
    t = np.zeros((16, 16, 4), np.float32)
    t[8:16, 7:9, :3] = stem
    t[8:16, 7:9, 3] = 1
    t[10, 5:7, :3] = stem
    t[10, 5:7, 3] = 1
    t[4:8, 6:10, :3] = petal
    t[4:8, 6:10, 3] = 1
    t[5:7, 7:9, :3] = np.asarray(petal) * 0.6
    return t


def glass(c_frame, c_pane, alpha_pane=1.0):
    t = np.ones((16, 16, 4), np.float32)
    t[..., :3] = c_pane
    t[0, :, :3] = c_frame
    t[15, :, :3] = c_frame
    t[:, 0, :3] = c_frame
    t[:, 15, :3] = c_frame
    t[2:5, 3, :3] = np.minimum(np.asarray(c_pane) * 1.4, 1)
    t[3:7, 4, :3] = np.minimum(np.asarray(c_pane) * 1.4, 1)
    return t


def stone_bricks(c, seed=0):
    r = _rng(seed)
    c = np.asarray(c, np.float32)
    t = np.ones((16, 16, 4), np.float32)
    for y in range(16):
        for x in range(16):
            row = y // 8
            off = 4 * (row % 2)
            v = c * (1 + 0.06 * r.normal())
            if y % 8 == 7 or (x + off) % 16 == 15:
                v = c * 0.62
            elif y % 8 == 0 or (x + off) % 16 == 0:
                v = c * 1.12
            t[y, x, :3] = v
    return t


def cobble(c, seed=0):
    r = _rng(seed)
    c = np.asarray(c, np.float32)
    t = np.ones((16, 16, 4), np.float32)
    # voronoi cells
    pts = r.random((10, 2)) * 16
    yy, xx = np.mgrid[0:16, 0:16] + 0.5
    d = np.stack([np.minimum(abs(xx - p[0]), 16 - abs(xx - p[0])) ** 2 + np.minimum(abs(yy - p[1]), 16 - abs(yy - p[1])) ** 2 for p in pts])
    ds = np.sort(d, axis=0)
    idx = np.argmin(d, axis=0)
    edge = (np.sqrt(ds[1]) - np.sqrt(ds[0])) < 0.9
    shade = 0.85 + 0.3 * r.random(10)
    t[..., :3] = c[None, None, :] * shade[idx][..., None]
    t[edge, :3] = c * 0.55
    return t


def checker(c1, c2, n=8):
    t = np.ones((16, 16, 4), np.float32)
    yy, xx = np.mgrid[0:16, 0:16]
    m = ((xx * n // 16) + (yy * n // 16)) % 2 == 0
    t[m, :3] = c1
    t[~m, :3] = c2
    return t


class TexLib:
    """Collects textures and block definitions."""

    def __init__(self):
        self.tex = [np.ones((16, 16, 4), np.float32)]  # 0: white
        self.names = {'white': 0}
        self.blocks = [('air', 0, (0, 0, 0), (1, 1, 1))]
        self.block_ids = {'air': 0}

    def add_tex(self, name, t):
        self.names[name] = len(self.tex)
        self.tex.append(t.astype(np.float32))
        return self.names[name]

    def add_block(self, name, kind, top, side=None, bottom=None, tint=(1, 1, 1)):
        side = top if side is None else side
        bottom = side if bottom is None else bottom
        ids = tuple(self.names[n] if isinstance(n, str) else n for n in (top, side, bottom))
        self.block_ids[name] = len(self.blocks)
        self.blocks.append((name, kind, ids, tint))
        return self.block_ids[name]

    def arrays(self):
        TEX = np.stack(self.tex).astype(np.float32)
        nb = len(self.blocks)
        KIND = np.zeros(256, np.int64)
        FACETEX = np.zeros((256, 3), np.int64)
        TINT = np.ones((256, 3), np.float32)
        for i, (n, k, ids, tint) in enumerate(self.blocks):
            KIND[i] = k
            FACETEX[i] = ids
            TINT[i] = tint
        return KIND, FACETEX, TEX, TINT

    def __getitem__(self, k):
        return self.block_ids[k]

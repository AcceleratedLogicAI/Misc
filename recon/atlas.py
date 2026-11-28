"""Procedural texture atlas for the reconstruction.

Every texture here is generated from scratch with numpy (noise + hand-coded
pixel patterns); nothing is sampled from the reference video.
"""
import numpy as np

AW = AH = 1024
CELL = 16          # block texture cell
SKIN = 64          # character skin cell


class Atlas:
    def __init__(self):
        self.img = np.zeros((AH, AW, 4), dtype=np.uint8)
        self.rects = {}
        self._cx = 0
        self._cy = 0
        self._rowh = 0

    # ---------------- allocation ----------------
    def alloc(self, name, w, h, cell=CELL):
        """Allocate a rect aligned to `cell` grid."""
        if self._cx + w > AW:
            self._cx = 0
            self._cy += self._rowh
            self._rowh = 0
        if self._cy + h > AH:
            raise RuntimeError("atlas full")
        x, y = self._cx, self._cy
        self._cx += int(np.ceil(w / cell) * cell)
        self._rowh = max(self._rowh, int(np.ceil(h / cell) * cell))
        self.rects[name] = (x, y, w, h)
        return x, y, w, h

    def put(self, name, arr):
        h, w = arr.shape[:2]
        x, y, _, _ = self.alloc(name, w, h)
        self.img[y:y + h, x:x + w] = arr
        return self.rects[name]

    def r(self, name):
        return self.rects[name]

    def save_raw(self, path):
        with open(path, "wb") as f:
            f.write(np.int32(AW).tobytes())
            f.write(np.int32(AH).tobytes())
            f.write(self.img.tobytes())

    def save_png(self, path):
        from PIL import Image
        Image.fromarray(self.img).save(path)


# ---------------------------------------------------------------- helpers
def rgba(w, h, rgb, a=255):
    out = np.zeros((h, w, 4), np.uint8)
    out[..., 0:3] = rgb
    out[..., 3] = a
    return out


def noise_fill(base, amp=10, seed=0, w=16, h=16, alpha=255, extra=None):
    rng = np.random.default_rng(seed)
    b = np.array(base, float)
    n = rng.normal(0, amp, (h, w, 1))
    px = np.clip(b + n, 0, 255).astype(np.uint8)
    out = rgba(w, h, (0, 0, 0))
    out[..., 0:3] = px
    out[..., 3] = alpha
    if extra is not None:
        extra(out, rng)
    return out


def mortar(base, line, w=16, h=16, bw=8, bh=4, seed=0, amp=8, jitter=1):
    """Brick / slab pattern with mortar lines."""
    rng = np.random.default_rng(seed)
    out = np.zeros((h, w, 4), np.uint8)
    b = np.array(base, float)
    l = np.array(line, float)
    for y in range(h):
        row = y // bh
        off = (bw // 2) if row % 2 else 0
        for x in range(w):
            if y % bh == 0 or ((x + off) % bw) == 0:
                c = l + rng.normal(0, 4, 3)
            else:
                c = b + rng.normal(0, amp, 3)
            out[y, x, 0:3] = np.clip(c, 0, 255)
            out[y, x, 3] = 255
    return out


def speckle(img, count=30, cols=((0, 0, 0),), seed=0, amp=40):
    rng = np.random.default_rng(seed)
    h, w = img.shape[:2]
    for _ in range(count):
        x, y = rng.integers(0, w), rng.integers(0, h)
        c = cols[rng.integers(0, len(cols))]
        f = rng.uniform(0.55, 1.0)
        img[y, x, 0:3] = np.clip(np.array(c, float) * f + rng.normal(0, amp * .2, 3), 0, 255)
    return img


def vgrad(img, top_mul, bot_mul):
    h = img.shape[0]
    for y in range(h):
        t = y / max(1, h - 1)
        m = top_mul + (bot_mul - top_mul) * t
        img[y, :, 0:3] = np.clip(img[y, :, 0:3].astype(float) * m, 0, 255)
    return img


# ---------------------------------------------------------------- block set
def build_blocks(A: Atlas):
    R = {}
    # grass
    g = noise_fill((124, 178, 74), 14, 1)
    speckle(g, 40, [(78, 128, 48), (128, 180, 84), (92, 146, 58)], seed=2)
    A.put('grass_top', g)
    d = noise_fill((134, 96, 66), 12, 3)
    speckle(d, 40, [(112, 78, 52), (156, 116, 82)], seed=4)
    A.put('dirt', d)
    gs = d.copy()
    top = np.array([96, 150, 62.0])
    for x in range(16):
        hcut = 3 + (1 if (x * 7 % 5) < 2 else 0) + (1 if (x % 3) == 0 else 0)
        for y in range(hcut):
            f = 1.0 + (y - hcut) * 0.03
            gs[y, x, 0:3] = np.clip(top * f + np.random.default_rng(x * 31 + y).normal(0, 8, 3), 0, 255)
    A.put('grass_side', gs)

    # stone family
    st = noise_fill((146, 146, 144), 12, 5)
    speckle(st, 60, [(104, 104, 104), (148, 148, 148), (92, 92, 92)], seed=6)
    A.put('stone', st)
    cb = mortar((144, 144, 142), (92, 92, 92), bw=8, bh=8, seed=7, amp=14)
    speckle(cb, 30, [(100, 100, 100), (150, 150, 150)], seed=8)
    A.put('cobble', cb)
    sb = mortar((170, 168, 162), (112, 112, 112), bw=16, bh=8, seed=9, amp=6)
    A.put('stonebrick', sb)
    ms = cb.copy()
    rng = np.random.default_rng(11)
    for _ in range(45):
        x, y = rng.integers(0, 16), rng.integers(0, 16)
        ms[y, x, 0:3] = np.clip(np.array([86, 116, 60.0]) + rng.normal(0, 12, 3), 0, 255)
    A.put('mossy', ms)
    gravel = noise_fill((132, 126, 122), 26, 12)
    A.put('gravel', gravel)

    # wood
    pl = np.zeros((16, 16, 4), np.uint8)
    for y in range(16):
        band = (y % 4)
        base = np.array([170, 132, 84.0]) if band < 3 else np.array([138, 104, 64.0])
        for x in range(16):
            v = base + np.random.default_rng(x * 17 + y * 3).normal(0, 9, 3)
            pl[y, x, 0:3] = np.clip(v, 0, 255)
            pl[y, x, 3] = 255
    A.put('planks', pl)
    pl2 = pl.copy()
    pl2[..., 0:3] = np.clip(pl2[..., 0:3].astype(float) * np.array([0.72, 0.62, 0.5]), 0, 255)
    A.put('planks_dark', pl2)
    pl3 = pl.copy()
    pl3[..., 0:3] = np.clip(pl3[..., 0:3].astype(float) * np.array([0.86, 0.94, 0.9]), 0, 255)
    A.put('planks_pale', pl3)

    lg = np.zeros((16, 16, 4), np.uint8)
    for x in range(16):
        base = np.array([96, 70, 44.0]) + np.random.default_rng(x).normal(0, 10, 3)
        for y in range(16):
            v = base + np.random.default_rng(x * 31 + y).normal(0, 7, 3)
            lg[y, x, 0:3] = np.clip(v, 0, 255)
            lg[y, x, 3] = 255
    A.put('log', lg)
    lt = np.zeros((16, 16, 4), np.uint8)
    yy, xx = np.mgrid[0:16, 0:16]
    rr = np.sqrt((yy - 7.5) ** 2 + (xx - 7.5) ** 2)
    rings = (np.sin(rr * 2.2) * 0.5 + 0.5) * 28 + 150
    lt[..., 0] = np.clip(rings * 0.84, 0, 255)
    lt[..., 1] = np.clip(rings * 0.66, 0, 255)
    lt[..., 2] = np.clip(rings * 0.44, 0, 255)
    lt[..., 3] = 255
    A.put('log_top', lt)

    # leaves (alpha cut)
    def leaves_img(base, seed, hole=0.16):
        rng = np.random.default_rng(seed)
        img = noise_fill(base, 16, seed, extra=None)
        speckle(img, 55, [tuple((np.array(base) * .72).astype(int)),
                          tuple((np.array(base) * 1.18).astype(int))], seed=seed + 1)
        m = rng.random((16, 16)) < hole
        img[m, 3] = 0
        for y, x in [(0, 0), (0, 15), (15, 0), (15, 15)]:
            img[y, x, 3] = 0
        return img
    A.put('leaves_oak', leaves_img((92, 148, 58), 21))
    A.put('leaves_dark', leaves_img((74, 126, 50), 22, 0.22))
    A.put('leaves_spruce', leaves_img((66, 112, 62), 23, 0.2))

    # bricks
    br = mortar((150, 74, 62), (176, 168, 160), bw=8, bh=4, seed=31, amp=10)
    A.put('bricks', br)

    # clay / terracotta path (shot A ground)
    cl = noise_fill((198, 108, 56), 16, 41)
    speckle(cl, 50, [(150, 78, 40), (196, 116, 68), (128, 66, 34)], seed=42)
    A.put('terracotta', cl)
    cl2 = mortar((206, 118, 62), (156, 84, 44), bw=8, bh=8, seed=43, amp=14)
    A.put('terracotta_tile', cl2)

    # sand / sandstone / snow / water / glass
    A.put('sand', noise_fill((222, 208, 152), 8, 51))
    A.put('sandstone', mortar((216, 202, 148), (198, 184, 132), bw=16, bh=16, seed=52, amp=5))
    A.put('snow', noise_fill((238, 242, 248), 6, 53))
    w = noise_fill((56, 110, 190), 10, 54, alpha=190)
    A.put('water', w)
    gl = rgba(16, 16, (222, 236, 244), a=70)
    gl[0, :, 3] = 120
    gl[:, 0, 3] = 120
    A.put('glass', gl)
    # window panes: bluish glass with white frame
    win = np.zeros((16, 16, 4), np.uint8)
    win[..., 0:3] = (176, 202, 226)
    win[..., 3] = 235
    for (r0, c0) in [(0, 0), (0, 8), (8, 0), (8, 8)]:
        win[r0 + 1:r0 + 7, c0 + 1:c0 + 7, 0:3] = (206, 224, 244)
    win[0, :, 0:3] = 236; win[7, :, 0:3] = 236; win[8, :, 0:3] = 236; win[15, :, 0:3] = 236
    win[:, 0, 0:3] = 236; win[:, 7, 0:3] = 236; win[:, 8, 0:3] = 236; win[:, 15, 0:3] = 236
    win[0, :, 3] = 255; win[7, :, 3] = 255; win[8, :, 3] = 255; win[15, :, 3] = 255
    win[:, 0, 3] = 255; win[:, 7, 3] = 255; win[:, 8, 3] = 255; win[:, 15, 3] = 255
    A.put('window', win)
    A.put('white', noise_fill((236, 236, 232), 7, 55))
    A.put('quartz', noise_fill((228, 226, 218), 5, 56))
    A.put('black', noise_fill((34, 32, 30), 6, 57))
    A.put('gold', noise_fill((248, 206, 58), 10, 58))
    A.put('iron', noise_fill((200, 200, 206), 8, 59))
    A.put('glowstone', noise_fill((250, 226, 140), 16, 60))
    A.put('roof_dark', mortar((66, 66, 74), (52, 52, 58), bw=8, bh=16, seed=61, amp=8))
    A.put('roof_red', mortar((126, 52, 44), (96, 38, 32), bw=8, bh=16, seed=62, amp=8))

    # plants (alpha)
    def plant(seed, col, shape):
        rng = np.random.default_rng(seed)
        img = np.zeros((16, 16, 4), np.uint8)
        for (x, y0, y1) in shape:
            for y in range(y0, y1):
                img[y, x, 0:3] = np.clip(np.array(col, float) + rng.normal(0, 10, 3), 0, 255)
                img[y, x, 3] = 255
        return img
    tall = [(x, 16 - (6 + (x * 5) % 9), 16) for x in (2, 4, 5, 8, 10, 12)]
    A.put('grass_plant', vgrad(plant(71, (96, 156, 60), tall), 1.05, 0.8))
    fl = []
    for i, x in enumerate((4, 8, 12)):
        fl += [(x, 7, 12), (x, 12, 16)]
    f = plant(72, (86, 140, 54), fl)
    for (x, y) in [(3, 5), (4, 4), (5, 5), (4, 6), (11, 5), (12, 4), (13, 5), (12, 6)]:
        f[y, x, 0:3] = (240, 208, 60)
        f[y, x, 3] = 255
    A.put('flowers', f)
    A.put('torch', None) if False else None
    t = np.zeros((16, 16, 4), np.uint8)
    t[4:16, 7:9, 0:3] = (128, 92, 52)
    t[4:16, 7:9, 3] = 255
    t[2:5, 6:10, 0:3] = (250, 200, 60)
    t[2:5, 6:10, 3] = 255
    A.put('torch', t)

    # crops / wheat field (shot: golden field)
    wt = np.zeros((16, 16, 4), np.uint8)
    rng = np.random.default_rng(81)
    for x in range(16):
        h = 8 + rng.integers(0, 6)
        for y in range(16 - h, 16):
            c = np.array([196, 168, 62.0]) + rng.normal(0, 12, 3)
            wt[y, x, 0:3] = np.clip(c, 0, 255)
            wt[y, x, 3] = 255
    A.put('wheat', wt)

    # ---- item sprites (16x16 with alpha) ----
    def sprite(name, fn):
        img = np.zeros((16, 16, 4), np.uint8)
        fn(img)
        A.put(name, img)

    def blade(img, col, edge, handle=(96, 68, 40)):
        for i in range(12):
            y, x = 13 - i, 2 + i
            if 0 <= y < 16 and 0 <= x < 16:
                img[y, x, 0:3] = col
                img[y, x, 3] = 255
                if x + 1 < 16:
                    img[y, x + 1, 0:3] = np.clip(np.array(col) * .8, 0, 255)
                    img[y, x + 1, 3] = 255
        for i in range(4):
            img[15 - i, 1 + (i // 2), 0:3] = handle
            img[15 - i, 1 + (i // 2), 3] = 255
        for i in range(3):
            img[2 + i, 13 + (i % 2), 0:3] = edge
            img[2 + i, 13 + (i % 2), 3] = 255
    sprite('sword_diamond', lambda im: blade(im, (96, 226, 226), (200, 255, 255)))
    sprite('sword_iron', lambda im: blade(im, (206, 206, 212), (240, 240, 246)))
    sprite('sword_gold', lambda im: blade(im, (250, 208, 60), (255, 244, 170)))
    sprite('sword_dark', lambda im: blade(im, (86, 62, 128), (170, 140, 220)))

    def apple(im):
        yy, xx = np.mgrid[0:16, 0:16]
        m = ((yy - 8.5) / 4.6) ** 2 + ((xx - 8) / 4.2) ** 2 < 1
        im[m, 0:3] = (208, 46, 40)
        im[m, 3] = 255
        im[2:5, 7:9, 0:3] = (110, 70, 40); im[2:5, 7:9, 3] = 255
        im[1:3, 9:12, 0:3] = (70, 150, 60); im[1:3, 9:12, 3] = 255
    sprite('apple', apple)

    def goldapple(im):
        apple(im)
        im[..., 0:3] = np.clip(im[..., 0:3].astype(float) * np.array([1.2, 1.1, 0.5]), 0, 255)
    sprite('golden_apple', goldapple)

    def chest_sprite(im):
        im[2:15, 1:15, 0:3] = (150, 104, 56); im[2:15, 1:15, 3] = 255
        im[2:4, 1:15, 0:3] = (120, 82, 44)
        im[7:9, 1:15, 0:3] = (110, 76, 40)
        im[6:10, 7:9, 0:3] = (220, 200, 120)
    sprite('chest_icon', chest_sprite)

    def map_sprite(im):
        im[1:15, 1:15, 0:3] = (222, 206, 160); im[1:15, 1:15, 3] = 255
        rng = np.random.default_rng(91)
        for _ in range(40):
            x, y = rng.integers(2, 14), rng.integers(2, 14)
            im[y, x, 0:3] = (150, 170, 110)
    sprite('map_icon', map_sprite)
    # ---- big map texture for the wall-map shot (512x512, procedural island)
    rng = np.random.default_rng(77)
    M = 512
    yy, xx = np.mgrid[0:M, 0:M].astype(float)
    u, v = xx / M * 2 - 1, yy / M * 2 - 1
    base = np.zeros((M, M, 4), np.uint8)
    # terrain: green with noise, water at edges, snow mountains
    n = (np.sin(u * 3.1 + v * 2.2) * 0.5 + np.sin(u * 7.3 - v * 4.1) * 0.25
         + np.sin(u * 13.0 + v * 9.0) * 0.12)
    land = np.clip(0.55 + n * 0.5, 0, 1)
    green = np.array([84, 140, 58.0]); dark = np.array([48, 96, 42.0])
    snow = np.array([232, 236, 238.0]); sand = np.array([196, 186, 140.0])
    col = green[None, None, :] * land[..., None] + dark[None, None, :] * (1 - land[..., None])
    mountains = np.clip((n - 0.55) * 3.0, 0, 1)
    col = col * (1 - mountains[..., None]) + snow * mountains[..., None]
    water = (np.abs(v) > 0.80) | ((np.abs(u) > 0.74) & (np.abs(v) > 0.42))
    col[water] = np.array([70, 130, 200.0])
    base[..., 0:3] = np.clip(col, 0, 255)
    base[..., 3] = 255
    # pixel speckle to look like a map item
    for _ in range(2600):
        x, y = rng.integers(0, M, 2)
        base[y, x, 0:3] = np.clip(base[y, x, 0:3].astype(float) + rng.normal(0, 16, 3), 0, 255)
    A.put('map_wall', base)
    return R


# ---------------------------------------------------------------- skins
def build_skin(A: Atlas, name, pal, seed=0):
    """Create a 64x64 character skin from a palette dict, Minecraft-ish layout.

    pal keys: skin, skin_dark, hair, hair2, eye, shirt, shirt2, pants, pants2,
              accent, accent2, pattern ('checker','stripes','dots','none'),
              crown(bool), mask(bool), robe(bool)
    """
    img = np.zeros((SKIN, SKIN, 4), np.uint8)
    rng = np.random.default_rng(seed)
    P = lambda k, d=(0, 0, 0): np.array(pal.get(k, d), float)

    def fill(x, y, w, h, col, noise=4):
        n = rng.normal(0, noise, (h, w, 3))
        c = np.clip(np.array(col, float) + n, 0, 255)
        img[y:y + h, x:x + w, 0:3] = c.astype(np.uint8)
        img[y:y + h, x:x + w, 3] = 255

    def pat(x, y, w, h, phase=0):
        kind = pal.get('pattern', 'none')
        if kind == 'checker':
            for j in range(h):
                for i in range(w):
                    if ((i + j + phase) // 1) % 2 == 0:
                        img[y + j, x + i, 0:3] = np.clip(P('accent'), 0, 255)
                    else:
                        img[y + j, x + i, 0:3] = np.clip(P('accent2'), 0, 255)
        elif kind == 'stripes':
            for j in range(h):
                for i in range(w):
                    if (i + phase) % 3 == 0:
                        img[y + j, x + i, 0:3] = np.clip(P('accent'), 0, 255)
        elif kind == 'dots':
            for j in range(h):
                for i in range(w):
                    if (i % 3 == 0) and (j % 3 == 0):
                        img[y + j, x + i, 0:3] = np.clip(P('accent'), 0, 255)

    # layout (own convention, atlas-local pixels)
    # head: front(0,0) side(8,0) top(16,0) back(24,0)
    fill(0, 0, 8, 8, P('skin'))
    fill(8, 0, 8, 8, P('skin'))
    fill(16, 0, 8, 8, P('hair', P('skin')))
    fill(24, 0, 8, 8, P('skin'))
    # hair over head front (top 2 rows) and sides
    for x in range(8):
        hh = 2 if x not in (3, 4) else 1
        img[0:hh, x, 0:3] = np.clip(P('hair'), 0, 255)
        img[0:hh, 8 + x, 0:3] = np.clip(P('hair'), 0, 255)
        img[0:hh, 24 + x, 0:3] = np.clip(P('hair2', P('hair')), 0, 255)
    # eyes + mouth
    ec = pal.get('eye', (30, 30, 40))
    for ex in (1, 2, 5, 6):
        img[3, ex, 0:3] = ec
        img[4, ex, 0:3] = np.clip(np.array(ec) * 0.8, 0, 255)
    if pal.get('glow_eyes'):
        for ex in (1, 2, 5, 6):
            img[3, ex, 0:3] = pal['glow_eyes']
    for x in range(3, 5):
        img[6, x, 0:3] = tuple(np.clip(P('skin') * 0.7, 0, 255))
    if pal.get('mask'):
        for x in range(8):
            img[4:8, x, 0:3] = np.clip(P('mask'), 0, 255)
    if pal.get('crown'):
        for x in range(1, 7):
            hh = 3 if x % 2 else 2
            img[16:16, x] = img[16, x]
        fill(16, 2, 3, 3, (240, 200, 60), 2)
    # body: front(0,8) side(8,8) back(12,8) top(0,20)
    fill(0, 8, 8, 12, P('shirt'))
    fill(8, 8, 4, 12, P('shirt'))
    fill(12, 8, 8, 12, P('shirt'))
    fill(0, 20, 8, 4, P('shirt'))
    pat(0, 8, 8, 12)
    pat(12, 8, 8, 12, phase=4)
    if pal.get('tie'):
        for y in range(8, 18):
            img[y, 3:5, 0:3] = np.clip(P('tie'), 0, 255)
    if pal.get('robe'):
        for y in range(8, 20):
            img[y, 0:8, 0:3] = np.clip(P('shirt'), 0, 255)
    # arm: front(20,8) side(24,8) back(28,8) top(32,8)
    for (x0, w) in ((20, 4), (24, 4), (28, 4)):
        fill(x0, 8, w, 12, P('sleeve', P('shirt')))
        pat(x0, 8, w, 12)
        for y in range(16, 20):
            img[y, x0:x0 + w, 0:3] = np.clip(P('skin'), 0, 255)
    fill(32, 8, 4, 4, P('sleeve', P('shirt')))
    # leg: front(40,8) side(44,8) back(48,8) top(52,8)
    for (x0, w) in ((40, 4), (44, 4), (48, 4)):
        fill(x0, 8, w, 12, P('pants'))
        for y in range(16, 20):
            img[y, x0:x0 + w, 0:3] = np.clip(P('shoes', (40, 40, 44)), 0, 255)
    fill(52, 8, 4, 4, P('pants'))
    A.put(name, img)
    return A.rects[name]


# ---------------------------------------------------------------- main build
def build(path_raw=None, path_png=None):
    A = Atlas()
    build_blocks(A)
    SKINS = {
        'connor': dict(skin=(214, 176, 140), hair=(70, 62, 90), eye=(60, 220, 230),
                       shirt=(40, 44, 54), pants=(52, 56, 70), sleeve=(40, 44, 54),
                       glow_eyes=(90, 240, 255)),
        'clown': dict(skin=(236, 226, 214), hair=(200, 40, 40), eye=(30, 30, 30),
                      shirt=(40, 60, 190), pants=(200, 40, 40), sleeve=(60, 80, 220),
                      pattern='checker', accent=(240, 210, 40), accent2=(30, 30, 30),
                      mask=(238, 228, 216)),
        'demon': dict(skin=(62, 26, 30), hair=(120, 20, 24), eye=(255, 60, 60),
                      shirt=(52, 16, 20), pants=(40, 12, 16), sleeve=(60, 20, 24),
                      accent=(150, 26, 30), pattern='stripes', glow_eyes=(255, 70, 70),
                      hair2=(90, 16, 20)),
        'kingwhite': dict(skin=(232, 216, 196), hair=(230, 226, 214), eye=(40, 40, 50),
                          shirt=(238, 236, 232), pants=(230, 228, 224), sleeve=(240, 238, 234),
                          crown=True, robe=True, accent=(220, 216, 206)),
        'enderman': dict(skin=(44, 24, 66), hair=(28, 16, 44), eye=(190, 130, 255),
                         shirt=(40, 22, 62), pants=(34, 18, 54), sleeve=(40, 22, 62),
                         glow_eyes=(200, 140, 255)),
        'purpleking': dict(skin=(150, 70, 200), hair=(176, 110, 226), eye=(120, 255, 200),
                           shirt=(122, 44, 168), pants=(96, 34, 140), sleeve=(140, 60, 186),
                           crown=True, mask=(150, 70, 200), accent=(186, 120, 232),
                           pattern='dots', glow_eyes=(150, 255, 220)),
        'cyan': dict(skin=(96, 196, 210), hair=(58, 120, 178), eye=(240, 250, 255),
                     shirt=(58, 148, 196), pants=(48, 118, 168), sleeve=(58, 148, 196),
                     pattern='stripes', accent=(120, 214, 226)),
        'trader': dict(skin=(180, 140, 110), hair=(80, 60, 46), eye=(40, 40, 40),
                       shirt=(70, 96, 60), pants=(120, 100, 76), sleeve=(70, 96, 60),
                       pattern='dots', accent=(96, 120, 72)),
        'blackknight': dict(skin=(30, 30, 34), hair=(24, 24, 28), eye=(230, 40, 60),
                            shirt=(44, 44, 50), pants=(36, 36, 42), sleeve=(50, 50, 58),
                            glow_eyes=(255, 60, 70)),
        'redbaron': dict(skin=(190, 60, 50), hair=(140, 30, 26), eye=(250, 230, 200),
                         shirt=(60, 30, 34), pants=(120, 30, 30), sleeve=(70, 34, 38),
                         pattern='stripes', accent=(190, 50, 50)),
        'villager': dict(skin=(190, 156, 124), hair=(60, 50, 40), eye=(60, 60, 60),
                         shirt=(110, 90, 66), pants=(86, 70, 52), sleeve=(110, 90, 66)),
        'shadow': dict(skin=(26, 24, 30), hair=(18, 18, 22), eye=(120, 120, 255),
                       shirt=(30, 28, 36), pants=(26, 24, 32), sleeve=(30, 28, 36)),
    }
    for i, (n, p) in enumerate(SKINS.items()):
        build_skin(A, 'skin_' + n, p, seed=i * 7 + 3)
    if path_raw:
        A.save_raw(path_raw)
    if path_png:
        A.save_png(path_png)
    return A


if __name__ == '__main__':
    import sys
    build('assets/atlas.raw', 'assets/atlas.png')
    A = build()
    print(len(A.rects), 'tiles')

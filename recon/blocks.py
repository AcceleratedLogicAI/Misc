"""Procedural Minecraft-style 16x16 block texture atlas.

Every texture is generated from scratch with numpy (no image assets are used).
Tiles are packed into a 16x16 grid atlas (256x256 px), RGB uint8, plus
pre-filtered mip levels used for distance filtering in the raycaster.
"""
import numpy as np

TILE = 16
ATLAS_TILES = 16
ATLAS_PX = TILE * ATLAS_TILES  # 256

# ----------------------------------------------------------------------------
# helpers
# ----------------------------------------------------------------------------

def _rng(seed):
    return np.random.default_rng(seed)


def _noise(seed, amp=18.0, base=0.0):
    r = _rng(seed).normal(0, amp, (TILE, TILE))
    return r + base


def _speckle(img, seed, colors, weights=None, p=0.35):
    """Sprinkle random single-pixel specks from a palette."""
    r = _rng(seed)
    m = r.random((TILE, TILE)) < p
    idx = r.integers(0, len(colors), (TILE, TILE))
    pal = np.array(colors, dtype=np.float32)
    out = img.copy()
    for y in range(TILE):
        for x in range(TILE):
            if m[y, x]:
                out[y, x] = pal[idx[y, x]]
    return out


def _grid_lines(img, seed, color, period=4, jitter=0.0, thickness=1):
    r = _rng(seed)
    out = img.copy()
    for k in range(0, TILE, period):
        c = np.array(color, np.float32)
        out[k:k + thickness, :] = out[k:k + thickness, :] * 0.25 + c * 0.75
    for k in range(0, TILE, period):
        out[:, k:k + thickness] = out[:, k:k + thickness, :] * 0.65 + 0.35 * out[:, k:k + thickness, :]
    return out


def solid(color, seed, amp=8.0):
    base = np.array(color, np.float32)
    img = base[None, None, :] + _noise(seed, amp)[:, :, None]
    return np.clip(img, 0, 255)


def grass_top(seed=1):
    base = np.array([116, 172, 74], np.float32)
    r = _rng(seed)
    img = base[None, None, :] + r.normal(0, 12, (TILE, TILE))[:, :, None]
    # darker clumps
    clump = r.normal(0, 1, (TILE, TILE))
    img *= (1.0 + 0.06 * clump)[:, :, None]
    dark = r.random((TILE, TILE)) < 0.22
    img[dark] *= 0.86
    bright = r.random((TILE, TILE)) < 0.12
    img[bright] *= 1.10
    return np.clip(img, 0, 255)


def grass_side(seed=2):
    dirt = solid([134, 96, 67], seed, 12)
    top = grass_top(seed + 1)
    img = dirt.copy()
    depth = 3 + (_rng(seed + 7).integers(0, 2, TILE))
    for x in range(TILE):
        d = int(depth[x])
        img[:d, x] = top[:d, x]
        # ragged fringe
        if _rng(seed * 31 + x).random() < 0.5:
            img[d + 1, x] = top[d + 1, x] * 0.9 + dirt[d + 1, x] * 0.1
    return img


def dirt(seed=3):
    img = solid([134, 96, 67], seed, 10)
    img = _speckle(img, seed + 1, [[110, 78, 54], [148, 108, 76], [122, 88, 61]], p=0.28)
    return img


def stone(seed=4):
    img = solid([126, 126, 126], seed, 8)
    img = _speckle(img, seed + 1, [[112, 112, 112], [140, 140, 140], [104, 104, 104]], p=0.3)
    return img


def cobblestone(seed=5):
    r = _rng(seed)
    img = np.zeros((TILE, TILE, 3), np.float32) + 78
    # random blobs of light stones separated by dark mortar
    pts = [(1, 1), (6, 0), (11, 2), (2, 6), (8, 5), (13, 7), (0, 11), (5, 10), (10, 11), (14, 12), (3, 14), (12, 14)]
    for (cx, cy) in pts:
        w = r.integers(3, 6); h = r.integers(3, 5)
        v = r.integers(120, 165)
        y0 = max(0, cy); y1 = min(TILE, cy + h)
        x0 = max(0, cx); x1 = min(TILE, cx + w)
        patch = np.clip(v + r.normal(0, 10, (y1 - y0, x1 - x0)), 60, 200)
        img[y0:y1, x0:x1] = patch[:, :, None]
    img = np.clip(img + r.normal(0, 5, (TILE, TILE, 1)), 0, 255)
    return img


def stone_bricks(seed=6):
    img = solid([122, 122, 122], seed, 6)
    # mortar lines: brick pattern
    for y in range(TILE):
        for x in range(TILE):
            row = y // 8
            off = 0 if row % 2 == 0 else 8
            if y % 8 == 0:
                img[y, x] *= 0.62
            elif (x + off) % 16 == 0:
                img[y, x] *= 0.62
    img = np.clip(img + _noise(seed + 3, 4)[:, :, None], 0, 255)
    img = _speckle(img, seed + 5, [[108, 108, 108], [136, 136, 136]], p=0.18)
    return img


def mossy_stone_bricks(seed=7):
    img = stone_bricks(seed)
    r = _rng(seed + 11)
    m = r.random((TILE, TILE)) < 0.35
    moss = np.array([78, 110, 58], np.float32)
    img[m] = img[m] * 0.35 + moss * 0.65
    return np.clip(img, 0, 255)


def planks(color, seed, horizontal=True):
    base = np.array(color, np.float32)
    r = _rng(seed)
    img = base[None, None, :] + r.normal(0, 7, (TILE, TILE))[:, :, None]
    # plank boards
    for k in range(0, TILE, 4):
        img[k, :] *= 0.72
        img[k + 1, :] *= 1.08
    # long grain lines
    for y in range(TILE):
        if r.random() < 0.25:
            x0 = r.integers(0, TILE - 3)
            img[y, x0:x0 + r.integers(2, 8)] *= 0.9
    return np.clip(img, 0, 255)


def log_side(color, seed):
    base = np.array(color, np.float32)
    r = _rng(seed)
    img = base[None, None, :] + r.normal(0, 6, (TILE, TILE))[:, :, None]
    for x in range(TILE):
        if r.random() < 0.5:
            img[:, x] *= 0.82
        if r.random() < 0.15:
            img[:, x] *= 1.10
    return np.clip(img, 0, 255)


def log_top(color, seed):
    base = np.array(color, np.float32)
    r = _rng(seed)
    img = base[None, None, :] + r.normal(0, 5, (TILE, TILE))[:, :, None]
    yy, xx = np.mgrid[0:TILE, 0:TILE]
    d = np.maximum(abs(yy - 7.5), abs(xx - 7.5))
    rings = (np.sin(d * 2.2) * 0.5 + 0.5)
    img *= (0.85 + 0.3 * rings)[:, :, None]
    return np.clip(img, 0, 255)


def leaves(color, seed, density=0.86):
    base = np.array(color, np.float32)
    r = _rng(seed)
    img = base[None, None, :] + r.normal(0, 16, (TILE, TILE))[:, :, None]
    holes = r.random((TILE, TILE)) > density
    img[holes] *= 0.55
    # leaf clumps
    img *= (0.9 + 0.2 * r.random((TILE, TILE)))[:, :, None]
    return np.clip(img, 0, 255)


def water(seed=20):
    base = np.array([54, 96, 200], np.float32)
    r = _rng(seed)
    img = base[None, None, :] + r.normal(0, 10, (TILE, TILE))[:, :, None]
    for k in range(0, TILE, 5):
        img[k, :] *= 1.18
    return np.clip(img, 0, 255)


def snow(seed=21):
    img = solid([244, 248, 252], seed, 5)
    return img


def snow_side(seed=22):
    img = snow(seed)
    img[12:, :] = img[12:, :] * 0.55 + np.array([150, 150, 150]) * 0.45
    return img


def brick(seed=23):
    img = solid([150, 74, 62], seed, 6)
    for y in range(TILE):
        for x in range(TILE):
            row = y // 4
            off = 0 if row % 2 == 0 else 4
            if y % 4 == 0 or (x + off) % 8 == 0:
                img[y, x] = np.array([176, 168, 158])
    return np.clip(img, 0, 255)


def sand(seed=24):
    img = solid([219, 206, 160], seed, 8)
    return _speckle(img, seed + 1, [[204, 190, 143], [232, 220, 178]], p=0.25)


def sandstone(seed=25):
    img = solid([216, 203, 155], seed, 5)
    img[0:2, :] *= 1.04
    img[14:16, :] *= 0.9
    return img


def gravel(seed=26):
    img = solid([132, 127, 126], seed, 10)
    img = _speckle(img, seed + 2, [[100, 96, 95], [160, 156, 154], [118, 114, 112]], p=0.45)
    return img


def wool(color, seed):
    base = np.array(color, np.float32)
    r = _rng(seed)
    img = base[None, None, :] + r.normal(0, 6, (TILE, TILE))[:, :, None]
    # wool texture: diagonal weave
    yy, xx = np.mgrid[0:TILE, 0:TILE]
    img *= (0.96 + 0.07 * (((yy + xx) % 4 < 2).astype(np.float32)))[:, :, None]
    return np.clip(img, 0, 255)


def terracotta(seed=30, color=(152, 94, 67)):
    img = solid(color, seed, 7)
    return _speckle(img, seed + 1, [[i - 12 for i in color], [min(255, i + 10) for i in color]], p=0.2)


def dirt_path(seed=31):
    img = solid([148, 121, 65], seed, 8)
    return _speckle(img, seed + 1, [[132, 106, 56], [164, 138, 80]], p=0.3)


def glass(seed=32):
    img = np.zeros((TILE, TILE, 3), np.float32)
    img[:] = [200, 226, 236]
    img[0, :] = img[-1, :] = 235
    img[:, 0] = img[:, -1] = 235
    # glint
    for k in range(3, 8):
        img[k, k] = 250
        img[k, k + 1] = 245
    return img


def dark_stone(seed=33):
    img = solid([62, 62, 66], seed, 7)
    return _speckle(img, seed + 1, [[52, 52, 56], [74, 74, 78]], p=0.3)


def gold_block(seed=34):
    img = solid([246, 208, 61], seed, 6)
    for y in range(TILE):
        for x in range(TILE):
            if y in (0, 15) or x in (0, 15):
                img[y, x] *= 0.86
    return img


def iron_block(seed=35):
    return solid([216, 216, 216], seed, 5)


def glowstone(seed=36):
    img = solid([255, 222, 150], seed, 12)
    img = _speckle(img, seed + 1, [[255, 250, 210], [235, 190, 110]], p=0.4)
    return img


def hay(seed=37):
    img = solid([190, 160, 60], seed, 8)
    for y in range(0, TILE, 4):
        img[y, :] *= 0.8
    return _speckle(img, seed + 1, [[168, 140, 50], [205, 178, 78]], p=0.3)


def quartz(seed=38):
    img = solid([235, 231, 226], seed, 5)
    return _speckle(img, seed + 1, [[226, 222, 216], [244, 240, 235]], p=0.2)


def azalea_leaves(seed=39):
    img = leaves([82, 143, 63], seed)
    img = _speckle(img, seed + 1, [[214, 122, 168], [240, 160, 200]], p=0.05)
    return img


TEXTURE_FUNCS = [
    ("grass_top", grass_top),
    ("grass_side", grass_side),
    ("dirt", dirt),
    ("stone", stone),
    ("cobblestone", cobblestone),
    ("stone_bricks", stone_bricks),
    ("mossy_stone_bricks", mossy_stone_bricks),
    ("oak_planks", lambda s: planks([162, 130, 78], s)),
    ("spruce_planks", lambda s: planks([114, 86, 51], s)),
    ("dark_oak_planks", lambda s: planks([76, 57, 34], s)),
    ("oak_log", lambda s: log_side([122, 96, 60], s)),
    ("oak_log_top", lambda s: log_top([170, 140, 92], s)),
    ("spruce_log", lambda s: log_side([70, 52, 34], s)),
    ("spruce_log_top", lambda s: log_top([122, 92, 60], s)),
    ("oak_leaves", lambda s: leaves([68, 128, 48], s)),
    ("spruce_leaves", lambda s: leaves([44, 92, 46], s)),
    ("water", water),
    ("snow", snow),
    ("snow_side", snow_side),
    ("brick", brick),
    ("sand", sand),
    ("sandstone", sandstone),
    ("gravel", gravel),
    ("glass", glass),
    ("dirt_path", dirt_path),
    ("dark_stone", dark_stone),
    ("gold_block", gold_block),
    ("iron_block", iron_block),
    ("glowstone", glowstone),
    ("hay", hay),
    ("quartz", quartz),
    ("azalea", azalea_leaves),
    ("wool_white", lambda s: wool([230, 230, 230], s)),
    ("wool_red", lambda s: wool([176, 44, 44], s)),
    ("wool_blue", lambda s: wool([52, 62, 170], s)),
    ("wool_black", lambda s: wool([34, 34, 38], s)),
    ("wool_yellow", lambda s: wool([230, 200, 60], s)),
    ("wool_green", lambda s: wool([70, 130, 60], s)),
    ("terracotta", terracotta),
]

TEX_INDEX = {name: i for i, (name, _) in enumerate(TEXTURE_FUNCS)}


def clouds(seed=40):
    r = _rng(seed)
    img = np.zeros((TILE, TILE, 1), np.float32) + 255.0
    v = r.random((TILE, TILE))
    v = (v > 0.45).astype(np.float32)
    return np.repeat(v[:, :, None], 3, axis=2) * 255.0 + 0.0


def build_atlas(extra=None, seed=1234):
    """Return (atlas uint8 (256,256,3), mips list of downsampled atlases)."""
    funcs = list(TEXTURE_FUNCS) + list(extra or [])
    atlas = np.zeros((ATLAS_PX, ATLAS_PX, 3), np.float32)
    for i, (name, fn) in enumerate(funcs):
        tile = fn(seed + i * 17)
        ty, tx = divmod(i, ATLAS_TILES)
        atlas[ty * TILE:(ty + 1) * TILE, tx * TILE:(tx + 1) * TILE] = tile
    atlas = np.clip(atlas, 0, 255).astype(np.uint8)
    TEX_INDEX.clear()
    TEX_INDEX.update({name: i for i, (name, _) in enumerate(funcs)})
    mips = [atlas.astype(np.float32) / 255.0]
    # simple box-filtered mip chain (keeps tiles aligned: 16,8,4,2,1)
    a = atlas.astype(np.float32)
    for _ in range(4):
        a = a.reshape(a.shape[0] // 2, 2, a.shape[1] // 2, 2, 3).mean(axis=(1, 3))
        mips.append(a)
    return atlas, mips


if __name__ == "__main__":
    a, m = build_atlas()
    from PIL import Image
    Image.fromarray(a).resize((512, 512), Image.NEAREST).save("recon/analysis/atlas.png")
    print("atlas", a.shape, [x.shape for x in m])

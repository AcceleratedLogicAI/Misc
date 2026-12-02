"""Procedural Minecraft-like scene builders: terrain, trees, houses, towers,
characters (blocky player models with generated skins) and props."""
import numpy as np
from engine import Box, World

S = 16


# ----------------------------------------------------------------------------
# texture helpers for skins (built from flat colours + pixel detail)
# ----------------------------------------------------------------------------
def _pix(col, seed=0, jitter=0.03, n=S):
    r = np.random.default_rng(seed)
    img = np.empty((n, n, 3), np.float32)
    img[:] = np.array(col, np.float32)
    img += r.normal(0, jitter, (n, n, 1))
    return np.clip(img, 0, 1)


def _rect(tex, x, y, w, h, col):
    tex[y:y + h, x:x + w] = np.array(col, np.float32)
    return tex


def face_tex(skin, hair, eye=(1, 1, 1), pupil=(0.1, 0.1, 0.15), style="human", seed=0):
    """8x8 head front (scaled x2 to 16) with eyes/mouth."""
    t = _pix(skin, seed, 0.02, 8)
    t[0:2, :] = np.array(hair, np.float32)          # hair fringe
    # eyes
    if style == "human":
        _rect(t, 1, 2, 1, 1, eye)
        _rect(t, 2, 2, 1, 1, pupil)
        _rect(t, 5, 2, 1, 1, eye)
        _rect(t, 4, 2, 1, 1, pupil)
        t[4, 3:5] = np.array([skin[0] * 0.85, skin[1] * 0.8, skin[2] * 0.8])
    elif style == "creeper":
        t[2:4, 1:3] = np.array(pupil)
        t[2:4, 5:7] = np.array(pupil)
    _rect(t, 3, 5, 2, 1, (skin[0] * 0.75, skin[1] * 0.6, skin[2] * 0.6))
    return np.repeat(np.repeat(t, 2, 0), 2, 1)


def head_side(skin, hair, seed=0):
    t = _pix(skin, seed + 1, 0.02, 8)
    t[0:2, :] = np.array(hair, np.float32)
    t[2:6, 0:3] = np.array(hair, np.float32)
    return np.repeat(np.repeat(t, 2, 0), 2, 1)


def head_top(hair, seed=0):
    t = _pix(hair, seed + 2, 0.03, 8)
    return np.repeat(np.repeat(t, 2, 0), 2, 1)


def torso_tex(base, accent, seed=0, pattern="shirt"):
    t = _pix(base, seed + 3, 0.02, 8)
    if pattern == "shirt":
        _rect(t, 0, 0, 8, 1, accent)
        _rect(t, 3, 1, 2, 2, accent)
    elif pattern == "robe":
        _rect(t, 0, 5, 8, 3, accent)
        _rect(t, 1, 1, 6, 1, accent)
    elif pattern == "armor":
        _rect(t, 0, 0, 8, 8, (accent[0] * .6, accent[1] * .6, accent[2] * .6))
        _rect(t, 2, 2, 4, 5, accent)
        _rect(t, 3, 0, 2, 8, (0.7, 0.7, 0.75))
    elif pattern == "stripes":
        for y in range(0, 8, 2):
            _rect(t, 0, y, 8, 1, accent)
    return np.repeat(np.repeat(t, 2, 0), 2, 1)


def limb_tex(base, seed=0, end=None):
    t = _pix(base, seed + 5, 0.02, 8)
    if end is not None:
        _rect(t, 0, 6, 8, 2, end)
    return np.repeat(np.repeat(t, 2, 0), 2, 1)


class Skin:
    """Holds the six face textures for each body part of a blocky character."""

    def __init__(self, skin=(.75, .55, .40), hair=(.25, .18, .12),
                 shirt=(.2, .3, .7), pants=(.2, .2, .25), accent=(.85, .85, .9),
                 shoes=None, seed=0, pattern="shirt", eye_style="human",
                 eye=(1, 1, 1), pupil=(0.08, 0.08, 0.12), cape=None):
        self.head = [head_side(skin, hair, seed)] * 2 + [head_top(hair, seed)] * 2 + \
                    [face_tex(skin, hair, eye, pupil, eye_style, seed), head_side(skin, hair, seed)]
        self.body = [torso_tex(shirt, accent, seed, pattern)] * 6
        self.arm = [limb_tex(shirt if pattern != "armor" else accent, seed, skin)] * 6
        self.leg = [limb_tex(pants, seed + 1, shoes)] * 6


def player(scene, pos, skin, scale=1.0, yaw=0.0, pose="stand", tint=(1, 1, 1)):
    """Standard 1.8-block Minecraft player model at pos=(x,z) on the ground y."""
    x, z, y = pos
    s = scale
    W = 0.5 * s        # body width
    D = 0.25 * s       # body depth
    y += 0.001
    boxes = []

    def add(lo, hi, tex):
        boxes.append(Box((lo[0], lo[1], lo[2]), (hi[0], hi[1], hi[2]), tex, tint))

    # legs (0.75 tall)
    lh = 0.75 * s
    lw = 0.25 * s
    add((x - W / 2, y, z - D / 2), (x - W / 2 + lw, y + lh, z + D / 2), skin.leg)
    add((x + W / 2 - lw, y, z - D / 2), (x + W / 2, y + lh, z + D / 2), skin.leg)
    # body
    by = y + lh
    add((x - W / 2, by, z - D / 2), (x + W / 2, by + 0.75 * s, z + D / 2), skin.body)
    # arms
    aw = 0.25 * s
    add((x - W / 2 - aw, by, z - D / 2), (x - W / 2, by + 0.75 * s, z + D / 2), skin.arm)
    add((x + W / 2, by, z - D / 2), (x + W / 2 + aw, by + 0.75 * s, z + D / 2), skin.arm)
    # head
    hy = by + 0.75 * s
    add((x - 0.25 * s, hy, z - 0.25 * s), (x + 0.25 * s, hy + 0.5 * s, z + 0.25 * s), skin.head)
    scene.boxes.extend(boxes)
    return boxes


# ----------------------------------------------------------------------------
# world builders
# ----------------------------------------------------------------------------
def flat_ground(w, y=8, top=1, sub=2, path=None):
    w.box(0, 0, 0, w.sx, y, w.sz, sub)
    w.box(0, y - 1, 0, w.sx, y, w.sz, top)
    if path:
        for (x0, z0, x1, z1) in path:
            w.box(x0, y - 1, z0, x1, y, z1, 12)


def tree(w, x, z, y=8, h=5, leaf=9, leafy=2, trunk=8, wide=2):
    w.box(x, y, z, x + 1, y + h, z + 1, trunk)
    for dy in range(h - 2, h + 1):
        r = wide if dy < h else wide - 1
        for dx in range(-r, r + 1):
            for dz in range(-r, r + 1):
                if abs(dx) + abs(dz) <= r + 1:
                    w.set(x + dx, y + dy, z + dz, leaf)
    w.box(x - leafy, y + h - 4, z - leafy, x + 1 + leafy, y + h - 2, z + 1 + leafy, leaf)
    for dx in range(-1, 2):
        for dz in range(-1, 2):
            w.set(x + dx, y + h + 1, z + dz, leaf)
    w.set(x, y + h + 2, z, leaf)


def pine(w, x, z, y=8, h=10, leaf=22, trunk=8):
    w.box(x, y, z, x + 1, y + h, z + 1, trunk)
    for i, dy in enumerate(range(2, h + 1, 2)):
        r = max(1, (h - dy) // 2)
        for dx in range(-r, r + 1):
            for dz in range(-r, r + 1):
                if abs(dx) + abs(dz) <= r:
                    w.set(x + dx, y + dy, z + dz, leaf)
    w.set(x, y + h + 1, z, leaf)


def gable_roof(w, x0, z0, x1, z1, y, block, step=1, axis="x", maxh=5):
    """Stepped gable roof with a one-block eave overhang."""
    if axis == "z":          # ridge runs along z, slopes towards +-x
        h = min((x1 - x0) // 2, maxh)
        for i in range(h):
            za = z0 - 1 if i == 0 else z0
            zb = z1 + 1 if i == 0 else z1
            w.box(x0 + i, y + i * step, za, x1 - i, y + (i + 1) * step, zb, block)
    else:                    # ridge runs along x, slopes towards +-z
        h = min((z1 - z0) // 2, maxh)
        for i in range(h):
            xa = x0 - 1 if i == 0 else x0
            xb = x1 + 1 if i == 0 else x1
            w.box(xa, y + i * step, z0 + i, xb, y + (i + 1) * step, z1 - i, block)


def house(w, x0, z0, x1, z1, y=8, wall=7, roof=13, plaster=None, height=4,
          window=14, axis="x", wainscot=None, roof_step=1):
    w.box(x0, y, z0, x1, y + height, z1, wall)
    if wainscot:
        w.box(x0, y, z0, x1, y + 2, z1, wainscot)
    if plaster:
        # timber frame look: plaster panels + log frame
        w.box(x0, y, z0, x1, y + height, z1, plaster)
        for xx in range(x0, x1, 4):
            w.box(xx, y, z0, xx + 1, y + height, z1, wainscot or wall)
            w.box(xx, y, z0, xx + 1, y + height, z1 - 1, wainscot or wall)
        w.box(x0, y + height - 1, z0, x1, y + height, z1, wainscot or wall)
        w.box(x0, y, z0, x1, y + 1, z1, wainscot or wall)
    # clear interior (hollow)
    w.box(x0 + 1, y, z0 + 1, x1 - 1, y + height, z1 - 1, 0)
    # windows
    for xx in range(x0 + 2, x1 - 2, 4):
        w.box(xx, y + 2, z0, xx + 2, y + 3, z0 + 1, window)
        w.box(xx, y + 2, z1 - 1, xx + 2, y + 3, z1, window)
    for zz in range(z0 + 2, z1 - 2, 4):
        w.box(x0, y + 2, zz, x0 + 1, y + 3, zz + 2, window)
        w.box(x1 - 1, y + 2, zz, x1, y + 3, zz + 2, window)
    gable_roof(w, x0 - 1, z0 - 1, x1 + 1, z1 + 1, y + height, roof, roof_step, axis)


def tower(w, cx, cz, r, y, h, block=5, roof=13, top_y=None):
    for yy in range(y, y + h):
        rr = r if yy < y + h - 2 else max(1, r - 1)
        for dx in range(-rr, rr + 1):
            for dz in range(-rr, rr + 1):
                if dx * dx + dz * dz <= rr * rr + 1:
                    if dx * dx + dz * dz >= (rr - 1) ** 2:
                        w.set(cx + dx, yy, cz + dz, block)
    # conical roof
    for i in range(r + 2):
        rr = r - i
        for dx in range(-rr, rr + 1):
            for dz in range(-rr, rr + 1):
                if dx * dx + dz * dz <= rr * rr:
                    w.set(cx + dx, y + h + i, cz + dz, roof)


def wall_run(w, x0, z0, x1, z1, y, h=2, block=4, pillar=None, pillar_every=6):
    w.box(x0, y, z0, x1, y + h, z1, block)
    if pillar:
        if z0 == z1:
            for x in range(x0, x1, pillar_every):
                w.box(x, y, z0 - 1, x + 1, y + h + 2, z1 + 1, pillar)
        else:
            for z in range(z0, z1, pillar_every):
                w.box(x0 - 1, y, z, x1 + 1, y + h + 2, z + 1, pillar)


def hedge(w, x0, z0, x1, z1, y, h=2, block=9):
    w.box(x0, y, z0, x1, y + h, z1, block)


def wheat_field(w, x0, z0, x1, z1, y=8):
    w.box(x0, y - 1, z0, x1, y, z1, 20)
    for x in range(x0, x1, 2):
        for z in range(z0, z1, 2):
            w.set(x, y, z, 20)


def pedestal(w, x, z, y=8, block=5):
    w.box(x - 1, y, z - 1, x + 2, y + 1, z + 2, block)
    w.box(x, y + 1, z, x + 1, y + 2, z + 1, block)


def lantern_post(w, x, z, y=8, h=3, block=8, lamp=17):
    w.box(x, y, z, x + 1, y + h, z + 1, block)
    w.set(x, y + h, z, lamp)


def water_pool(w, x0, z0, x1, z1, y=8):
    w.box(x0, y - 1, z0, x1, y, z1, 10)


def hill(w, cx, cz, r, h, block=1, seed=3):
    rng = np.random.default_rng(seed)
    for dx in range(-r, r + 1):
        for dz in range(-r, r + 1):
            d = np.hypot(dx, dz)
            if d > r:
                continue
            hh = int(h * (1 - d / r) ** 0.7)
            for yy in range(0, hh):
                w.set(cx + dx, 8 + yy, cz + dz, block if yy == hh - 1 else 2)


def ground_detail(w, y, x0, z0, x1, z1, seed=1, flowers=90, patches=60):
    """Scatter small dirt/path patches and flowers over a lawn."""
    rng = np.random.default_rng(seed)
    for _ in range(patches):
        cx = int(rng.integers(x0, x1))
        cz = int(rng.integers(z0, z1))
        rx = int(rng.integers(1, 4))
        rz = int(rng.integers(1, 4))
        b = 12 if rng.random() < 0.5 else 29
        for dx in range(-rx, rx + 1):
            for dz in range(-rz, rz + 1):
                if rng.random() < 0.7:
                    w.set(cx + dx, y - 1, cz + dz, b)
    for _ in range(flowers):
        x = int(rng.integers(x0, x1))
        z = int(rng.integers(z0, z1))
        if rng.random() < 0.12:
            w.set(x, y, z, 20)
